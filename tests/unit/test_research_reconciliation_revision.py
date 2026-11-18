"""Scripted bounded correction on production ResearchExecution; no semantic pass claim."""

import copy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.agents.research.agent import ResearchAgent
from pib.agents.research.models import ResearchDecision, WorldResearchSynthesis
from pib.core.errors import ErrorCategory, PortError
from pib.core.research_review import research_revision_allowed, validate_publication_review
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail
from tests.capability_support import StaticCapabilities
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_world_no_update_semantics import review, values


def test_world_synthesis_v03_guides_reconciliation_without_mandatory_mutation():
    _, proposal, observations, _ = values()
    data = proposal.model_dump(mode="json")
    data["world_knowledge"] = None
    model = Model(data)
    input = context(
        world_knowledge_available=True,
        world_context=proposal.world_knowledge.context,
        observations=observations,
    ).model_copy(update={"intent": values()[0], "observed_at": proposal.outcome.evaluated_at})
    result = run(ResearchAgent(model=model).propose(input, operation_ref="propose:new"))
    assert not result.world_knowledge.updates
    request = model.calls[0][0]
    assert request.prompt_version == "world-synthesis-v0.3-research-prompt-v0.17"
    assert "RELATIONSHIP-only update" in request.instructions
    assert "already reusable, unnecessary" in request.instructions
    assert "reviewer's suggestion" in request.instructions
    boundary = Model(data)
    run(
        ResearchAgent(model=boundary, world_attention_boundary=True).propose(
            input, operation_ref="propose:attention-boundary"
        )
    )
    request = boundary.calls[0][0]
    assert request.prompt_version.endswith("-attention-boundary-v0.1")
    assert "Never embed a user's communication rules" in request.instructions
    assert "does not" in request.instructions
    assert "Factual World / attention boundary" not in model.calls[0][0].instructions
    legacy = Model(data)
    run(
        ResearchAgent(
            model=legacy,
            world_synthesis_version="v0.2",
            synthesis_prompt_version="research-prompt-v0.15",
        ).propose(input, operation_ref="propose:legacy")
    )
    assert "Reusable reconciliation" not in legacy.calls[0][0].instructions
    assert legacy.calls[0][0].prompt_version == "world-synthesis-v0.2-research-prompt-v0.15"


@pytest.mark.parametrize("revisions,remaining", [(0, 3), (1, 3), (0, 1)])
def test_material_omission_has_one_bounded_correction(revisions, remaining):
    result, _ = review(values(material=True))
    assert research_revision_allowed(result, revisions=revisions, remaining_actions=remaining) == (
        revisions == 0 and remaining > 1
    )


@pytest.mark.parametrize(
    "category",
    [
        "security",
        "privacy",
        "authorization",
        "evidence_integrity",
        "financial",
        "unknown_category",
        "false_equivalence",
    ],
)
def test_nonrepairable_or_unknown_objections_never_receive_semantic_retry(category):
    result, _ = review(values(material=True, category=category))
    assert not research_revision_allowed(result, revisions=0, remaining_actions=10)


def test_critical_issue_is_a_stop_even_with_repairable_category():
    items = values(material=True)
    items[3]["issues"][0]["severity"] = "CRITICAL"
    result, _ = review(items)
    assert not research_revision_allowed(result, revisions=0, remaining_actions=10)


class ReconciliationModel:
    def __init__(self, mode):
        self.mode, self.calls, self.reviews = mode, [], 0
        self.items = values()

    async def generate(self, request, output_type):
        payload = json.loads(request.input_json)
        self.calls.append((request, output_type, payload))
        if output_type is ResearchDecision:
            output = {"action": "finish", "skill": "synthesis", "summary": "Bounded synthesis"}
        elif output_type is WorldResearchSynthesis:
            repaired = (
                bool(payload["evaluator_objections"] or payload.get("correction_feedback"))
                and self.mode == "repair"
            )
            proposal = values(relationship="proposed" if repaired else "absent")[1]
            output = proposal.model_dump(mode="json")
            output["outcome"]["evaluated_at"] = payload["observed_at"]
            output["briefing"]["observed_through"] = payload["observed_at"]
            updates = output["world_knowledge"]["updates"]
            if updates:
                updates[0]["identity_ref"] = payload["new_world_identity_refs"][0]
            output["world_knowledge"] = {"updates": updates}
        else:
            self.reviews += 1
            material = self.mode != "no_update" and (self.reviews == 1 or self.mode != "repair")
            output = copy.deepcopy(values(material=material)[3])
            if material:
                output["verdict"] = "REJECT"
            if self.mode == "unsupported":
                output["issues"][0]["category"] = "false_equivalence"
        return ModelResponse(
            output=output, provider="scripted", model="fixture", usage=ModelUsage()
        )


