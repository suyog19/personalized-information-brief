"""Deterministic capability/decision plumbing; real smoke supplies semantic evidence."""

import asyncio
import json
from pathlib import Path

import pytest

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.capability_feedback import ContextLookupFeedback
from pib.agents.intent_formation.models import (
    FidelityReview,
    FormationPolicy,
    IntentFormationInput,
    UserInput,
)
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION, PROMPT_VERSION, SCHEMA_VERSION
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.memory.models import ContextEvidence, ContextResult
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import schema_hash


def envelope():
    return IntentFormationInput(
        agent_run_id="run:fixture",
        conversation_id="conversation:fixture",
        principal=Principal(user_id="fixture"),
        latest_user_input=UserInput(
            kind="NATURAL_LANGUAGE",
            evidence_ref="turn:current",
            original_expression="Explain the subject generally.",
        ),
        authorized_context_refs=("context:a", "context:b"),
        policy=FormationPolicy(),
        versions=VersionEnvelope(
            agent_definition=AGENT_VERSION,
            agent_contract="v0.1",
            prompt=PROMPT_VERSION,
            schema_version=SCHEMA_VERSION,
            semantic_policy="v0.1",
            model_provider="fixture",
            model="fixture",
            runtime="fixture",
            runtime_configuration="fixture",
        ),
    )


def meaning(text="Explain the subject", refs=("turn:current",)):
    return {
        "text": text,
        "authority": "CURRENT_USER" if refs == ("turn:current",) else "EXPLICIT_CONTEXT",
        "evidence_refs": list(refs),
    }


def formation(
    revision=1, action="REVIEW_FIDELITY", *, request=None, unresolved=(), requirements=(), goal=None
):
    decision = {"action": action}
    if request is not None:
        decision["request"] = request
    return {
        "working_intent": {
            "revision": revision,
            "goal": goal or meaning(),
            "requirements": list(requirements),
            "unresolved_items": list(unresolved),
        },
        "decision": decision,
    }


def context_request(
    kind="PRIOR_INTENT", refs=("context:a",), max_items=1, reason="Resolve the supported gap"
):
    return {
        "kind": kind,
        "candidate_refs": list(refs),
        "max_items": max_items,
        "reason": reason,
        "semantic_need": reason,
    }


def lookup(revision=1, **kwargs):
    return formation(revision, "SEEK_AUTHORIZED_CONTEXT", request=context_request(**kwargs))


def review(revision):
    return {"status": "PASS", "reviewed_revision": revision}


def item(ref="context:a", kind="PERSONAL_STATE"):
    return ContextEvidence(
        evidence_ref=ref,
        kind=kind,
        original_expression="Supported context fact",
        inferred=False,
        source_refs=(),
    )


class Memory:
    def __init__(self, results):
        self.results = iter(results)
        self.calls = []

    async def lookup(self, principal, request):
        self.calls.append(request)
        value = next(self.results)
        if isinstance(value, Exception):
            raise value
        return value


class Model:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.payloads = []

    async def generate(self, request, output_type):
        self.payloads.append(json.loads(request.input_json))
        return ModelResponse(
            output=next(self.outputs), provider="fixture", model="fixture", usage=ModelUsage()
        )


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def execute(outputs, results=()):
    model = Model(outputs)
    memory = Memory(results)
    telemetry = Telemetry()
    agent = IntentFormationAgent(model=model, memory=memory, telemetry=telemetry)
    return asyncio.run(agent.step(envelope())), model, memory, telemetry


def test_returned_context_is_available_to_formation_and_fidelity():
    result, model, memory, _ = execute(
        [
            lookup(kind="PERSONAL_STATE"),
            formation(2, goal=meaning("Context-supported scope", ("context:a",))),
            review(2),
        ],
        [ContextResult(evidence=(item(),), truncated=False)],
    )
    assert result.decision.action == "PROPOSE_INTENT"
    assert len(memory.calls) == 1
    assert model.payloads[1]["evidence"][0]["evidence_ref"] == "context:a"
    feedback = ContextLookupFeedback.model_validate(model.payloads[1]["capability_feedback"][0])
    assert feedback.outcome == "EVIDENCE_RETURNED"
    assert feedback.returned_evidence_refs == ("context:a",)
    assert model.payloads[2]["capability_feedback"] == model.payloads[1]["capability_feedback"]


