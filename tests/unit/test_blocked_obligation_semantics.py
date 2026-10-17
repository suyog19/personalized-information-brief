"""Unpaid distinction tests; independent semantic interpretation is separately measured."""

import asyncio
import json
from pathlib import Path

import pytest

from pib.agents.research.attention import assess_attention
from pib.core.attention import (
    AttentionContext,
    AttentionProposalV04,
    attention_selection,
    validate_attention,
    validate_attention_decision,
)
from pib.core.communication_meaning import rendering_meaning
from pib.core.final_brief import fingerprint
from pib.core.research import ResearchAssessment
from tests.unit.test_communication_meaning import boundary_case, decision_for
from tests.unit.test_final_brief import ScriptedModel


def checked(context, proposal, review):
    validate_attention(context, proposal, review, context.assembled_at, requirement_semantics=True)


def test_original_blocked_case_has_complete_research_and_explicit_unsent_obligation():
    context, proposal, review, _ = boundary_case("B")
    checked(context, proposal, review)
    meaning = proposal.communication_meanings[0]
    assert not context.needs[0].brief.outcome.unmet_requirements
    assert not meaning.unresolved_requirements
    assert proposal.needs[0].communication == "BLOCKED"
    assert proposal.needs[0].reconsider_at > context.assembled_at
    assert all(c.action == "BLOCK" for c in proposal.candidates)
    assert meaning.need_ref == context.needs[0].need_ref and meaning.blocked_reason
    decision = decision_for(context, proposal, review).model_copy(
        update={"review_version": "attention-review-v0.5"}
    )
    validate_attention_decision(context, decision)
    selection = attention_selection(context.needs[0], decision)
    assert not selection.communicate and not selection.selected_refs
    with pytest.raises(ValueError, match="not renderable"):
        rendering_meaning(meaning)


def test_frozen_case_is_preserved_and_no_new_duplicate_obligation_prose_is_needed():
    source = Path("evals/attention/development/communication-meaning-v0.1.json")
    frozen = json.loads(source.read_text(encoding="utf-8"))
    b = next(c for c in frozen["cases"] if c["case_id"] == "B")
    assert frozen["expectations"]["B-blocked"] == "ACCEPT"
    context = AttentionContext.model_validate(b["context"])
    proposal = AttentionProposalV04.model_validate(b["proposal"])
    assert not context.needs[0].brief.outcome.unmet_requirements
    assert not proposal.communication_meanings[0].unresolved_requirements
    assert proposal.needs[0].communication == "BLOCKED"
    assert proposal.communication_meanings[0].need_ref == context.needs[0].need_ref


@pytest.mark.parametrize("blocked", [False, True])
def test_communication_blockage_cannot_be_relabelled_unanswered_research(blocked):
    context, proposal, review, _ = boundary_case("B" if blocked else "A")
    meaning = proposal.communication_meanings[0].model_copy(
        update={
            "unresolved_requirements": (
                "The completed research is unanswered because it was not sent.",
            )
        }
    )
    proposal = proposal.model_copy(update={"communication_meanings": (meaning,)})
    with pytest.raises(ValueError, match="unanswered research"):
        checked(context, proposal, review)


@pytest.mark.parametrize("blocked", [False, True])
def test_actual_research_gaps_survive_independently_of_communication_state(blocked):
    context, proposal, review, _ = boundary_case("B" if blocked else "A")
    need = context.needs[0]
    outcome = need.brief.outcome.model_copy(
        update={
            "assessment": ResearchAssessment.PARTIAL,
            "unmet_requirements": ("Requested independent corroboration was unavailable.",),
        }
    )
    need = need.model_copy(update={"brief": need.brief.model_copy(update={"outcome": outcome})})
    context = context.model_copy(update={"needs": (need,)})
    with pytest.raises(ValueError, match="unanswered research"):
        checked(context, proposal, review)
    meaning = proposal.communication_meanings[0].model_copy(
        update={"unresolved_requirements": ("An independent source could not be obtained.",)}
    )
    checked(context, proposal.model_copy(update={"communication_meanings": (meaning,)}), review)


@pytest.mark.parametrize(
    "defect", ["suppress", "no_reconsideration", "foreign_need", "lost_candidates"]
)
def test_empty_research_gaps_never_excuse_losing_the_communication_obligation(defect):
    context, proposal, review, _ = boundary_case("B")
    if defect == "suppress":
        proposal = proposal.model_copy(
            update={
                "candidates": tuple(
                    c.model_copy(update={"action": "SUPPRESS"}) for c in proposal.candidates
                )
            }
        )
    elif defect == "no_reconsideration":
        proposal = proposal.model_copy(
            update={"needs": (proposal.needs[0].model_copy(update={"reconsider_at": None}),)}
        )
    elif defect == "foreign_need":
        proposal = proposal.model_copy(
            update={
                "communication_meanings": (
                    proposal.communication_meanings[0].model_copy(update={"need_ref": "foreign"}),
                )
            }
        )
    else:
        proposal = proposal.model_copy(update={"candidates": ()})
    with pytest.raises(ValueError):
        checked(context, proposal, review)


def test_corrected_policy_is_versioned_and_legacy_decisions_remain_readable():
    context, proposal, review, _ = boundary_case("B")
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])

    async def check():
        pass

    decision = asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="distinction",
            revalidate=check,
            now=lambda: context.assembled_at,
            semantic_meaning=True,
            requirement_semantics=True,
        )
    )
    assert decision.review_version == "attention-review-v0.5"
    assert model.requests[0].prompt_version == "attention-proposal-v0.10"
    assert model.requests[1].prompt_version == "attention-review-v0.9"
    validate_attention_decision(context, decision)
    old = decision_for(context, proposal, review)
    original = fingerprint(old.model_dump(mode="json"))
    validate_attention_decision(context, old)
    assert fingerprint(old.model_dump(mode="json")) == original


def test_fidelity_can_cite_known_policy_or_assessment_without_accepting_foreign_refs():
    from pib.core.final_brief import FidelityResponse, validate_fidelity_references

    context, proposal, _, _ = boundary_case("B")
    brief = context.needs[0].brief
    for ref in (context.needs[0].need_ref, brief.assessments[0].assessment_ref):
        response = FidelityResponse(
            verdict="REJECT",
            summary="Independent objection.",
            objections=(
                {
                    "severity": "MATERIAL",
                    "category": "OMISSION",
                    "message": "Retain the obligation.",
                    "context_refs": (ref,),
                },
            ),
        )
        validate_fidelity_references(brief, response, meaning=proposal.communication_meanings[0])
        with pytest.raises(ValueError, match="known input citations"):
            validate_fidelity_references(brief, response)
    foreign = response.model_copy(
        update={
            "objections": (
                response.objections[0].model_copy(update={"context_refs": ("foreign",)}),
            )
        }
    )
    with pytest.raises(ValueError, match="known input citations"):
        validate_fidelity_references(brief, foreign, meaning=proposal.communication_meanings[0])


def test_independent_review_wire_schema_uses_the_existing_strict_contract():
    from pib.model.schema import structured_schema
    from scripts.cluster4_blocked_obligation_study import ContractChallenge

    schema = structured_schema(ContractChallenge)
    pending = [schema]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            if value.get("type") == "object":
                assert value.get("additionalProperties") is False
                assert set(value["required"]) == set(value["properties"])
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
