"""Accepted-text/replay controls; scripted decisions do not prove semantic choices.

Scenario labels reference the seven offline Development checkpoints. Inputs below
are synthetic contract fixtures, never copies of private requests or model answers.
"""

import hashlib
import json
from pathlib import Path

import pytest

from pib.agents.research import models, skills
from pib.agents.research.agent import ResearchAgent
from pib.agents.research.models import ResearchInspectionWindow
from pib.core.pdf import PdfPageProvenance
from pib.core.research import SourceObservation
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context

PROVENANCE = json.loads(
    (Path(__file__).parents[1] / "fixtures/research_instruction_versions.json").read_text()
)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def rendered(definitions):
    return "\n".join(f"{s.name} ({s.version}): {s.guidance}" for s in definitions)


def observation(value, *, pdf=False, excerpt="Synthetic text, not research evidence."):
    return SourceObservation(
        observation_ref="synthetic:source",
        source_url="https://source.example/report",
        retrieved_at=value.observed_at,
        retrieval_status="RETRIEVED",
        tool_operation_ref="synthetic:inspection",
        content_sha256=digest(excerpt),
        excerpt=excerpt,
        pdf=PdfPageProvenance(
            document_sha256="a" * 64,
            page_text_sha256=digest(excerpt),
            page_number=1,
            page_count=2,
            page_characters=12000,
            text_offset=0,
        )
        if pdf
        else None,
    )


def test_exact_accepted_guidance_and_only_two_skill_updates():
    assert [s.name for s in skills.SKILLS] == [s.name for s in skills.SKILLS_V01]
    for old, new in zip(skills.SKILLS_V01, skills.SKILLS, strict=True):
        if new.name in PROVENANCE["accepted_guidance_sha256"]:
            assert digest(new.guidance) == PROVENANCE["accepted_guidance_sha256"][new.name]
            assert old.version == "v0.1" and new.version == "v0.2"
        else:
            assert old == new
    strategy = skills.SKILLS[0].guidance
    assert (
        strategy.count(
            "Compare inspected windows, history and actual gap closure before another fetch."
        )
        == 1
    )


def test_other_instruction_sections_and_historical_assembly_are_byte_exact():
    assert digest(skills.DECISION_INSTRUCTIONS_V015) == PROVENANCE["legacy_decision_sha256"]
    assert skills.DECISION_INSTRUCTIONS.replace(rendered(skills.SKILLS), "SKILLS", 1) == (
        skills.DECISION_INSTRUCTIONS_V015.replace(rendered(skills.SKILLS_V01), "SKILLS", 1)
    )
    for name, expected in PROVENANCE["unchanged_string_constants"].items():
        assert digest(getattr(skills, name)) == expected, name
    assert skills.decision_instructions("research-prompt-v0.15") == (
        skills.DECISION_INSTRUCTIONS_V015
    )
    assert skills.decision_instructions() == skills.DECISION_INSTRUCTIONS
    with pytest.raises(ValueError, match="unsupported"):
        skills.decision_instructions("research-prompt-unknown")


def test_input_output_schemas_and_property_order_remain_unchanged():
    for name, expected in PROVENANCE["schema_sha256"].items():
        schema = getattr(models, name).model_json_schema()
        assert digest(json.dumps(schema, ensure_ascii=False, separators=(",", ":"))) == expected
    assert skills.SCHEMA_VERSION == "research-decision-v0.7"
    assert skills.REVIEW_VERSION == "independent-research-review-v0.2"
    assert skills.LEGACY_SYNTHESIS_PROMPT_VERSION == "research-prompt-v0.15"
    assert skills.SYNTHESIS_PROMPT_VERSION == "research-prompt-v0.17"


def test_retained_v015_envelope_cannot_silently_resume_under_v016():
    from pib.bootstrap.research_execution import research_versions
    from pib.core.errors import PortError
    from pib.runtime.policy import compatible
    from tests.integration.test_integrated_research_storage import program

    current = research_versions(program())
    assert current.agent_definition == "research-agent-v0.17"
    assert current.prompt == "research-prompt-v0.16"
    legacy = current.model_copy(
        update={"agent_definition": "research-agent-v0.15", "prompt": "research-prompt-v0.15"}
    )
    assert legacy.model_validate_json(legacy.model_dump_json()) == legacy
    for before, after in ((legacy, current), (current, legacy)):
        with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
            compatible(before, after)
    wire = Model({})
    with pytest.raises(ValueError, match="unsupported"):
        ResearchAgent(model=wire, decision_prompt_version="unsupported")
    assert not wire.calls


