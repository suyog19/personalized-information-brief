import json

import pytest
from pydantic import TypeAdapter, ValidationError

from pib.agents.intent_formation.models import (
    AgentDecision,
    AgentStep,
    Authority,
    ClarificationRequest,
    FidelityReview,
    FormationPolicy,
    IntentProposal,
    Lifecycle,
    Meaning,
    ReviewStatus,
    SemanticOutcome,
    WorkingIntent,
)
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.runtime.models import ResourceLimits, ResourceUsage, RunSnapshot, RunStatus


def versions() -> VersionEnvelope:
    return VersionEnvelope(
        agent_definition="v0.1",
        agent_contract="v0.1",
        prompt="v0.1",
        schema_version="v0.1",
        semantic_policy="v0.1",
        model_provider="test",
        model="test",
        runtime="v0.1",
        runtime_configuration="test",
    )


def proposal_data() -> dict:
    return {
        "semantic_payload": {
            "revision": 2,
            "goal": {
                "text": "Explain a subject",
                "authority": "CURRENT_USER",
                "evidence_refs": ["turn:1"],
            },
        },
        "provenance_refs": ["turn:1"],
        "fidelity_review": {"status": "PASS", "reviewed_revision": 2},
        "clarification_count": 0,
        "agent_definition_version": "v0.1",
    }


def test_proposal_round_trips_without_becoming_canonical():
    proposal = IntentProposal.model_validate(proposal_data())
    output = TypeAdapter(SemanticOutcome).validate_json(
        json.dumps({"outcome": "PROPOSAL_READY", "proposal": proposal.model_dump(mode="json")})
    )
    assert output.outcome == "PROPOSAL_READY"
    assert "receipt" not in output.model_dump()
    assert IntentProposal.model_validate_json(proposal.model_dump_json()) == proposal


@pytest.mark.parametrize("status", ["REVISE", "CLARIFY"])
def test_proposal_rejects_nonpassing_review(status):
    data = proposal_data()
    data["fidelity_review"]["status"] = status
    with pytest.raises(ValidationError):
        IntentProposal.model_validate(data)


def test_proposal_rejects_stale_review():
    data = proposal_data()
    data["fidelity_review"]["reviewed_revision"] = 1
    with pytest.raises(ValidationError):
        IntentProposal.model_validate(data)


def test_proposal_requires_provenance():
    data = proposal_data()
    data["provenance_refs"] = []
    with pytest.raises(ValidationError):
        IntentProposal.model_validate(data)


def test_partial_working_intent_is_valid_and_durable_json_round_trips():
    intent = WorkingIntent()
    assert intent.goal is None
    assert intent.lifecycle == Lifecycle.UNRESOLVED
    assert WorkingIntent.model_validate_json(intent.model_dump_json()) == intent


def test_meaning_requires_evidence_without_manufacturing_resolution():
    with pytest.raises(ValidationError):
        Meaning(text="location", authority=Authority.CURRENT_USER)
    assert Meaning(text="location", authority=Authority.UNRESOLVED).evidence_refs == ()
    with pytest.raises(ValidationError):
        WorkingIntent(lifecycle=Lifecycle.RECURRING)


@pytest.mark.parametrize("value", [-1, 4, True, "2"])
def test_clarification_budget_is_strict_and_bounded(value):
    with pytest.raises(ValidationError):
        FormationPolicy(clarification_budget=value)


@pytest.mark.parametrize("value", [0, -1, True, "10"])
def test_resource_limits_are_strict(value):
    with pytest.raises(ValidationError):
        ResourceLimits(max_model_calls=value)


def test_clarification_selection_requires_distinct_candidates():
    for candidates in [[], ["candidate:1", "candidate:1"]]:
        with pytest.raises(ValidationError):
            ClarificationRequest.model_validate(
                {
                    "target": "subject",
                    "reason": "blocking",
                    "question": "Which subject?",
                    "response_mode": "SINGLE_SELECT",
                    "candidate_refs": candidates,
                }
            )


def test_decision_payload_is_discriminated_and_closed():
    adapter = TypeAdapter(AgentDecision)
    with pytest.raises(ValidationError):
        adapter.validate_python({"action": "REQUEST_USER_INPUT"})
    with pytest.raises(ValidationError):
        adapter.validate_python({"action": "ASSESS_UNCERTAINTY", "proposal": proposal_data()})
    with pytest.raises(ValidationError):
        adapter.validate_python({"action": "COMPLETE", "canonical_ref": "intent:1"})


def test_model_cannot_add_trusted_identity_to_proposal():
    data = proposal_data()
    data["principal"] = {"user_id": "other-user"}
    with pytest.raises(ValidationError):
        IntentProposal.model_validate(data)


def test_whitespace_evidence_reference_rejected():
    with pytest.raises(ValidationError):
        Meaning(text="subject", authority=Authority.CURRENT_USER, evidence_refs=("  ",))


def test_runtime_status_cannot_confuse_wait_cancel_or_failure():
    base = {
        "agent_run_id": "run:1",
        "revision": 0,
        "versions": versions(),
        "usage": ResourceUsage(),
    }
    with pytest.raises(ValidationError):
        RunSnapshot(**base, status=RunStatus.WAITING_FOR_USER)
    with pytest.raises(ValidationError):
        RunSnapshot(**base, status=RunStatus.FAILED)
    cancelled = RunSnapshot(**base, status=RunStatus.CANCELLED)
    assert RunSnapshot.model_validate_json(cancelled.model_dump_json()) == cancelled


def test_error_boundary_has_safe_category_and_operation_reference():
    error = PortError(
        ControlError(
            category=ErrorCategory.MODEL_UNAVAILABLE, code="transient", operation_ref="operation:1"
        )
    )
    assert str(error) == "MODEL_UNAVAILABLE: transient"


def test_local_schema_can_be_exported_without_provider_acceptance_claim():
    schema = IntentProposal.model_json_schema()
    assert schema["additionalProperties"] is False
    assert "fidelity_review" in schema["required"]
    assert FidelityReview(status=ReviewStatus.PASS, reviewed_revision=0).findings == ()


def test_agent_step_rejects_proposal_for_different_working_state():
    proposal = IntentProposal.model_validate(proposal_data())
    with pytest.raises(ValidationError, match="current working state"):
        AgentStep.model_validate(
            {
                "working_intent": WorkingIntent().model_dump(),
                "decision": {"action": "PROPOSE_INTENT", "proposal": proposal.model_dump()},
            }
        )


def test_controlled_semantic_stop_needs_no_canonical_receipt():
    decision = TypeAdapter(AgentDecision).validate_python(
        {
            "action": "COMPLETE",
            "outcome": {
                "reason_code": "blocking_unresolved",
                "unresolved_items": [
                    {
                        "item_ref": "gap:1",
                        "target": "subject",
                        "classification": "BLOCKING",
                        "reason": "insufficient evidence",
                    }
                ],
            },
        }
    )
    assert decision.action == "COMPLETE"


def test_cancelled_status_cannot_retain_pending_input():
    with pytest.raises(ValidationError, match="only while waiting"):
        RunSnapshot.model_validate(
            {
                "agent_run_id": "run:1",
                "status": "CANCELLED",
                "revision": 1,
                "versions": versions().model_dump(),
                "usage": {},
                "pending_input": {
                    "interaction_ref": "interaction:1",
                    "input_schema_version": "v0.1",
                    "payload": {},
                },
            }
        )
