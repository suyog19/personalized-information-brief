"""Shared policy join, immutable legacy versions and independent veto controls."""

import asyncio
import json

import pytest

from pib.agents.research.attention import (
    OBLIGATION_PROPOSAL_INSTRUCTIONS,
    OBLIGATION_REVIEW_INSTRUCTIONS,
    OBLIGATION_SEMANTICS_GUIDANCE,
    assess_attention,
    obligation_review_input,
)
from pib.core.attention import (
    AttentionCommitment,
    attention_refs,
    effective_attention_policy,
    validate_attention,
    validate_attention_decision,
)
from tests.unit.test_communication_meaning import boundary_case
from tests.unit.test_final_brief import ScriptedModel


@pytest.mark.parametrize("action", ["SUPPRESS", "DEFER", "BLOCK"])
def test_protected_candidate_join_does_not_inherit_need_blocked_action(action):
    context, proposal, review, _ = boundary_case("B")
    protected = context.needs[0].protected
    refs = {r for r, (_, f) in context.candidates.items() if f in protected}
    proposal = proposal.model_copy(
        update={
            "candidates": tuple(
                c.model_copy(update={"action": action}) if c.candidate_ref in refs else c
                for c in proposal.candidates
            )
        }
    )
    actual = obligation_review_input(context, proposal)
    for row in actual["obligation_rows"]:
        need, finding = context.candidates[row["candidate_ref"]]
        judgment = next(n for n in proposal.needs if n.need_ref == need.need_ref)
        _, effective = effective_attention_policy(need, judgment)
        assert row["effectively_protected"] == (finding in effective)
        assert row["proposed_need_communication"] == "BLOCKED"
        if row["candidate_ref"] in refs:
            assert row["proposed_candidate_action"] == action
    if action == "BLOCK":
        validate_attention(
            context, proposal, review, context.assembled_at, requirement_semantics=True
        )
    else:
        # A false independent ACCEPT is powerless to waive protected-candidate policy.
        assert review.verdict == "ACCEPT"
        with pytest.raises(ValueError, match="suppresses protected finding"):
            validate_attention(
                context, proposal, review, context.assembled_at, requirement_semantics=True
            )


@pytest.mark.parametrize("action", ["SUPPRESS", "DEFER"])
def test_discretionary_candidates_can_suppress_or_defer_without_cancelling_commitments(action):
    context, proposal, review, _ = boundary_case("A")
    other = next(c for c in proposal.candidates if c.action == "DEFER")
    proposal = proposal.model_copy(
        update={
            "candidates": tuple(
                c.model_copy(
                    update={
                        "action": action,
                        "reconsider_at": c.reconsider_at if action == "DEFER" else None,
                    }
                )
                if c.candidate_ref == other.candidate_ref
                else c
                for c in proposal.candidates
            )
        }
    )
    if action == "DEFER":
        need = context.needs[0]
        commitment = AttentionCommitment(
            commitment_ref="existing-open",
            tracking_ref=need.tracking_ref,
            canonical_ref=need.brief.intent.canonical_ref,
            canonical_version=need.brief.intent.canonical_version,
            edit_token=need.edit_token,
            candidate_ref=other.candidate_ref,
            decision_ref="prior",
            version=1,
            state="OPEN",
            reconsider_at=other.reconsider_at,
            expires_at=context.expires_at,
        )
        context = context.model_copy(update={"commitments": (commitment,)})
        review = review.model_copy(update={"checked_refs": tuple(sorted(attention_refs(context)))})
        from pib.core.attention import CommitmentResolution

        proposal = proposal.model_copy(
            update={
                "commitments": (
                    CommitmentResolution(
                        commitment_ref=commitment.commitment_ref,
                        action="RECONSIDER",
                        replacement_candidate_ref=other.candidate_ref,
                        reconsider_at=other.reconsider_at,
                        rationale="The future commitment remains pending.",
                    ),
                )
            }
        )
    validate_attention(context, proposal, review, context.assembled_at, requirement_semantics=True)
    if action == "DEFER":
        assert context.commitments[0].state == "OPEN"
        assert context.commitments[0].resolution == "PENDING"


def test_need_level_silence_cannot_mask_candidate_send():
    context, proposal, review, _ = boundary_case("A")
    proposal = proposal.model_copy(
        update={"needs": (proposal.needs[0].model_copy(update={"communication": "SILENT"}),)}
    )
    with pytest.raises(ValueError, match="disposition differs"):
        validate_attention(
            context, proposal, review, context.assembled_at, requirement_semantics=True
        )


@pytest.mark.parametrize("alternative", [False, True])
@pytest.mark.parametrize("false_rejection", [False, True])
def test_new_proposer_and_evaluator_share_semantics_and_retain_independent_veto(
    alternative, false_rejection
):
    context, proposal, review, _ = boundary_case("B")
    if alternative:
        meaning = proposal.communication_meanings[0].model_copy(
            update={
                "blocked_reason": "The prohibited trial exclusion is essential to interpreting "
                "the apparent period; no faithful permitted statement is available.",
            }
        )
        proposal = proposal.model_copy(update={"communication_meanings": (meaning,)})
    if false_rejection:
        review = review.model_copy(update={"verdict": "REJECT"})
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])

    async def revalidate():
        pass

    operation = assess_attention(
        model,
        context,
        decision_ref="new-policy",
        revalidate=revalidate,
        now=lambda: context.assembled_at,
        semantic_meaning=True,
        requirement_semantics=True,
        obligation_consistency=True,
    )
    if false_rejection:
        with pytest.raises(ValueError, match="veto"):
            asyncio.run(operation)
    else:
        decision = asyncio.run(operation)
        assert decision.review_version == "attention-review-v0.6"
        validate_attention_decision(context, decision)
    assert model.requests[0].prompt_version == "attention-proposal-v0.12"
    assert model.requests[1].prompt_version == "attention-review-v0.11"
    assert model.requests[0].instructions == OBLIGATION_PROPOSAL_INSTRUCTIONS
    assert model.requests[1].instructions == OBLIGATION_REVIEW_INSTRUCTIONS
    for request in model.requests:
        assert request.instructions.count(OBLIGATION_SEMANTICS_GUIDANCE) == 1
    assert json.loads(model.requests[1].input_json) == obligation_review_input(context, proposal)


def test_extra_expression_reference_is_not_silently_repaired_into_policy_authority():
    context, proposal, _, _ = boundary_case("A")
    need = context.needs[0]
    judgment = proposal.needs[0].model_copy(
        update={
            "policy_status": "ASSESSED",
            "communication_obligation": "REQUIRED",
            "policy_basis_refs": (need.brief.intent.canonical_ref, "expression-evidence"),
        }
    )
    proposal = proposal.model_copy(update={"needs": (judgment,)})
    with pytest.raises(ValueError, match="exact canonical basis"):
        obligation_review_input(context, proposal)
    assert proposal.needs[0].policy_basis_refs[-1] == "expression-evidence"
