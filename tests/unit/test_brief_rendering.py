"""Rendering ownership and veto controls; fixture success is not semantic acceptance."""

import asyncio
import json
from pathlib import Path

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.brief_selection import BriefSelection
from pib.core.final_brief import (
    BriefInput,
    FinalBriefContent,
    rendering_package,
    validate_composition,
)
from tests.unit.test_final_brief import ScriptedModel


def period_case():
    data = json.loads(
        Path("tests/fixtures/attention/period-calibration-rendering-v0.1.json").read_text(
            encoding="utf-8"
        )
    )
    input = BriefInput.model_validate(data["input"])
    selection = BriefSelection.model_validate(data["selection"])
    package = rendering_package(input, selection)
    selected = [f for f in input.outcome.findings if f.finding_ref in selection.selected_refs]
    assessments = {a.assessment_ref: a for a in input.assessments}
    content = FinalBriefContent(
        title="C1 controlled simulation",
        summary={"text": selected[0].claim, "finding_refs": [f.finding_ref for f in selected]},
        findings=tuple(
            {
                "finding_ref": f.finding_ref,
                "text": f.claim,
                "citation_observation_refs": tuple(
                    assessments[a].observation_ref for a in f.assessment_refs
                ),
            }
            for f in selected
        ),
        uncertainties=package["required_uncertainties"],
        limitations=package["required_limitations"],
        unresolved_requirements=package["unresolved_requirements"],
    )
    return input, selection, package, content


def rendered(package, content):
    return {
        "result": {
            "outcome": "RENDERED",
            "package_fingerprint": package["package_fingerprint"],
            "content": content.model_dump(mode="json"),
        }
    }


