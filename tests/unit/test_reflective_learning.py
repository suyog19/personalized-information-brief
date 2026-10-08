"""Prompt/context and structural safety; fixed outputs are not semantic evidence."""

import asyncio
import json
from dataclasses import replace
from pathlib import Path

import pytest

from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, prepare_request
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.learning import EvidenceContext
from tests.unit.test_knowledge_learning_agent import FixedModel, output, signal


def reflective():
    return replace(
        signal(),
        mode="REFLECTIVE",
        reflection_as_of="2026-10-08T12:00:00+00:00",
        evidence_context=(EvidenceContext("source", "2026-10-01T12:00:00+00:00"),),
    )


def test_reflection_has_time_source_context_but_keeps_simple_wire_and_immediate_prompt():
    request = prepare_request(reflective())
    assert request.prompt_version.startswith("knowledge-reflection-")
    assert request.output_schema_version == "knowledge-learning-response-v0.2"
    value = json.loads(request.input_json)
    assert value["evidence"][0]["source_ref"] == "source"
    assert value["evidence"][0]["occurred_at"] == "2026-10-01T12:00:00+00:00"
    assert value["reflection_as_of"] == reflective().reflection_as_of
    immediate = prepare_request(signal())
    assert immediate.prompt_version == "knowledge-learning-v0.8"
    assert (
        immediate.instructions
        == Path("src/pib/agents/knowledge_learning/prompts/learning-v0.8.txt").read_text()
    )
    assert "reflection_as_of" not in json.loads(immediate.input_json)


@pytest.mark.parametrize("operation", ["CREATE", "REFINE", "MERGE", "SPLIT", "RETIRE"])
def test_same_grounded_mapper_and_replay_identities_in_reflective_mode(operation):
    p = Principal(user_id="owner")
    model = FixedModel(output(operation))
    agent = KnowledgeLearningAgent(model)
    first = asyncio.run(agent.evaluate(p, reflective()))
    assert first == asyncio.run(agent.evaluate(p, reflective()))
    assert first[0].operation == operation
    assert model.calls == 2


def test_missing_reflective_metadata_fails_closed_unknown_source_age_stays_unknown():
    with pytest.raises(PortError):
        prepare_request(replace(reflective(), evidence_context=()))
    value = json.loads(
        prepare_request(
            replace(reflective(), evidence_context=(EvidenceContext("source"),))
        ).input_json
    )
    assert value["evidence"][0]["occurred_at"] is None


def test_empty_reflection_is_no_call_and_inconsistent_review_is_rejected():
    model = FixedModel(output())
    assert (
        asyncio.run(
            KnowledgeLearningAgent(model).evaluate(
                Principal(user_id="owner"),
                replace(reflective(), evidence_refs=(), sanitized_excerpts=()),
            )
        )
        == ()
    )
    assert model.calls == 0
    value = output()
    value["semantic_review"]["meaning_preserved"] = False
    proposals = asyncio.run(
        KnowledgeLearningAgent(FixedModel(value)).evaluate(Principal(user_id="owner"), reflective())
    )
    assert not proposals[0].fidelity_accepted and proposals[0].prose == ""