def test_empty_lookup_then_paraphrased_repeat_is_suppressed_and_can_complete():
    result, model, memory, telemetry = execute(
        [
            lookup(),
            lookup(2, reason="A differently worded need", max_items=5),
            formation(3),
            review(3),
        ],
        [ContextResult(evidence=(), truncated=False)],
    )
    assert result.decision.action == "PROPOSE_INTENT"
    assert len(memory.calls) == 1
    assert model.payloads[1]["capability_feedback"][0]["outcome"] == "NO_RELEVANT_EVIDENCE"
    assert model.payloads[1]["evidence"] == []
    assert model.payloads[2]["capability_feedback"][-1]["outcome"] == "REPEATED_LOOKUP_SUPPRESSED"
    assert model.payloads[3]["capability_feedback"] == model.payloads[2]["capability_feedback"]
    assert any(e.name.endswith("repeated_context_lookup_suppressed") for e in telemetry.events)


def test_review_can_cite_actual_feedback_without_adding_world_provenance():
    critic = {
        "status": "REVISE",
        "reviewed_revision": 2,
        "findings": [
            {
                "code": "CONTEXT_FEEDBACK_IGNORED",
                "target_ref": "goal",
                "evidence_refs": ["turn:current", "capability_feedback:0"],
            }
        ],
    }
    result, model, _, _ = execute(
        [lookup(), formation(2), critic, formation(3), review(3)],
        [ContextResult(evidence=(), truncated=False)],
    )
    assert model.payloads[2]["capability_feedback"][0]["feedback_ref"] == "capability_feedback:0"
    assert model.payloads[3]["previous_review"] == {
        **critic,
        "unresolved_material_items": [],
    }
    assert result.decision.proposal.provenance_refs == ("turn:current",)


@pytest.mark.parametrize("ref", ["capability_feedback:99", "context:invented"])
def test_review_still_rejects_unsupplied_feedback_or_evidence(ref):
    critic = {
        "status": "REVISE",
        "reviewed_revision": 2,
        "findings": [{"code": "DEFECT", "evidence_refs": [ref]}],
    }
    with pytest.raises(PortError) as caught:
        execute([lookup(), formation(2), critic], [ContextResult(evidence=(), truncated=False)])
    assert caught.value.error.code == "unknown_evidence_reference"


def test_feedback_cannot_support_formation_facts():
    with pytest.raises(PortError) as caught:
        execute(
            [lookup(), formation(2, goal=meaning("Invented fact", ("capability_feedback:0",)))],
            [ContextResult(evidence=(), truncated=False)],
        )
    assert caught.value.error.code == "unknown_evidence_reference"


def test_implicit_all_refs_and_explicit_reordered_scope_are_the_same_lookup():
    _, _, memory, _ = execute(
        [
            lookup(refs=()),
            lookup(2, refs=("context:b", "context:a", "context:a")),
            formation(3),
            review(3),
        ],
        [ContextResult(evidence=(), truncated=False)],
    )
    assert len(memory.calls) == 1


def test_new_received_evidence_can_supply_a_new_basis_for_the_same_scope():
    _, model, memory, _ = execute(
        [
            lookup(),
            lookup(2, kind="PERSONAL_STATE", refs=("context:b",)),
            lookup(3, reason="New received fact identifies a relevant prior intent"),
            formation(4),
            review(4),
        ],
        [
            ContextResult(evidence=(), truncated=False),
            ContextResult(evidence=(item("context:b"),), truncated=False),
            ContextResult(evidence=(item(kind="PRIOR_INTENT"),), truncated=False),
        ],
    )
    assert len(memory.calls) == 3
    assert len(model.payloads[3]["evidence"]) == 2
    assert all(
        f["outcome"] != "REPEATED_LOOKUP_SUPPRESSED"
        for f in model.payloads[3]["capability_feedback"]
    )


def test_a_truncated_result_can_be_expanded():
    _, model, memory, _ = execute(
        [
            lookup(kind="PERSONAL_STATE", refs=()),
            lookup(2, kind="PERSONAL_STATE", refs=(), max_items=2),
            formation(3),
            review(3),
        ],
        [
            ContextResult(evidence=(item(),), truncated=True),
            ContextResult(evidence=(item(), item("context:b")), truncated=False),
        ],
    )
    assert len(memory.calls) == 2
    assert len(model.payloads[2]["evidence"]) == 2


