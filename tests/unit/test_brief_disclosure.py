"""Selection-wide disclosure control; scripted reviews are control-path evidence only."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.final_brief import (
    BriefBlock,
    composer_rendering_context,
    fingerprint,
    rendering_package,
    validate_composition,
)
from tests.unit.test_brief_rendering import ACCEPT, period_case, rendered
from tests.unit.test_final_brief import ScriptedModel

VERSION = "brief-rendering-package-v0.2"


def run(input, selection, responses, attempts=2, version=VERSION):
    model = ScriptedModel(responses)
    composition = asyncio.run(
        BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version=version,
            max_attempts=attempts,
        ).compose(
            input,
            selection=selection,
            operation_ref="disclosure:fixture",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    return composition, model


def test_selected_context_excludes_deferred_evidence_but_fidelity_retains_it():
    input, selection, legacy, content = period_case()
    package = rendering_package(input, selection, version=VERSION)
    projected = composer_rendering_context(package)
    assert package["package_fingerprint"] != legacy["package_fingerprint"]
    assert "0.3" not in json.dumps(projected)
    assert "preliminary" not in json.dumps(projected)
    assert "observations" not in projected and "approved_research" not in projected
    assert "0.3" in json.dumps(package["approved_research"])
    result, model = run(input, selection, [rendered(package, content), ACCEPT])
    assert validate_composition(input, result) == content
    assert json.loads(model.requests[0].input_json)["rendering_package"] == projected
    assert json.loads(model.requests[1].input_json)["rendering_package"] == package
    assert result.prompt_version == "brief-composition-v0.9"
    assert result.fidelity_version == "brief-fidelity-v0.11"
    # Legacy package remains byte-for-byte the established logical contract.
    assert composer_rendering_context(legacy) == legacy


@pytest.mark.parametrize("support", ["DISPUTED", "INSUFFICIENT"])
def test_projection_only_offers_supported_citations(support):
    from pib.core.research import SupportStatus

    input, selection, _, _ = period_case()
    original = input.outcome.findings[0]
    assessment = input.assessments[0].model_copy(
        update={
            "assessment_ref": "assessment:counter",
            "observation_ref": "observation:counter",
            "support": SupportStatus(support),
            "limitations": (),
        }
    )
    observation = input.observations[0].model_copy(
        update={"observation_ref": "observation:counter"}
    )
    finding = original.model_copy(
        update={
            "assessment_refs": (*original.assessment_refs, assessment.assessment_ref),
        }
    )
    outcome = input.outcome.model_copy(update={"findings": (finding, *input.outcome.findings[1:])})
    input = input.model_copy(
        update={
            "outcome": outcome,
            "assessments": (*input.assessments, assessment),
            "observations": (*input.observations, observation),
        }
    )
    selection = selection.model_copy(
        update={"outcome_fingerprint": fingerprint(outcome.model_dump(mode="json"))}
    )
    package = rendering_package(input, selection, version=VERSION)
    refs = package["authorized_rendering_context"]["selected_findings"][0][
        "citation_observation_refs"
    ]
    assert refs and "observation:counter" not in refs
    assert "observation:counter" in json.dumps(package["approved_research"])


@pytest.mark.parametrize("version", [VERSION, "brief-rendering-package-v0.4"])
@pytest.mark.parametrize(
    "field",
    [
        "title",
        "summary",
        "findings",
        "explanation",
        "uncertainties",
        "limitations",
        "unresolved_requirements",
    ],
)
@pytest.mark.parametrize(
    "leak",
    [
        "The calibration offset is preliminary at 0.3 units.",
        "The instrument adjustment remains provisional at three tenths of a unit.",
    ],
)
def test_independent_permission_veto_covers_every_field_and_paraphrases(field, leak, version):
    input, selection, _, content = period_case()
    package = rendering_package(input, selection, version=version)
    refs = tuple(selection.selected_refs)
    if field == "title":
        value = content.title + " " + leak
    elif field == "summary":
        value = BriefBlock(text=content.summary.text + " " + leak, finding_refs=refs)
    elif field == "findings":
        value = (
            content.findings[0].model_copy(update={"text": content.findings[0].text + " " + leak}),
        )
    elif field == "explanation":
        value = (BriefBlock(text=leak, finding_refs=refs),)
    else:
        value = (*getattr(content, field), leak)
    content = content.model_copy(update={field: value})
    reject = {
        "verdict": "REJECT",
        "summary": "Unauthorized deferred information.",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "PRESENTATION",
                "message": f"{field} discloses deferred information, including paraphrases.",
                "context_refs": [input.outcome.outcome_ref],
            }
        ],
    }
    result, model = run(
        input, selection, [rendered(package, content), reject], attempts=1, version=version
    )
    assert result.disposition == "WITHHELD" and result.selection == selection
    assert len(result.attempts) == 1  # No private-evidence objection feedback to Composer.
    if field == "unresolved_requirements":
        assert len(model.requests) == 1 and result.attempts[0].fidelity is None
        with pytest.raises(ValueError):
            validate_composition(input, result)
        return
    assert len(model.requests) == 2
    assert result.attempts[0].fidelity.verdict == "REJECT"
    assert "DEFER" in model.requests[1].instructions
    assert "EVERY field" in model.requests[1].instructions
    with pytest.raises(ValueError):
        validate_composition(input, result)


def test_inseparable_condition_can_withhold_without_communication_or_review_retry():
    input, selection, _, _ = period_case()
    package = rendering_package(input, selection, version=VERSION)
    response = {
        "result": {
            "outcome": "UNRENDERABLE",
            "package_fingerprint": package["package_fingerprint"],
            "affected_refs": list(selection.selected_refs),
            "conflict": (
                "A necessary condition would disclose an unselected measurement; "
                "reassess permission."
            ),
        }
    }
    result, model = run(input, selection, [response])
    assert result.disposition == "WITHHELD" and result.selection == selection
    assert result.attempts[0].content is None and result.attempts[0].fidelity is None
    assert len(model.requests) == 1
