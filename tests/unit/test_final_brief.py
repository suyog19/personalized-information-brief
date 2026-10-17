"""Unpaid composition gates; fixtures are not semantic quality evidence."""

import asyncio

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.final_brief import (
    BriefComposition,
    BriefFidelityReview,
    CompositionAttempt,
    FinalBriefContent,
    composition_input,
    fidelity_fingerprint,
    validate_composition,
    validate_content,
)
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.research_execution import ResearchCompletion
from pib.runtime.policy import fingerprint
from tests.unit.test_research_review import proposal_fixture, review_fixture


def fixture():
    intent, proposal, sources = proposal_fixture()
    review = review_fixture(intent, proposal, sources)
    input = composition_input(
        intent,
        ResearchCompletion(proposal=proposal, review=review, disposition="SUPPORTED"),
        sources,
    )
    content = FinalBriefContent(
        title="What the study found",
        summary={"text": proposal.briefing.summary, "finding_refs": ["finding:1"]},
        findings=proposal.briefing.findings,
    )
    return input, content


def accepted(input, content):
    return BriefComposition(
        input_fingerprint=fingerprint(input.model_dump(mode="json")),
        attempts=(
            CompositionAttempt(
                attempt=0,
                operation_ref="compose:0",
                provider="fixture",
                model="fixture",
                content=content,
                fidelity=BriefFidelityReview(
                    verdict="ACCEPT",
                    summary="Fixture fidelity",
                    review_ref="fidelity:0",
                    input_fingerprint=fidelity_fingerprint(input, content),
                    reviewed_at=input.outcome.evaluated_at,
                    provider="fixture",
                    model="fixture",
                ),
            ),
        ),
        disposition="PUBLISHED",
    )


def test_eligible_input_and_fidelity_binding():
    input, content = fixture()
    result = accepted(input, content)
    assert validate_composition(input, result) == content
    changed = content.model_copy(update={"title": "Changed"})
    stale = result.model_copy(
        update={"attempts": (result.attempts[0].model_copy(update={"content": changed}),)}
    )
    with pytest.raises(ValueError, match="fidelity"):
        validate_composition(input, stale)


def test_material_objection_vetoes_accept_label():
    input, content = fixture()
    result = accepted(input, content)
    review = result.attempts[0].fidelity.model_copy(
        update={
            "objections": [
                {
                    "severity": "MATERIAL",
                    "category": "CERTAINTY",
                    "message": "Strengthened conclusion",
                    "context_refs": ["finding:1"],
                }
            ]
        }
    )
    result = result.model_copy(
        update={"attempts": (result.attempts[0].model_copy(update={"fidelity": review}),)}
    )
    with pytest.raises(ValueError, match="fidelity"):
        validate_composition(input, result)


@pytest.mark.parametrize(
    "change",
    [
        {"findings": []},
        {"summary": {"text": "Invented", "finding_refs": ["foreign"]}},
        {
            "findings": [
                {
                    "finding_ref": "finding:1",
                    "text": "Claim",
                    "citation_observation_refs": ["foreign"],
                }
            ]
        },
    ],
)
def test_missing_findings_or_foreign_citations_fail(change):
    input, content = fixture()
    with pytest.raises(ValueError):
        validate_content(
            input, FinalBriefContent.model_validate({**content.model_dump(), **change})
        )


def test_omitted_material_qualifications_fail():
    input, content = fixture()
    outcome = input.outcome.model_copy(
        update={
            "assessment": "PARTIAL",
            "unmet_requirements": ("Required geography unavailable",),
            "limitations": ("Small sample",),
            "findings": (
                input.outcome.findings[0].model_copy(update={"uncertainty": "Uncertain"}),
            ),
        }
    )
    input = input.model_copy(update={"outcome": outcome, "eligibility": "QUALIFIED"})
    with pytest.raises(ValueError, match="uncertainty"):
        validate_content(input, content)
    content = content.model_copy(update={"uncertainties": ("Uncertain",)})
    with pytest.raises(ValueError, match="limitations"):
        validate_content(input, content)
    content = content.model_copy(update={"limitations": ("Small sample",)})
    with pytest.raises(ValueError, match="requirements"):
        validate_content(input, content)


