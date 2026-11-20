"""Unpaid contract/control regressions; scripted prose is not reader-quality evidence."""

import asyncio
import hashlib
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.agents.brief_qualification_rendering import QUALIFIED_RENDERING_INSTRUCTIONS
from pib.agents.brief_selected_writing import SELECTED_WRITING_INSTRUCTIONS_V01
from pib.core.final_brief import (
    BriefComposition,
    QualifiedBriefContent,
    composer_rendering_context,
    rendering_package,
    selected_writing_profile,
    validate_composition,
)
from tests.unit.test_brief_approved_qualifications import dated_case
from tests.unit.test_brief_rendering import ACCEPT, period_case, rendered
from tests.unit.test_final_brief import ScriptedModel, fixture


def test_selected_instruction_versions_have_stable_bytes():
    assert hashlib.sha256(QUALIFIED_RENDERING_INSTRUCTIONS.encode()).hexdigest() == (
        "f714c71155bc31107f075732de30a6cb67d202d2861ff8824902e726c60cb2d3"
    )
    assert hashlib.sha256(SELECTED_WRITING_INSTRUCTIONS_V01.encode()).hexdigest() == (
        "fadb0093894c4304c5b9e78ec391fd36d9f378fa0082190d18e78c87da172b9d"
    )


def compose(input, selection, responses, *, pin="v0.1", version="brief-rendering-package-v0.4"):
    model = ScriptedModel(responses)
    result = asyncio.run(
        BriefComposer(
            model,
            reader_composition=True,
            reader_composition_version="v0.3",
            qualification_rendering=True,
            rendering_contract_enabled=True,
            rendering_package_version=version,
            selected_writing_version=pin,
        ).compose(
            input,
            selection=selection,
            operation_ref="selected-writing",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    return result, model


def test_selected_profile_changes_only_composer_instructions_and_pin():
    input, selection, package, content, qualification = dated_case()
    old, old_model = compose(input, selection, [rendered(package, content), ACCEPT], pin=None)
    new, new_model = compose(input, selection, [rendered(package, content), ACCEPT])
    assert old.prompt_version == "brief-composition-v0.11"
    assert new.prompt_version == "brief-composition-v0.16"
    assert old.fidelity_version == new.fidelity_version == "brief-fidelity-v0.13"
    assert old.schema_version == new.schema_version == "brief-rendering-response-v0.1"
    assert validate_composition(input, new) == validate_composition(input, old) == content
    assert new.selection == old.selection == selection
    assert qualification in content.limitations
    assert len(new_model.requests) == len(old_model.requests) == 2
    assert new_model.requests[0].instructions == SELECTED_WRITING_INSTRUCTIONS_V01
    assert new_model.requests[0].input_json == old_model.requests[0].input_json
    assert new_model.requests[0].max_output_tokens == old_model.requests[0].max_output_tokens
    assert new_model.requests[1] == old_model.requests[1]  # Full independent review unchanged.
    context = json.loads(new_model.requests[0].input_json)
    assert context == {
        "rendering_package": composer_rendering_context(package),
        "revision_objections": [],
    }
    assert "0.3" not in json.dumps(context)  # Deferred calibration fact stays private.
    assert "0.3" in new_model.requests[1].input_json
    for finding in input.outcome.findings:
        if finding.finding_ref not in selection.selected_refs:
            assert finding.claim not in json.dumps(context)
            assert finding.claim in new_model.requests[1].input_json
    assert (
        validate_composition(input, BriefComposition.model_validate_json(new.model_dump_json()))
        == content
    )


def test_attention_off_keeps_reader_v03_request_and_output_unchanged():
    input, content = fixture()
    response = QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
        mode="json"
    )
    old, old_model = compose(input, None, [response, ACCEPT], pin=None)
    new, new_model = compose(input, None, [response, ACCEPT])
    assert old == new
    assert old_model.requests == new_model.requests
    assert new.prompt_version == "brief-composition-v0.15"
    assert new.fidelity_version == "brief-fidelity-v0.16"


@pytest.mark.parametrize("defect", ["qualification", "certainty", "unmet", "send", "citation"])
def test_exact_send_qualifications_and_supported_citations_remain_mechanical_vetoes(defect):
    input, selection, package, content, qualification = dated_case()
    if defect in {"qualification", "certainty"}:
        content = content.model_copy(
            update={
                "limitations": tuple(
                    t.replace("not a new October event", "a new October event")
                    if defect == "certainty"
                    else t
                    for t in content.limitations
                    if defect != "qualification" or t != qualification
                )
            }
        )
    elif defect == "unmet":
        content = content.model_copy(
            update={"unresolved_requirements": ("An invented requirement",)}
        )
    elif defect == "send":
        content = content.model_copy(update={"findings": ()})
    else:
        content = content.model_copy(
            update={
                "findings": (
                    content.findings[0].model_copy(
                        update={"citation_observation_refs": ("foreign:source",)}
                    ),
                )
            }
        )
    # Deterministic malformed-output recovery may try once; neither attempt reaches Fidelity.
    result, model = compose(input, selection, [rendered(package, content)] * 2)
    assert result.disposition == "WITHHELD"
    assert all(a.fidelity is None for a in result.attempts)
    assert len(model.requests) == 2


@pytest.mark.parametrize("defect", ["disclosure", "invention", "scope"])
def test_independent_fidelity_veto_is_not_backchanneled_or_retried(defect):
    input, selection, package, content, _ = dated_case()
    text = {
        "disclosure": "The deferred calibration offset is 0.3 units.",
        "invention": "This result guarantees your project will succeed.",
        "scope": "This is a fully verified universal result.",
    }[defect]
    content = content.model_copy(update={"title": text})
    rejection = {
        "verdict": "REJECT",
        "summary": "Synthetic independent veto, not model evaluation.",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "INVENTION",
                "message": text,
                "context_refs": [input.outcome.outcome_ref],
            }
        ],
    }
    result, model = compose(input, selection, [rendered(package, content), rejection])
    assert result.disposition == "WITHHELD"
    assert len(result.attempts) == 1 and len(model.requests) == 2
    assert result.attempts[0].fidelity.verdict == "REJECT"
    with pytest.raises(ValueError):
        validate_composition(input, result)