async def configured(monkeypatch, mode):
    execution, launch, _, authorization, _, sessions, observations = fixture(monkeypatch)
    model = ReconciliationModel(mode)
    launch = launch.model_copy(
        update={
            "program": launch.program.model_copy(
                update={"world_knowledge_approval_ref": "fixture"}
            ),
            "start": launch.start.model_copy(
                update={
                    "versions": launch.start.versions.model_copy(
                        update={
                            "capability_versions": {
                                "world-knowledge": "v0.1",
                                "world-review": "v0.7",
                                "world-synthesis": "v0.3",
                            }
                        }
                    )
                }
            ),
        }
    )
    sessions.value = launch
    execution.model = model
    execution.capabilities = StaticCapabilities(enable_world_knowledge=True)
    execution.world_knowledge = SimpleNamespace(
        revalidate_for_use=AsyncMock(),
        revalidate_run=AsyncMock(),
        revalidate=AsyncMock(),
    )
    record = await runtime_record(execution, launch, observations)
    record = record.model_copy(
        update={
            "working_state": {
                **record.working_state,
                "world_context": [
                    r.model_dump(mode="json") for r in model.items[1].world_knowledge.context
                ],
            }
        }
    )
    return execution, record, sessions, model, authorization


@pytest.mark.parametrize("mode", ["repair", "persistent", "no_update", "unsupported"])
def test_existing_execution_revises_once_and_never_finishes_rejected_first_proposal(
    monkeypatch, mode
):
    async def exercise():
        execution, record, sessions, model, _ = await configured(monkeypatch, mode)
        first = await execution.step(record)
        if mode in {"no_update", "unsupported"}:
            assert first.result_ref and model.reviews == 1
            assert sessions.finished.disposition == (
                "SUPPORTED" if mode == "no_update" else "WITHHELD"
            )
            return
        assert first.result_ref is None and sessions.finished is None
        assert first.working_state["review_attempts"] == 1
        assert first.working_state["objections"]
        assert not any(
            e.kind in {"publication.decision", "brief.composition.started"} for e in sessions.events
        )
        # Runtime persists this working state before admitting the next logical step.
        second = await execution.step(
            record.model_copy(update={"working_state": first.working_state})
        )
        assert second.result_ref and model.reviews == 2
        assert second.working_state["review_attempts"] == 1
        assert sessions.finished.disposition == ("SUPPORTED" if mode == "repair" else "WITHHELD")
        proposals = [p for _, t, p in model.calls if t is WorldResearchSynthesis]
        assert proposals[1]["evaluator_objections"] == first.working_state["objections"]
        reviews = [
            p
            for _, t, p in model.calls
            if t is not WorldResearchSynthesis and t is not ResearchDecision
        ]
        assert proposals[1]["world_context"] == reviews[1]["proposal"]["world_knowledge"]["context"]
        assert reviews[0]["proposal"]["world_knowledge"]["updates"] == []
        updates = sessions.finished.proposal.world_knowledge.updates
        assert [u.kind for u in updates] == (["RELATIONSHIP"] if mode == "repair" else [])
        assert all(r.revision == 1 for r in sessions.finished.proposal.world_knowledge.context)
        assert len({r.operation_ref for r, _, _ in model.calls}) == len(model.calls)
        assert [e.data["verdict"] for e in sessions.events if e.kind == "evaluation.completed"] == (
            ["REJECT", "ACCEPT"] if mode == "repair" else ["REJECT", "REJECT"]
        )

    run(exercise())


