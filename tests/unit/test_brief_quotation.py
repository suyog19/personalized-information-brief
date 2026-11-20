"""Unpaid coverage of the quotation handoff and release rules."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.brief_quotation import (
    BriefQuotation,
    DeliveryInstruction,
    QuotationJudgment,
    quotation_candidates,
    validate_quotation_judgments,
)
from pib.core.final_brief import rendering_package, validate_composition
from tests.unit.test_brief_approved_qualifications import dated_case
from tests.unit.test_brief_rendering import ACCEPT, rendered
from tests.unit.test_final_brief import ScriptedModel


@pytest.mark.parametrize("permitted", [True, False])
def test_exact_selected_quote_is_reviewed_separately_from_restricted_prose(permitted):
    input, selection, _, content, _ = dated_case()
    selected = next(f for f in input.outcome.findings if f.finding_ref in selection.selected_refs)
    assessment_ref = selected.assessment_refs[0]
    assessment = next(a for a in input.assessments if a.assessment_ref == assessment_ref)
    exact = "Review before accepting the suggestion. Afterwards, check it again for errors."
    input = input.model_copy(
        update={
            "delivery_instructions": (
                DeliveryInstruction(
                    kind="EXACT_QUOTATION",
                    finding_refs=(selected.finding_ref,),
                    requirement_index=None,
                ),
            ),
            "assessments": tuple(
                a.model_copy(update={"supporting_excerpt": exact})
                if a.assessment_ref == assessment_ref
                else a
                for a in input.assessments
            ),
            "observations": tuple(
                s.model_copy(update={"excerpt": f"{s.excerpt}\n{exact}"})
                if s.observation_ref == assessment.observation_ref
                else s
                for s in input.observations
            ),
        }
    )
    source_refs = frozenset(item.observation_ref for item in input.observations)
    quotes = quotation_candidates(
        input.outcome.findings,
        selection,
        input.assessments,
        input.observations,
        display_refs=frozenset(),
        exception_refs=source_refs,
    )
    (quote,) = quotes
    source = next(s for s in input.observations if s.observation_ref == quote.observation_ref)
    assert quote.finding_ref in selection.selected_refs
    package = rendering_package(
        input, selection, version="brief-rendering-package-v0.5", quotes=quotes
    )
    draft = rendered(package, content)
    draft["result"]["quotations"] = [
        {"finding_ref": quote.finding_ref, "assessment_ref": quote.assessment_ref}
    ]
    model = ScriptedModel(
        [
            draft,
            {
                **ACCEPT,
                "quotation_judgments": [
                    {
                        "assessment_ref": quote.assessment_ref,
                        "verdict": "ACCEPT",
                        "purpose": "PRIVATE_RESEARCH",
                        "work_ref": "source-work",
                        "work_title": source.source_title or str(source.source_url),
                        "author": None,
                        "reason": "The excerpt is needed for this private research.",
                        "contains_computer_code": not permitted,
                    }
                ],
            },
        ]
    )
    composition = asyncio.run(
        BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version="brief-rendering-package-v0.4",
            selected_writing_version="v0.2",
        ).compose(
            input,
            operation_ref="quotation-fixture",
            now=lambda: input.outcome.evaluated_at,
            selection=selection,
            quotation_candidates=quotes,
            restricted_source_passages=(exact,),
        )
    )
    assert len(model.requests) == 2
    sent = json.loads(model.requests[0].input_json)
    checked = json.loads(model.requests[1].input_json)
    assert "approved_research" not in sent["rendering_package"]
    assert exact not in model.requests[0].input_json
    assert sent["rendering_package"]["authorized_rendering_context"]["delivery_instructions"] == [
        {"kind": "EXACT_QUOTATION", "finding_refs": [quote.finding_ref]}
    ]
    assert checked["quotations"][0]["text"] == quote.text
    assert composition.attempts[-1].quotations == quotes
    if permitted:
        assert validate_composition(input, composition) == content
    else:
        assert composition.disposition == "WITHHELD"


def test_same_work_cap_combines_quotes_from_mirrored_pages():
    input, selection, _, _, _ = dated_case()
    example = " ".join(f"word{n}" for n in range(23))
    finding_ref = next(iter(selection.selected_refs))
    source = input.observations[0]
    sources = tuple(
        source.model_copy(update={"observation_ref": ref, "excerpt": f"Context. {example}"})
        for ref in ("observation-a", "observation-b")
    )
    quotes = tuple(
        BriefQuotation(
            finding_ref=finding_ref,
            assessment_ref=f"assessment-{index}",
            observation_ref=observation.observation_ref,
            text=example,
            basis="INDIA_DEMO_FAIR_DEALING",
        )
        for index, observation in enumerate(sources)
    )
    judgments = tuple(
        QuotationJudgment(
            assessment_ref=q.assessment_ref,
            verdict="ACCEPT",
            purpose="PRIVATE_RESEARCH",
            work_ref="same-work",
            work_title=source.source_title or str(source.source_url),
            author=None,
            reason="The proposed wording is relevant.",
            contains_computer_code=False,
        )
        for q in quotes
    )
    with pytest.raises(ValueError, match="exceeds the pilot limit"):
        validate_quotation_judgments(quotes, judgments, sources)
    with pytest.raises(ValueError, match="counted more than once"):
        validate_quotation_judgments(
            quotes, (judgments[0], judgments[1].model_copy(update={"work_ref": "other"})), sources
        )