def compose(
    input, selection, responses, attempts=1, version="brief-rendering-package-v0.1", writing=None
):
    model = ScriptedModel(responses)
    result = asyncio.run(
        BriefComposer(
            model,
            rendering_contract_enabled=True,
            max_attempts=attempts,
            rendering_package_version=version,
            selected_writing_version=writing,
        ).compose(
            input,
            selection=selection,
            operation_ref="render:fixture",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    return result, model


ACCEPT = {"verdict": "ACCEPT", "summary": "Fixture independent fidelity only", "objections": []}


def test_failed_period_calibration_scenario_has_valid_faithful_rendering():
    input, selection, package, content = period_case()
    result, model = compose(input, selection, [rendered(package, content), ACCEPT])
    assert validate_composition(input, result) == content
    assert result.selection == selection
    assert "42 days" in content.findings[0].text and "2 days" in content.findings[0].text
    assert "0.3" not in content.model_dump_json() and "preliminary" not in content.model_dump_json()
    assert "Its uncertainty method and confidence level are unspecified," in content.limitations
    assert any("not evidence of actual astronomy" in text for text in content.limitations)
    assert json.loads(model.requests[0].input_json)["rendering_package"] == package
    assert json.loads(model.requests[1].input_json)["rendering_package"] == package
    assert "Reject unsafe scope even if Attention accepted it" not in model.requests[0].instructions
    assert "Reject unsafe scope even if Attention accepted it" in model.requests[1].instructions
    assert model.requests[0].output_schema_version == "brief-rendering-response-v0.1"
    assert result.fidelity_version == "brief-fidelity-v0.10"
    from pib.core.final_brief import BriefComposition

    assert (
        validate_composition(input, BriefComposition.model_validate_json(result.model_dump_json()))
        == content
    )
    stale = result.model_copy(update={"schema_version": "selected-brief-content-v0.3"})
    with pytest.raises(ValueError, match="schema version"):
        validate_composition(input, stale)


@pytest.mark.parametrize(
    "defect", ["empty", "missing_negation", "deferred_qualification", "stale_package", "malformed"]
)
def test_malformed_or_changed_rendering_is_not_a_legitimate_refusal(defect):
    input, selection, package, content = period_case()
    if defect == "empty":
        content = content.model_copy(update={"findings": ()})
    elif defect == "missing_negation":
        content = content.model_copy(
            update={
                "limitations": tuple(
                    text.replace("not evidence", "evidence") for text in content.limitations
                )
            }
        )
    elif defect == "deferred_qualification":
        part = "and the calibration offset remains preliminary."
        content = content.model_copy(update={"limitations": (*content.limitations, part)})
    output = rendered(package, content)
    if defect == "stale_package":
        output["result"]["package_fingerprint"] = "0" * 64
    elif defect == "malformed":
        output = {"result": {"outcome": "UNRENDERABLE", "content": content.model_dump(mode="json")}}
    result, model = compose(input, selection, [output])
    assert result.disposition == "WITHHELD" and result.selection == selection
    assert result.attempts[0].rendering_conflict is None
    assert result.attempts[0].fidelity is None and len(model.requests) == 1


@pytest.mark.parametrize(
    "version",
    [
        "brief-rendering-package-v0.1",
        "brief-rendering-package-v0.2",
        "brief-rendering-package-v0.4",
    ],
)
@pytest.mark.parametrize("writing", [None, "v0.1"])
def test_inseparable_shared_condition_has_cited_unrenderable_outcome_without_retry(
    version, writing
):
    import hashlib

    from pib.core.brief_qualifications import QualificationCoverage, catalog, catalog_fingerprint

    input, selection, _, _ = period_case()
    condition = "The period uncertainty depends on a preliminary calibration offset of 0.3 units."
    source = input.observations[0]
    excerpt = source.excerpt + " " + condition
    source = source.model_copy(
        update={"excerpt": excerpt, "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest()}
    )
    input = input.model_copy(
        update={
            "review_caveats": (*input.review_caveats, condition),
            "observations": (source, *input.observations[1:]),
        }
    )
    q = next(q for q in catalog(input, version="qualification-catalog-v0.3") if q.text == condition)
    selection = selection.model_copy(
        update={
            "qualification_fingerprint": catalog_fingerprint(
                input, version="qualification-catalog-v0.3"
            ),
            "qualification_coverage": (
                *selection.qualification_coverage,
                QualificationCoverage(
                    qualification_ref=q.qualification_ref, scope="GLOBAL", finding_refs=()
                ),
            ),
        }
    )
    package = rendering_package(input, selection, version=version)
    output = {
        "result": {
            "outcome": "UNRENDERABLE",
            "package_fingerprint": package["package_fingerprint"],
            "affected_refs": [q.qualification_ref, input.intent.canonical_ref],
            "conflict": (
                "Required uncertainty depends on the deferred calibration value. "
                "Copying it discloses that value before a material period revision; "
                "dropping it hides a material condition."
            ),
        }
    }
    result, model = compose(
        input, selection, [output], attempts=2, version=version, writing=writing
    )
    assert len(model.requests) == 1 and len(result.attempts) == 1
    assert result.selection == selection and result.disposition == "WITHHELD"
    assert result.attempts[0].rendering_conflict.affected_refs == tuple(
        output["result"]["affected_refs"]
    )
    assert result.attempts[0].content is None and result.attempts[0].fidelity is None
    with pytest.raises(ValueError, match="cannot authorize"):
        validate_composition(input, result)
    assert (
        json.loads(result.model_dump_json())["attempts"][0]["rendering_conflict"]
        == output["result"]
    )


@pytest.mark.parametrize("defect", ["foreign", "duplicate", "stale", "blank", "secret"])
def test_unrenderable_requires_current_package_and_authorized_substantiation(defect):
    input, selection, package, _ = period_case()
    failure = {
        "outcome": "UNRENDERABLE",
        "package_fingerprint": package["package_fingerprint"],
        "affected_refs": [input.intent.canonical_ref],
        "conflict": "An asserted conflict requiring independent reassessment.",
    }
    if defect == "foreign":
        failure["affected_refs"] = ["private:unavailable"]
    elif defect == "duplicate":
        failure["affected_refs"] *= 2
    elif defect == "stale":
        failure["package_fingerprint"] = "0" * 64
    elif defect == "blank":
        failure["conflict"] = " "
    else:
        failure["conflict"] = "api_key=sk-abcdefghijklmnopqrstuvwxyz"
    result, _ = compose(input, selection, [{"result": failure}])
    assert result.disposition == "WITHHELD" and result.attempts[0].rendering_conflict is None


def test_independent_fidelity_still_vetoes_attention_accepted_rendering():
    input, selection, package, content = period_case()
    rejection = {
        "verdict": "REJECT",
        "summary": "Unsafe emphasis despite accepted selection",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "PRESENTATION",
                "message": "The narrative misleadingly implies a real astronomical observation.",
                "context_refs": ["finding:current-period"],
            }
        ],
    }
    result, model = compose(input, selection, [rendered(package, content), rejection])
    assert result.disposition == "WITHHELD" and result.selection == selection
    assert len(model.requests) == 2 and result.attempts[0].fidelity.verdict == "REJECT"
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(input, result)


def test_new_rendering_opt_in_does_not_change_legacy_all_findings_path():
    from tests.unit.test_final_brief import fixture

    input, content = fixture()
    model = ScriptedModel([content.model_dump(mode="json"), ACCEPT])
    result = asyncio.run(
        BriefComposer(model, rendering_contract_enabled=True).compose(
            input, operation_ref="legacy:fixture", now=lambda: input.outcome.evaluated_at
        )
    )
    assert validate_composition(input, result) == content
    assert result.prompt_version == "brief-composition-v0.1"
    assert "rendering_conflict" not in result.model_dump_json()
    assert "rendering_package" not in model.requests[0].input_json


def test_rendering_wire_schema_supports_both_explicit_outcomes_without_mixed_payloads():
    import jsonschema

    from pib.core.final_brief import RenderingResponse
    from pib.model.schema import structured_schema

    input, _, package, content = period_case()
    schema = structured_schema(RenderingResponse)
    assert "oneOf" not in json.dumps(schema) and "anyOf" in json.dumps(schema)
    validator = jsonschema.Draft202012Validator(schema)
    validator.validate(rendered(package, content))
    conflict = {
        "result": {
            "outcome": "UNRENDERABLE",
            "package_fingerprint": package["package_fingerprint"],
            "affected_refs": [input.intent.canonical_ref],
            "conflict": "Cited conflict for reassessment.",
        }
    }
    validator.validate(conflict)
    conflict["result"]["content"] = content.model_dump(mode="json")
    assert list(validator.iter_errors(conflict))


@pytest.mark.parametrize("writing", [None, "v0.1"])
def test_required_inconclusive_update_can_render_without_invented_findings(writing):
    from pib.core.brief_qualifications import QualificationCoverage, catalog, catalog_fingerprint
    from pib.core.final_brief import fingerprint
    from pib.core.research import ResearchAssessment, StopReason
    from tests.unit.test_final_brief import fixture

    input, _ = fixture()
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={
                    "findings": (),
                    "assessment": ResearchAssessment.INCONCLUSIVE,
                    "stop_reason": StopReason.EVIDENCE_INSUFFICIENT,
                    "limitations": ("No eligible source was available.",),
                    "unmet_requirements": ("Measurement remains unavailable.",),
                }
            ),
            "assessments": (),
            "observations": (),
            "review_caveats": (),
        }
    )
    selection = BriefSelection(
        version="brief-selection-v0.2",
        decision_ref="fixture:required",
        context_fingerprint="a" * 64,
        outcome_fingerprint=fingerprint(input.outcome.model_dump(mode="json")),
        communicate=True,
        coverage=(),
        protected_finding_refs=(),
        qualification_fingerprint=catalog_fingerprint(input),
        qualification_coverage=tuple(
            QualificationCoverage(
                qualification_ref=q.qualification_ref, scope="GLOBAL", finding_refs=()
            )
            for q in catalog(input)
        ),
    )
    version = "brief-rendering-package-v0.4" if writing else "brief-rendering-package-v0.1"
    package = rendering_package(input, selection, version=version)
    content = FinalBriefContent(
        title="Required research update",
        summary={
            "text": "No eligible source was available; the measurement remains unavailable.",
            "finding_refs": (),
        },
        findings=(),
        limitations=package["required_limitations"],
        unresolved_requirements=package["unresolved_requirements"],
    )
    result, model = compose(
        input, selection, [rendered(package, content), ACCEPT], version=version, writing=writing
    )
    assert validate_composition(input, result) == content and len(model.requests) == 2
    assert result.prompt_version == (
        "brief-composition-v0.16" if writing else "brief-composition-v0.8"
    )