@pytest.mark.parametrize(
    "error",
    [
        (ErrorCategory.AUTHORIZATION_DENIED, "AUTHORIZATION"),
        (ErrorCategory.INVALID_OPERATION, "EVIDENCE_INTEGRITY"),
        (ErrorCategory.RESOURCE_LIMIT_REACHED, "FINANCIAL_LIMIT"),
    ],
)
def test_hard_failure_after_objection_propagates_without_further_model_dispatch(monkeypatch, error):
    async def exercise():
        execution, record, sessions, model, _ = await configured(monkeypatch, "repair")
        first = await execution.step(record)
        execution.tools.revalidate_evidence = AsyncMock(side_effect=fail(*error))
        count = len(model.calls)
        with pytest.raises(PortError):
            await execution.step(record.model_copy(update={"working_state": first.working_state}))
        assert len(model.calls) == count and sessions.finished is None

    run(exercise())


@pytest.mark.parametrize("code", ["WORLD_KNOWLEDGE_DISABLED", "WORLD_SOURCE_REVOKED"])
def test_world_context_revalidation_denial_prevents_model_dispatch(monkeypatch, code):
    async def exercise():
        execution, record, sessions, model, _ = await configured(monkeypatch, "repair")
        execution.world_knowledge.revalidate_for_use.side_effect = fail(
            ErrorCategory.AUTHORIZATION_DENIED, code
        )
        with pytest.raises(PortError, match=code):
            await execution.step(record)
        execution.world_knowledge.revalidate_for_use.assert_awaited_once()
        assert not model.calls and sessions.finished is None

    run(exercise())


def test_corrected_relationship_cannot_reuse_first_material_review():
    rejected, _ = review(values(material=True))
    intent, corrected, observations, _ = values(relationship="proposed")
    with pytest.raises(ValueError):
        validate_publication_review(
            intent,
            corrected,
            observations,
            rejected,
            continuity_review=True,
            continuity_review_version="v0.7",
        )


@pytest.mark.parametrize("judgment", ["DUPLICATE", "UNRESOLVED"])
def test_identity_veto_cannot_receive_semantic_omission_retry(judgment):
    result, _ = review(values(material=True))
    checks = (result.continuity_checks[0].model_copy(update={"judgment": judgment}),)
    result = result.model_copy(update={"continuity_checks": checks})
    assert not research_revision_allowed(result, revisions=0, remaining_actions=10)


@pytest.mark.parametrize("version", ["v0.1", "v0.2", "v0.3"])
def test_qualification_authorship_versions_preserve_material_caveats_and_stage_boundary(version):
    from pib.agents.research.agent import ResearchReviewer

    _, proposal, observations, wire = values()
    data = proposal.model_dump(mode="json")
    # The synthesis response contains proposed updates; consulted history is input,
    # not provider-owned output. Persisted WorldProposal is a different contract.
    data["world_knowledge"] = {"updates": data["world_knowledge"]["updates"]}
    model = Model(data)
    research_input = context(
        world_knowledge_available=True,
        world_context=proposal.world_knowledge.context,
        observations=observations,
    ).model_copy(update={"intent": values()[0], "observed_at": proposal.outcome.evaluated_at})
    run(
        ResearchAgent(
            model=model, qualification_provenance=True, qualification_provenance_version=version
        ).propose(research_input, operation_ref="qualification:author")
    )
    request = model.calls[0][0]
    assert request.prompt_version.endswith("-qualification-provenance-" + version)
    assert ("Operational decisions" in request.instructions) == (version in {"v0.2", "v0.3"})
    assert "Preserve every material uncertainty" in request.instructions
    reviewer = Model(wire)
    run(
        ResearchReviewer(model=reviewer).review(
            values()[0],
            proposal,
            observations,
            operation_ref="qualification:review",
            assessed_at=proposal.outcome.evaluated_at,
            continuity_review=True,
            continuity_review_version="v0.7",
            qualification_provenance=True,
            qualification_provenance_version=version,
        )
    )
    request = reviewer.calls[0][0]
    assert request.prompt_version.endswith("-qualification-provenance-" + version)
    assert ("Operational decisions" in request.instructions) == (version in {"v0.2", "v0.3"})
    assert (
        "retain it and permit later withholding" in request.instructions
        if version == "v0.2"
        else "retain it globally" in request.instructions
    )
