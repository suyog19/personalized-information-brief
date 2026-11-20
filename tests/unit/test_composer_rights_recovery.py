"""Deterministic correction controls, not live semantic or licensing acceptance."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer, rights_feedback
from pib.core.errors import ErrorCategory
from pib.core.final_brief import validate_composition
from pib.runtime.policy import fail
from tests.unit.test_brief_rendering import ACCEPT, period_case, rendered
from tests.unit.test_final_brief import ScriptedModel, fixture


def paraphrased(content):
    return content.model_copy(
        update={
            "summary": content.summary.model_copy(
                update={"text": "For this sample, researchers reported a value of 42."}
            ),
            "findings": (
                content.findings[0].model_copy(
                    update={"text": "For this sample, researchers reported a value of 42."}
                ),
            ),
        }
    )


def run_case(mode="success", *, admission=None):
    input, original = fixture()
    revised = paraphrased(original)
    review = ACCEPT
    if mode == "repeat":
        revised = original
    elif mode == "altered":
        revised = revised.model_copy(update={"title": "The value is universally 99"})
        review = {
            "verdict": "REJECT",
            "summary": "Unsupported generalization",
            "objections": [
                {
                    "severity": "MATERIAL",
                    "category": "INVENTION",
                    "message": "Changed fact and scope",
                    "context_refs": ["finding:1"],
                }
            ],
        }
    elif mode == "citation":
        revised = revised.model_copy(
            update={
                "findings": (
                    revised.findings[0].model_copy(update={"citation_observation_refs": ()}),
                )
            }
        )
    responses = [original.model_dump(mode="json"), ACCEPT, revised.model_dump(mode="json"), review]
    model = ScriptedModel(responses)
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="rights",
            now=lambda: input.outcome.evaluated_at,
            restricted_source_passages=(input.observations[0].excerpt,),
            admit_rights_revision=admission,
        )
    )
    return input, original, revised, result, model


def test_one_rights_revision_gets_new_independent_fidelity_and_same_citations():
    input, original, revised, result, model = run_case()
    assert result.disposition == "PUBLISHED" and result.application_veto is None
    assert validate_composition(input, result) == revised
    assert [r.operation_ref for r in model.requests] == [
        "rights:compose:0",
        "rights:fidelity:0",
        "rights:compose:1",
        "rights:fidelity:1",
    ]
    assert result.attempts[0].content == original
    assert result.attempts[0].fidelity.verdict == "ACCEPT"
    assert result.attempts[0].withholding_reason.startswith("source-passage-release-v0.1")
    feedback = json.loads(model.requests[2].input_json)["revision_objections"]
    assert "finding:finding:1" in feedback[0]
    assert input.observations[0].excerpt not in feedback[0]
    assert (
        original.findings[0].citation_observation_refs
        == revised.findings[0].citation_observation_refs
    )
    assert (
        result.attempts[0].fidelity.input_fingerprint
        != result.attempts[1].fidelity.input_fingerprint
    )


@pytest.mark.parametrize("mode", ["repeat", "altered", "citation"])
def test_failed_correction_never_publishes_or_gets_a_third_attempt(mode):
    _, _, _, result, model = run_case(mode)
    assert result.disposition == "WITHHELD" and len(result.attempts) == 2
    assert len(model.requests) == (3 if mode == "citation" else 4)
    if mode == "repeat":
        assert result.application_veto == "source-passage-release-v0.1"
    if mode == "altered":
        assert result.attempts[-1].fidelity.verdict == "REJECT"


@pytest.mark.parametrize("cause", ["MODEL_CALL_HEADROOM", "TOKEN_HEADROOM", "PROGRAMME_HEADROOM"])
def test_insufficient_capacity_preserves_actual_rights_cause_without_dispatch(cause):
    async def admission():
        return cause

    _, _, _, result, model = run_case(admission=admission)
    assert len(model.requests) == 2 and len(result.attempts) == 1
    assert result.application_veto == "source-passage-release-v0.1"
    assert cause in result.attempts[-1].withholding_reason


@pytest.mark.parametrize(
    "category,code",
    [
        (ErrorCategory.RESOURCE_LIMIT_REACHED, "COST_LIMIT"),
        (ErrorCategory.RESOURCE_LIMIT_REACHED, "UNKNOWN_RESOURCE_FAILURE"),
        (ErrorCategory.PERSISTENCE_UNAVAILABLE, "SYNTHETIC_REFUSAL"),
    ],
)
def test_exact_request_resource_refusal_preserves_withheld_and_unknown_errors_propagate(
    category, code
):
    input, content = fixture()

    class Refusing(ScriptedModel):
        async def generate(self, request, output_type):
            if request.operation_ref.endswith("compose:1"):
                raise fail(category, code)
            return await super().generate(request, output_type)

    model = Refusing([content.model_dump(mode="json"), ACCEPT])
    call = BriefComposer(model).compose(
        input,
        operation_ref="rights",
        now=lambda: input.outcome.evaluated_at,
        restricted_source_passages=(input.observations[0].excerpt,),
    )
    if code != "COST_LIMIT":
        with pytest.raises(Exception, match=code):
            asyncio.run(call)
    else:
        result = asyncio.run(call)
        assert result.disposition == "WITHHELD"
        assert code in result.attempts[-1].withholding_reason


def test_display_allowed_does_not_impose_new_restrictions():
    input, content = fixture()
    model = ScriptedModel([content.model_dump(mode="json"), ACCEPT])
    result = asyncio.run(
        BriefComposer(model).compose(
            input, operation_ref="allowed", now=lambda: input.outcome.evaluated_at
        )
    )
    assert validate_composition(input, result) == content and len(model.requests) == 2


@pytest.mark.parametrize("writing", [None, "v0.1"])
def test_active_qualified_rendering_revises_rights_without_private_fidelity_backchannel(writing):
    input, selection, _, content = period_case()
    from pib.core.final_brief import rendering_package

    package = rendering_package(input, selection, version="brief-rendering-package-v0.4")
    passage = "Synthetic wording describing a measurement under strictly controlled conditions."
    copied = content.model_copy(update={"title": passage})
    model = ScriptedModel([rendered(package, copied), ACCEPT, rendered(package, content), ACCEPT])
    result = asyncio.run(
        BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version="brief-rendering-package-v0.4",
            selected_writing_version=writing,
        ).compose(
            input,
            selection=selection,
            operation_ref="qualified",
            now=lambda: input.outcome.evaluated_at,
            restricted_source_passages=(passage,),
        )
    )
    assert validate_composition(input, result) == content
    assert (
        result.prompt_version
        == ("brief-composition-v0.16" if writing else "brief-composition-v0.11")
        and len(result.attempts) == 2
    )
    assert len(model.requests) == 4
    assert json.loads(model.requests[2].input_json)["revision_objections"][0].startswith(
        "source-passage-release-v0.1"
    )


def test_required_qualification_cannot_be_silently_deleted_for_rights_pass():
    input, content = fixture()
    phrase = "The researchers recorded only a small sample under restricted conditions."
    input = input.model_copy(update={"review_caveats": (phrase,)})
    original = content.model_copy(update={"limitations": (phrase,)})
    model = ScriptedModel(
        [original.model_dump(mode="json"), ACCEPT, paraphrased(content).model_dump(mode="json")]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="qualifications",
            now=lambda: input.outcome.evaluated_at,
            restricted_source_passages=(phrase,),
        )
    )
    assert result.disposition == "WITHHELD"
    assert result.attempts[0].content.limitations == (phrase,)
    assert result.attempts[-1].fidelity is None
    assert rights_feedback(original, (phrase,)) is not None


@pytest.mark.parametrize("current", [False, True])
@pytest.mark.parametrize("enabled", [False, True])
def test_admitted_rights_behavior_is_pinned_and_requires_composition(current, enabled):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from tests.unit.test_research_product_service import service_fixture

    _, record, *_ = service_fixture()
    key = "brief-source-rights-correction"
    start = record.start.model_copy(
        update={
            "versions": record.start.versions.model_copy(
                update={
                    "capability_versions": {
                        **record.start.versions.capability_versions,
                        key: "v0.1",
                    }
                }
            ),
            "input": {
                "research_capabilities": research_capability_snapshot(
                    source_rights_correction=current, reader_composition_version="v0.1"
                ),
                "admin_capabilities": {"enable_brief_composition": enabled},
            },
        }
    )
    assert (component_versions(start).get(key) == "v0.1") == (current and enabled)