def test_successful_result_with_only_previously_received_evidence_is_not_a_failure():
    _, model, memory, _ = execute(
        [
            lookup(kind="PERSONAL_STATE"),
            lookup(2, kind="PERSONAL_STATE", refs=()),
            formation(3),
            review(3),
        ],
        [
            ContextResult(evidence=(item(),), truncated=False),
            ContextResult(evidence=(item(),), truncated=False),
        ],
    )
    assert len(memory.calls) == 2
    assert model.payloads[2]["capability_feedback"][-1]["outcome"] == "NO_NEW_EVIDENCE"


def gap(classification):
    return {
        "item_ref": "gap:scope",
        "target": "Applicable scope",
        "classification": classification,
        "reason": "Scope remains unresolved",
        "evidence_refs": ["turn:current"],
    }


@pytest.mark.parametrize("ask", [False, True])
def test_optional_uncertainty_can_be_preserved_or_asked_with_skip(ask):
    request = {
        "target": "Applicable scope",
        "reason": "High-value scope refinement",
        "question": "Which scope would you like, or shall we keep it general?",
        "allow_skip": True,
    }
    output = formation(
        action="REQUEST_USER_INPUT" if ask else "REVIEW_FIDELITY",
        request=request if ask else None,
        unresolved=(gap("MATERIAL_BUT_OPTIONAL"),),
    )
    result, _, _, _ = execute([output] if ask else [output, review(1)])
    assert result.working_intent.unresolved_items[0].classification == "MATERIAL_BUT_OPTIONAL"
    assert result.working_intent.geography is None
    if ask:
        assert result.decision.request.allow_skip
    else:
        assert result.decision.action == "PROPOSE_INTENT"


def test_blocking_identity_waits_for_user_instead_of_choosing_context():
    request = {
        "target": "Applicable identity",
        "reason": "Specific obligation cannot be determined without identity",
        "question": "Which identity applies?",
        "allow_skip": False,
    }
    result, model, _, _ = execute(
        [formation(action="REQUEST_USER_INPUT", request=request, unresolved=(gap("BLOCKING"),))]
    )
    assert result.decision.action == "REQUEST_USER_INPUT"
    assert not result.decision.request.allow_skip
    assert result.working_intent.geography is None
    assert len(model.payloads) == 1


def test_an_invented_context_reference_is_not_a_resolution_of_a_blocking_gap():
    with pytest.raises(PortError, match="unknown_evidence_reference"):
        execute([formation(goal=meaning("Guessed identity", ("context:guessed",)))])


def test_tool_failure_is_propagated_without_empty_success_feedback_or_retry():
    error = PortError(
        ControlError(category=ErrorCategory.MODEL_UNAVAILABLE, code="context_service_unavailable")
    )
    model = Model([lookup()])
    memory = Memory([error])
    agent = IntentFormationAgent(model=model, memory=memory, telemetry=Telemetry())
    with pytest.raises(PortError) as caught:
        asyncio.run(agent.step(envelope()))
    assert caught.value is error
    assert len(memory.calls) == len(model.payloads) == 1
    assert model.payloads[0]["capability_feedback"] == []


@pytest.mark.parametrize("strength", ["ALLOWED", "PREFERRED", "REQUIRED", "EXCLUSIVE"])
def test_context_control_does_not_rewrite_supported_requirement_strength(strength):
    requirement = {
        "meaning": meaning("Supported category"),
        "strength": strength,
        "polarity": "INCLUDE",
    }
    result, _, _, _ = execute([formation(requirements=(requirement,)), review(1)])
    assert result.decision.proposal.semantic_payload.requirements[0].strength == strength


def test_feedback_does_not_change_provider_response_schemas():
    root = Path("evals/intent-formation/results/pr13-calibrated-rerun-development")
    for output_type in [FormationResponse, FidelityReview]:
        baseline = json.loads(
            (root / f"{output_type.__name__}.schema.json").read_text(encoding="utf-8")
        )
        assert schema_hash(output_type) == baseline["sha256"]


def test_suppression_does_not_erase_the_previous_successful_truncation():
    _, _, memory, _ = execute(
        [
            lookup(kind="PERSONAL_STATE", refs=()),
            lookup(2, kind="PERSONAL_STATE", refs=()),
            lookup(3, kind="PERSONAL_STATE", refs=(), max_items=2),
            formation(4),
            review(4),
        ],
        [
            ContextResult(evidence=(item(),), truncated=True),
            ContextResult(evidence=(item(), item("context:b")), truncated=False),
        ],
    )
    assert len(memory.calls) == 2