@pytest.mark.parametrize(
    "version,prompt",
    [
        ("brief-rendering-package-v0.1", "brief-composition-v0.8"),
        ("brief-rendering-package-v0.2", "brief-composition-v0.9"),
    ],
)
def test_historical_rendering_contracts_do_not_inherit_selected_writing(version, prompt):
    input, selection, _, content = period_case()
    package = rendering_package(input, selection, version=version)
    old, old_model = compose(
        input, selection, [rendered(package, content), ACCEPT], pin=None, version=version
    )
    new, new_model = compose(
        input, selection, [rendered(package, content), ACCEPT], version=version
    )
    assert old == new and old_model.requests == new_model.requests
    assert new.prompt_version == prompt


@pytest.mark.parametrize(
    "selection_version",
    [
        "brief-selection-v0.1",
        "brief-selection-v0.2",
        "brief-selection-v0.3",
        "brief-selection-v0.4",
    ],
)
def test_profile_scope_excludes_legacy_and_separate_semantic_contract(selection_version):
    _, selection, _, _ = period_case()
    selection = selection.model_copy(update={"version": selection_version})
    profile = selected_writing_profile(selection, qualified_rendering=True, admitted="v0.1")
    assert (profile == "brief-selected-writing:v0.1") is (
        selection_version in {"brief-selection-v0.2", "brief-selection-v0.3"}
    )
    assert selected_writing_profile(selection, qualified_rendering=True, admitted=None) is None
    assert selected_writing_profile(selection, qualified_rendering=False, admitted="v0.1") is None


def test_unknown_profile_is_rejected_without_dispatch():
    model = ScriptedModel([])
    with pytest.raises(ValueError, match="unknown selected writing"):
        BriefComposer(model, selected_writing_version="v9")
    assert not model.requests


@pytest.mark.parametrize(
    "field,value",
    [
        ("schema_version", "final-brief-content-v0.2"),
        ("fidelity_version", "brief-fidelity-v0.16"),
        ("prompt_version", "brief-composition-v0.15"),
    ],
)
def test_selected_tuple_cannot_be_mixed_with_all_findings_reader_versions(field, value):
    input, selection, package, content, _ = dated_case()
    composition, _ = compose(input, selection, [rendered(package, content), ACCEPT])
    with pytest.raises(ValueError):
        validate_composition(input, composition.model_copy(update={field: value}))


@pytest.mark.parametrize("attention,composition", [(False, True), (True, False), (True, True)])
def test_selected_pin_is_durable_strict_and_requires_both_capabilities(
    monkeypatch, attention, composition
):
    from pib.application.capabilities import CapabilitySettings
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from pib.core.errors import PortError
    from tests.unit.test_research_dialogue_execution import fixture as execution_fixture

    _, launch, *_ = execution_fixture(monkeypatch)
    snapshot = research_capability_snapshot()
    start = launch.start.model_copy(
        update={
            "input": {
                **launch.start.input,
                "admin_capabilities": CapabilitySettings(
                    enable_brief_composition=composition, enable_attention_intelligence=attention
                ).model_dump(mode="json"),
                "research_capabilities": snapshot,
            },
            "versions": launch.start.versions.model_copy(
                update={
                    "capability_versions": {
                        **launch.start.versions.capability_versions,
                        "brief-qualification-rendering": "v0.1",
                    }
                }
            ),
        }
    )
    assert (component_versions(start).get("brief-selected-writing") == "v0.1") is (
        attention and composition
    )
    legacy = start.model_copy(
        update={
            "input": {
                **start.input,
                "research_capabilities": research_capability_snapshot(selected_writing=False),
            }
        }
    )
    assert "brief-selected-writing" not in component_versions(legacy)
    for key, value in [
        ("brief-selected-writing", "v99"),
        ("brief-qualified-rendering", "v99"),
        ("brief-rendering", "v0.1"),
    ]:
        bad = {**snapshot, "versions": {**snapshot["versions"], key: value}}
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(
                start.model_copy(update={"input": {**start.input, "research_capabilities": bad}})
            )
    bad_root = start.model_copy(
        update={
            "versions": start.versions.model_copy(
                update={
                    "capability_versions": {
                        **start.versions.capability_versions,
                        "brief-selected-writing": "v0.1",
                    }
                }
            )
        }
    )
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(bad_root)
