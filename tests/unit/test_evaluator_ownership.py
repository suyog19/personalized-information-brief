"""Boundary regressions, not claims of real-model semantic quality."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.agents.research.attention import assess_attention
from pib.core.attention import attention_selection
from pib.core.final_brief import semantic_rendering_package
from scripts.cluster4_blocked_obligation_study import attention_case_input, fidelity_case_input
from tests.unit.test_brief_rendering import rendered
from tests.unit.test_communication_meaning import boundary_case, decision_for
from tests.unit.test_final_brief import ScriptedModel


async def revalidate():
    pass


@pytest.mark.parametrize("invalid", [False, True])
def test_production_attention_and_calibration_have_identical_ownership(invalid):
    context, proposal, review, content = boundary_case()
    if invalid:
        meaning = proposal.communication_meanings[0].model_copy(
            update={"essential_qualifications": ()}
        )
        proposal = proposal.model_copy(update={"communication_meanings": (meaning,)})
        review = type(review).model_validate(
            {
                **review.model_dump(),
                "verdict": "REJECT",
                "objections": (
                    {
                        "severity": "MATERIAL",
                        "category": "OMISSION",
                        "message": "Proposal drops material qualifications.",
                        "context_refs": (context.needs[0].need_ref,),
                    },
                ),
            }
        )
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])
    operation = assess_attention(
        model,
        context,
        decision_ref="ownership",
        revalidate=revalidate,
        now=lambda: context.assembled_at,
        semantic_meaning=True,
        requirement_semantics=True,
    )
    if invalid:
        with pytest.raises(ValueError, match="veto"):
            asyncio.run(operation)
    else:
        assert asyncio.run(operation).review.verdict == "ACCEPT"
    actual = json.loads(model.requests[1].input_json)
    combined = {
        "context": context.model_dump(mode="json"),
        "proposal": proposal.model_dump(mode="json"),
        "content": content.model_dump(mode="json"),
    }
    assert actual == attention_case_input(combined)
    assert set(actual) == {"full_context", "proposal"}
    assert "content" not in actual


def test_production_fidelity_receives_gap_and_independently_vetoes_its_omission():
    context, proposal, review, content = boundary_case()
    need = context.needs[0]
    outcome = type(need.brief.outcome).model_validate(
        {
            **need.brief.outcome.model_dump(),
            "assessment": "PARTIAL",
            "unmet_requirements": ("Independent corroboration unavailable.",),
        }
    )
    brief = need.brief.model_copy(update={"outcome": outcome, "eligibility": "QUALIFIED"})
    context = context.model_copy(update={"needs": (need.model_copy(update={"brief": brief}),)})
    meaning = proposal.communication_meanings[0].model_copy(
        update={
            "unresolved_requirements": ("Independent corroboration has not been obtained.",),
        }
    )
    proposal = proposal.model_copy(update={"communication_meanings": (meaning,)})
    approved = decision_for(context, proposal, review).model_copy(
        update={"review_version": "attention-review-v0.5"}
    )
    selection = attention_selection(context.needs[0], approved)
    package = semantic_rendering_package(brief, selection, meaning)
    assert not content.unresolved_requirements
    model = ScriptedModel(
        [
            rendered(package, content),
            {
                "verdict": "REJECT",
                "summary": "Actual rendering loses the research gap.",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "OMISSION",
                        "message": "Missing unavailable independent corroboration.",
                        "context_refs": [brief.outcome.outcome_ref],
                    }
                ],
            },
        ]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            brief,
            selection=selection,
            communication_meaning=meaning,
            operation_ref="gap",
            now=lambda: context.assembled_at,
        )
    )
    assert result.disposition == "WITHHELD"
    assert len(model.requests) == 2
    actual = json.loads(model.requests[1].input_json)
    assert actual == fidelity_case_input(context, approved, content)
    assert actual["rendering_package"]["approved_research"]["outcome"]["unmet_requirements"]
    assert actual["rendering_package"]["reviewed_communication_meaning"]["unresolved_requirements"]
    assert not actual["content"]["unresolved_requirements"]


def test_fidelity_objections_can_cite_actual_requirement_and_selection_lineage_only():
    from pib.core.final_brief import FidelityResponse, validate_fidelity_references

    context, proposal, review, _ = boundary_case()
    brief = context.needs[0].brief
    meaning = proposal.communication_meanings[0]
    selection = attention_selection(context.needs[0], decision_for(context, proposal, review))
    expression = brief.requirements.goal.evidence_refs[0]
    for ref in (
        expression,
        selection.decision_ref,
        brief.research_review_ref,
        brief.outcome.run_ref,
        brief.observations[0].tool_operation_ref,
    ):
        response = FidelityResponse(
            verdict="REJECT",
            summary="Cited requirement omission.",
            objections=(
                {
                    "severity": "MATERIAL",
                    "category": "OMISSION",
                    "message": "The rendering omits an original requirement.",
                    "context_refs": (ref,),
                },
            ),
        )
        validate_fidelity_references(brief, response, selection, meaning=meaning)
        with pytest.raises(ValueError, match="known input citations"):
            validate_fidelity_references(brief, response, selection)
    foreign = FidelityResponse(
        verdict="REJECT",
        summary="Foreign ref.",
        objections=(
            {
                "severity": "MATERIAL",
                "category": "OMISSION",
                "message": "Unknown citation.",
                "context_refs": ("foreign-requirement-not-in-input",),
            },
        ),
    )
    with pytest.raises(ValueError, match="known input citations"):
        validate_fidelity_references(brief, foreign, selection, meaning=meaning)
