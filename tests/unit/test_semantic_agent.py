import asyncio
import json
from pathlib import Path

import pytest

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import (
    ClarificationRequest,
    FidelityReview,
    PendingClarification,
)
from pib.agents.intent_formation.prompt_assets import load_prompt
from pib.bootstrap.settings import Settings
from pib.core.errors import ErrorCategory, PortError
from pib.evaluation.corpus import load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.models import ModelResponse, ModelUsage


class ScriptedModel:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        value = next(self.outputs)
        if isinstance(value, Exception):
            raise value
        return ModelResponse(output=value, provider="fixture", model="fixture", usage=ModelUsage())


def formed(action="REVIEW_FIDELITY", revision=1):
    return {
        "working_intent": {
            "revision": revision,
            "goal": {
                "text": "Explain a subject",
                "authority": "CURRENT_USER",
                "evidence_refs": ["turn:current"],
            },
        },
        "decision": {"action": action},
    }


def review(status="PASS", revision=1):
    return {"status": status, "reviewed_revision": revision}


def execute(outputs, *, changes=None, max_cycles=4, allow_review_retry=True):
    scenario = load_corpus(Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl"))[0]
    input = scenario_input(scenario, Settings(model="fixture"))
    data = input.model_dump(mode="json")
    if changes:
        data.update(changes)
        input = type(input).model_validate(data)
    model = ScriptedModel(outputs)
    telemetry = DevelopmentTelemetry()
    agent = IntentFormationAgent(
        model=model,
        memory=DevelopmentMemory(scenario, input.principal),
        telemetry=telemetry,
        max_cycles=max_cycles,
        allow_review_retry=allow_review_retry,
    )
    result = asyncio.run(agent.step(input))
    return result, model, telemetry


def test_separate_review_gates_proposal_and_model_never_gets_principal():
    result, model, telemetry = execute([formed(), review()])
    assert result.decision.action == "PROPOSE_INTENT"
    assert model.calls[1][1] is FidelityReview
    assert result.decision.proposal.fidelity_review.status == "PASS"
    assert result.working_intent == result.decision.proposal.semantic_payload
    for request, _ in model.calls:
        assert "principal" not in json.loads(request.input_json)
    assert any(e.name == "intent.agent.fidelity_review_pass" for e in telemetry.events)


def test_revise_requires_new_review_of_new_revision():
    result, model, _ = execute([formed(), review("REVISE"), formed(revision=2), review(revision=2)])
    assert result.decision.proposal.fidelity_review.reviewed_revision == 2
    assert len(model.calls) == 4
    assert json.loads(model.calls[2][0].input_json)["previous_review"]["status"] == "REVISE"


def test_single_pass_profile_stops_after_rejected_review():
    # The fixture has exactly two replies. A new paid formation would exhaust it.
    with pytest.raises(PortError, match="intent_review_retry_not_admitted"):
        execute([formed(), review("REVISE")], allow_review_retry=False)


def test_review_receives_material_open_meaning_before_and_after_revision():
    old = formed()["working_intent"]
    old["unresolved_items"] = [
        {
            "item_ref": "time",
            "target": "Available study time",
            "classification": "MATERIAL_BUT_OPTIONAL",
            "reason": "Time affects fit around work",
            "evidence_refs": ["turn:current"],
        }
    ]
    _, model, _ = execute([formed(revision=2), review(revision=2)], changes={"working_intent": old})
    formation = json.loads(model.calls[0][0].input_json)
    fidelity = json.loads(model.calls[1][0].input_json)
    assert fidelity["previous_working_intent"] == formation["working_intent"]
    assert fidelity["previous_working_intent"]["unresolved_items"][0]["item_ref"] == "time"
    assert fidelity["working_intent"]["unresolved_items"] == []
    assert fidelity["working_intent"]["revision"] == 2


@pytest.mark.parametrize(
    "outputs,code",
    [
        ([formed(revision=9)], "working_revision_mismatch"),
        ([formed(), review(revision=9)], "fidelity_revision_mismatch"),
        ([dict(formed(), principal={"user_id": "intruder"})], "agent_schema_validation"),
        ([formed(), review("CLARIFY"), formed(revision=2)], "review_clarify_not_addressed"),
    ],
)
def test_invalid_control_outputs_do_not_propose(outputs, code):
    with pytest.raises(PortError) as caught:
        execute(outputs)
    assert caught.value.error.code == code


def test_unknown_evidence_rejected_even_if_adapter_did_not_validate():
    output = formed()
    output["working_intent"]["goal"]["evidence_refs"] = ["context:invented"]
    with pytest.raises(PortError, match="unknown_evidence_reference"):
        execute([output])


def clarification(revision=1):
    output = formed("REQUEST_USER_INPUT", revision)
    output["decision"]["request"] = {
        "target": "subject",
        "reason": "blocking",
        "question": "Which subject do you mean?",
    }
    return output


def test_clarification_requires_remaining_trusted_budget():
    result, model, _ = execute([clarification()])
    assert result.decision.action == "REQUEST_USER_INPUT"
    assert len(model.calls) == 1
    with pytest.raises(PortError, match="clarification_budget_exhausted"):
        execute([clarification()], changes={"clarification_count": 3})


def test_review_clarify_routes_to_user_input():
    result, _, _ = execute([formed(), review("CLARIFY"), clarification(2)])
    assert result.decision.action == "REQUEST_USER_INPUT"


def test_resume_reassesses_and_reviews_again():
    pending = PendingClarification(
        interaction_ref="interaction:1",
        request=ClarificationRequest(
            target="subject", reason="blocking", question="Which subject?"
        ),
    )
    result, _, telemetry = execute(
        [formed(), review()],
        changes={
            "pending_interaction": pending.model_dump(mode="json"),
            "clarification_count": 1,
            "latest_user_input": {
                "kind": "STRUCTURED_RESPONSE",
                "evidence_ref": "turn:current",
                "original_expression": "A different subject",
            },
        },
    )
    assert result.decision.proposal.clarification_count == 1
    assert any(e.name == "intent.agent.user_response_applied" for e in telemetry.events)


def test_semantic_stop_and_resource_limit_are_distinct():
    output = formed("COMPLETE")
    output["decision"]["outcome"] = {
        "reason_code": "insufficient_authority",
        "unresolved_items": [
            {
                "item_ref": "gap:1",
                "target": "subject",
                "classification": "BLOCKING",
                "reason": "no evidence",
            }
        ],
    }
    assert execute([output])[0].decision.action == "COMPLETE"
    with pytest.raises(PortError) as caught:
        execute([formed(), review("REVISE")], max_cycles=1)
    assert caught.value.error.category == ErrorCategory.RESOURCE_LIMIT_REACHED


def test_prompt_versions_and_no_benchmark_ids():
    for operation in ("formation", "fidelity"):
        assert "IF-DEV-" not in load_prompt(operation)
        assert "RBI" not in load_prompt(operation)
    with pytest.raises(ValueError, match="unsupported prompt"):
        load_prompt("formation", "v999")