@pytest.mark.parametrize("feedback", [None, "v0.1", "v0.2"])
@pytest.mark.parametrize("pdf", [False, True])
@pytest.mark.parametrize("locator", [None, "v0.1"])
def test_conditional_assembly_and_request_contract_match_legacy(feedback, pdf, locator):
    value = context()
    source = observation(value, pdf=pdf)
    value = value.model_copy(
        update={
            "observations": (source,),
            "inspection_feedback_version": feedback,
            "pdf_inspection_version": "v0.1" if pdf else None,
            "locator_judgment_version": locator,
        }
    )
    requests = []
    for version in (skills.LEGACY_PROMPT_VERSION, skills.PROMPT_VERSION):
        model = Model({"action": "finish", "skill": "synthesis", "summary": "Synthetic stop"})
        run(
            ResearchAgent(model=model, decision_prompt_version=version).decide(
                value, operation_ref="synthetic:paired"
            )
        )
        assert len(model.calls) == 1
        requests.append(model.calls[0])
    (old, old_schema), (new, new_schema) = requests
    assert old_schema is new_schema
    assert old.model_dump(exclude={"instructions", "prompt_version"}) == new.model_dump(
        exclude={"instructions", "prompt_version"}
    )
    assert old.instructions.replace(rendered(skills.SKILLS_V01), "SKILLS", 1) == (
        new.instructions.replace(rendered(skills.SKILLS), "SKILLS", 1)
    )
    assert old.prompt_version.replace(skills.LEGACY_PROMPT_VERSION, "VERSION", 1) == (
        new.prompt_version.replace(skills.PROMPT_VERSION, "VERSION", 1)
    )
    assert ("PDF inspection v0.1" in new.instructions) == pdf


@pytest.mark.parametrize(
    ("offset", "section"),
    [
        (6000, None),
        (12000, None),
        (18000, None),
        (0, None),
        (0, "Specification"),
        (0, "Exact heading \u00b6"),
    ],
)
def test_valid_offset_and_selector_contract(offset, section):
    # Generic structural fixtures, not scenario-specific expected decisions.
    value = context()
    value = value.model_copy(
        update={
            "observations": (observation(value, excerpt="x" * 6000),),
            "inspection_windows": (
                ResearchInspectionWindow(
                    observation_ref="synthetic:source",
                    offset=max(0, offset - 6000),
                    total_characters=24000,
                    sections=(section,) if section else (),
                    source_type="text/plain",
                    truncated=True,
                    continuation_offset=max(6000, offset),
                ),
            ),
        }
    )
    wire = Model(
        {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Synthetic navigation",
            "url": "https://source.example/report",
            "section": section,
            "offset": offset,
        }
    )
    result = run(ResearchAgent(model=wire).decide(value, operation_ref="synthetic:choice"))
    assert result.section == section and result.offset == offset
    assert json.loads(wire.calls[0][0].input_json)["inspection_windows"][0] == (
        value.inspection_windows[0].model_dump(mode="json")
    )


def test_guessed_selector_discouraged_without_new_tool_or_publication_authority():
    text = next(s.guidance for s in skills.SKILLS if s.name == "inspection")
    assert "exact full section string supplied for that same URL" in text
    assert "titles, topics, clipped labels and another source's headings" in text
    assert "use section=null and relevant available offsets" in text
    assert "Page N locators and page-local offsets" in text
    assert "without requiring a text-section menu" in text
    assert "Denied content stays denied" in text
    # Identical authority, source-rights, budget and independent-review text is
    # pinned above; guidance changes do not add a new deterministic action veto.
    assert "Honor remaining_actions" in skills.BASE_INSTRUCTIONS
    for version in (skills.LEGACY_PROMPT_VERSION, skills.PROMPT_VERSION):
        model = Model({})
        value = context().model_copy(update={"remaining_actions": 0})
        result = run(
            ResearchAgent(model=model, decision_prompt_version=version).decide(
                value, operation_ref="synthetic:exhausted"
            )
        )
        assert result.action == "finish" and not model.calls
