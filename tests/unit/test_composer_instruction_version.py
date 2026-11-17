"""Prompt attribution, legacy compatibility and unchanged independent review."""

import asyncio
import hashlib
import json

import pytest

from pib.agents.brief_composer import SOURCE_RIGHTS_GUIDANCE, BriefComposer
from pib.agents.brief_composition_instructions import READER_COMPOSITION_INSTRUCTIONS_V03
from pib.agents.brief_presentation import READER_GUIDANCE
from pib.core.final_brief import READER_COMPOSITION_VERSIONS, QualifiedBriefContent
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel, fixture
from tests.unit.test_reader_composition import guidance


def requests(version, *, personalized=False, rights=False):
    input, content = fixture()
    model = ScriptedModel(
        [
            QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                mode="json"
            ),
            ACCEPT,
        ]
    )
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
            reader_composition_version=version,
            max_output_tokens=4096,
        ).compose(
            input,
            operation_ref="versioned-composition",
            now=lambda: input.outcome.evaluated_at,
            presentation_guidance=guidance() if personalized else None,
            restricted_source_passages=("A separate synthetic source passage.",) if rights else (),
        )
    )
    return result, model.requests


def test_frozen_study_prompt_has_one_authoritative_definition():
    assert hashlib.sha256(READER_COMPOSITION_INSTRUCTIONS_V03.encode()).hexdigest() == (
        "5e8846137fc7107f8225779e5eee398ecfdab904fb31f270b82c21562e2187e3"
    )
    _, calls = requests("v0.3")
    assert len(calls) == 2
    assert calls[0].instructions == READER_COMPOSITION_INSTRUCTIONS_V03
    assert calls[0].prompt_version == "brief-composition-v0.15"
    assert calls[1].prompt_version == "brief-fidelity-v0.16"


@pytest.mark.parametrize("personalized", [False, True])
@pytest.mark.parametrize("rights", [False, True])
def test_only_composer_instructions_change_between_current_and_new_version(personalized, rights):
    old_result, old = requests("v0.2", personalized=personalized, rights=rights)
    result, new = requests("v0.3", personalized=personalized, rights=rights)
    assert old[0].input_json == new[0].input_json
    assert (
        old[0].output_schema_version == new[0].output_schema_version == "final-brief-content-v0.2"
    )
    assert old[0].max_output_tokens == new[0].max_output_tokens == 4096
    assert old[1].instructions == new[1].instructions
    assert old[1].input_json == new[1].input_json
    assert old_result.presentation_binding_fingerprint == result.presentation_binding_fingerprint
    assert READER_GUIDANCE not in new[0].instructions
    assert (SOURCE_RIGHTS_GUIDANCE in new[0].instructions) == rights
    assert json.loads(new[0].input_json).get("presentation_guidance") == (
        json.loads(old[0].input_json).get("presentation_guidance")
    )


@pytest.mark.parametrize("version", ["v0.1", "v0.2"])
def test_legacy_prompt_assembly_stays_byte_identical(version):
    _, calls = requests(version)
    # Golden hashes pin retained request bytes independently of assembly code.
    assert hashlib.sha256(calls[0].instructions.encode()).hexdigest() == (
        "82c6714c7565fe0fe7fcde44aca4256d2c61ab93ad7e436b606a177685ea6b23"
    )
    expected_fidelity = {
        "v0.1": "b31b1b589660e051378eef148ac4e7a1cd812468911daa94100bdf3159cb266a",
        "v0.2": "10f55a1738d20c87edd482f637d1bedec6ab2841825d2d6b59e3091efb14c8d2",
    }
    assert hashlib.sha256(calls[1].instructions.encode()).hexdigest() == expected_fidelity[version]
    assert (calls[0].prompt_version, calls[1].prompt_version) == READER_COMPOSITION_VERSIONS[
        version
    ]
