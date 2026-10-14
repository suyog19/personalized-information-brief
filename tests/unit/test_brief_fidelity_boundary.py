"""Unpaid contract/control regressions; scripted reviews are not semantic evidence."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.final_brief import FIDELITY_VERSION, FinalBriefContent, validate_composition
from pib.core.research import ResearchAssessment
from pib.evaluation.briefing import dispatch
from pib.evaluation.briefing_budget import EvaluationStop
from pib.evaluation.briefing_fixtures import admitted_cases, fixture_input
from tests.unit.test_final_brief import ScriptedModel


@pytest.mark.parametrize(
    "case_id", ["missing-source-requirement", "partial-geography", "unavailable-original"]
)
def test_qualified_incomplete_research_can_be_faithfully_composed(case_id):
    case = next(c for c in admitted_cases() if c["id"] == case_id)
    input, seed = fixture_input(case)
    assert input.eligibility == "QUALIFIED"
    content = seed.model_copy(
        update={
            "summary": seed.summary.model_copy(
                update={
                    "text": " ".join(f.claim for f in input.outcome.findings)
                    or "No supported conclusion is available."
                }
            )
        }
    )
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Faithful qualified fixture", "objections": []},
        ]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            input, operation_ref="boundary:qualified", now=lambda: input.outcome.evaluated_at
        )
    )
    assert validate_composition(input, result) == content
    request = model.requests[1]
    assert request.prompt_version == request.output_schema_version == FIDELITY_VERSION
    approved = json.loads(request.input_json)["approved_research"]
    assert approved["outcome"]["unmet_requirements"] == list(input.outcome.unmet_requirements)
    assert approved["eligibility"] == "QUALIFIED"
    # Regression of the actual reviewer boundary, not a fixture-specific exception.
    assert "Judge composition fidelity" in request.instructions
    assert "Do not reject solely because corroboration" in request.instructions
    assert "does not override a research-review veto" in request.instructions


@pytest.mark.parametrize(
    "case_id,category",
    [
        ("missing-source-requirement", "CERTAINTY"),
        ("strengthened-conclusion", "CERTAINTY"),
        ("misleading-summary", "PRESENTATION"),
        ("incorrect-citation", "CITATION"),
    ],
)
def test_material_fidelity_veto_still_withholds_adversarial_narrative(case_id, category):
    input, seed = fixture_input(next(c for c in admitted_cases() if c["id"] == case_id))
    rejection = {
        "verdict": "REJECT",
        "summary": "Scripted material fidelity defect",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": category,
                "message": "The narrative does not faithfully represent approved evidence.",
                "context_refs": [input.outcome.outcome_ref],
            }
        ],
    }
    model = ScriptedModel([seed.model_dump(mode="json"), rejection] * 2)
    result = asyncio.run(
        BriefComposer(model).compose(
            input, operation_ref="boundary:adverse", now=lambda: input.outcome.evaluated_at
        )
    )
    assert result.disposition == "WITHHELD"
    assert len(result.attempts) == 2
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(input, result)


@pytest.mark.parametrize("field", ["uncertainties", "limitations", "unresolved_requirements"])
def test_qualification_loss_is_rejected_before_fidelity_call(field):
    input, content = fixture_input(admitted_cases()[0])
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={
                    "assessment": ResearchAssessment.PARTIAL,
                    "unmet_requirements": ("Unresolved",),
                }
            ),
            "eligibility": "QUALIFIED",
            "review_caveats": ("Limited scope",),
        }
    )
    # Existing outcome uncertainty is preserved, plus explicit caveat/unmet requirement.
    content = content.model_copy(
        update={"limitations": ("Limited scope",), "unresolved_requirements": ("Unresolved",)}
    )
    assert getattr(content, field)
    broken = FinalBriefContent.model_validate({**content.model_dump(), field: []})
    model = ScriptedModel([broken.model_dump(mode="json")] * 2)
    result = asyncio.run(
        BriefComposer(model).compose(
            input, operation_ref="boundary:omitted", now=lambda: input.outcome.evaluated_at
        )
    )
    assert result.disposition == "WITHHELD"
    assert len(model.requests) == 2
    assert all(r.operation_ref.split(":")[-2] == "compose" for r in model.requests)


def test_historical_evaluation_plan_cannot_dispatch_new_fidelity_version(monkeypatch, tmp_path):
    monkeypatch.setenv("AWS_PROFILE", "pii-dev-workload")
    with pytest.raises(EvaluationStop, match="Approved Development plan differs"):
        asyncio.run(dispatch("synthetic-unused", tmp_path, "not-a-new-approval"))