def test_rejected_research_cannot_be_composed():
    intent, proposal, sources = proposal_fixture()
    review = review_fixture(intent, proposal, sources).model_copy(
        update={
            "verdict": "REJECT",
            "publication_disposition": "WITHHELD",
        }
    )
    with pytest.raises(ValueError, match="eligible"):
        composition_input(
            intent,
            ResearchCompletion(
                proposal=proposal,
                review=review,
                disposition="WITHHELD",
            ),
            sources,
        )


class ScriptedModel:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.requests = []

    async def generate(self, request, output_type):
        self.requests.append(request)
        return ModelResponse(
            output=next(self.outputs),
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0),
        )


def test_one_revision_and_separate_fidelity_operation():
    input, content = fixture()
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {
                "verdict": "REJECT",
                "summary": "Misleading emphasis",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "PRESENTATION",
                        "message": "Misleading emphasis",
                        "context_refs": ["finding:1"],
                    }
                ],
            },
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Faithful fixture", "objections": []},
        ]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="final:run",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert len(model.requests) == 4
    assert len({request.operation_ref for request in model.requests}) == 4
    assert validate_composition(input, result) == content


def test_invalid_composition_exhaustion_never_publishes():
    input, _ = fixture()
    model = ScriptedModel([{}, {}])
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="final:run",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert len(model.requests) == 2
    assert result.disposition == "WITHHELD"
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(input, result)


def test_technical_secret_in_composition_context_never_calls_model():
    input, _ = fixture()
    source = input.observations[0].model_copy(update={"excerpt": "api_key=private-secret-value"})
    input = input.model_copy(update={"observations": (source,)})
    model = ScriptedModel([])
    with pytest.raises(ValueError, match="privacy"):
        asyncio.run(
            BriefComposer(model).compose(
                input,
                operation_ref="final:private",
                now=lambda: input.outcome.evaluated_at,
            )
        )
    assert model.requests == []


@pytest.mark.parametrize("refs", [[], ["foreign-source"]])
def test_uncited_or_foreign_fidelity_objections_cannot_publish(refs):
    input, content = fixture()
    rejected = {
        "verdict": "ACCEPT",
        "summary": "Unattributable judgment",
        "objections": [
            {
                "severity": "MINOR",
                "category": "PRESENTATION",
                "message": "Caveat",
                "context_refs": refs,
            }
        ],
    }
    model = ScriptedModel([content.model_dump(mode="json"), rejected] * 2)
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="final:bad-review",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert result.disposition == "WITHHELD"


@pytest.mark.parametrize("version", ["brief-fidelity-v0.1", "brief-fidelity-v0.2"])
def test_legacy_fidelity_snapshot_is_readable_but_not_new_publication_authority(version):
    input, content = fixture()
    record = accepted(input, content).model_dump(mode="json")
    record["fidelity_version"] = version
    record["attempts"][0]["fidelity"]["version"] = version
    legacy = BriefComposition.model_validate(record)
    with pytest.raises(ValueError, match="not active"):
        validate_composition(input, legacy)


def test_selected_v01_forces_a_deferred_findings_qualification_into_communication():
    """Reproduce the semantic-study contract gap; passing does NOT accept the behavior.

    Removing a deferred finding's own qualification is forbidden by v0.1, even when
    selection explicitly defers that finding. The legacy invariant stays unchanged
    until a reviewed qualification-coverage contract can represent this valid outcome.
    """
    from pib.core.brief_selection import BriefSelection
    from pib.core.final_brief import validate_selected_content

    input, content = fixture()
    secondary = input.outcome.findings[0].model_copy(
        update={
            "finding_ref": "finding:ancillary",
            "uncertainty": "The ancillary estimate is preliminary.",
        }
    )
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={"findings": (*input.outcome.findings, secondary)}
            )
        }
    )
    selection = BriefSelection(
        decision_ref="reviewed-selection",
        context_fingerprint="a" * 64,
        outcome_fingerprint=fingerprint(input.outcome.model_dump(mode="json")),
        communicate=True,
        protected_finding_refs=("finding:1",),
        coverage=(
            {"finding_ref": "finding:1", "action": "SEND"},
            {"finding_ref": "finding:ancillary", "action": "DEFER"},
        ),
    )
    with pytest.raises(ValueError, match="complete-input qualifications"):
        validate_selected_content(input, content, selection)
    # The control requires disclosing the deferred fact's qualification. A semantic
    # restriction on communicating this ancillary detail cannot be satisfied here.
    forced = content.model_copy(update={"uncertainties": (secondary.uncertainty,)})
    validate_selected_content(input, forced, selection)
