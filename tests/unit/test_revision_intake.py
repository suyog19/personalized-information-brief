"""Trusted revision admission keeps accepted meaning separate from new evidence."""

import asyncio
from types import SimpleNamespace

import pytest

from pib.agents.intent_formation.models import IntentFormationInput
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.intent_execution import IntentExecution
from pib.core.errors import PortError
from pib.core.intent import IntentSemanticPayload, Meaning
from pib.identity.models import Principal


def test_revision_intake_uses_exact_owned_base_and_immutable_commit_precondition():
    principal = Principal(user_id="owner")
    payload = IntentSemanticPayload(
        goal=Meaning(
            text="Original meaning",
            authority="EARLIER_USER",
            evidence_refs=("original:expression",),
        )
    )
    base = SimpleNamespace(
        version=2, semantic_payload=payload, provenance_refs=("original:expression",)
    )
    calls = []

    class Canonical:
        async def get_version(self, caller, conversation, version):
            calls.append((caller, conversation, version))
            return base if caller == principal and version == 2 else None

        async def current(self, caller, conversation):
            return SimpleNamespace(version=3)

    execution = IntentExecution(
        model=None,
        memory_factory=None,
        canonical_factory=None,
        canonical_repository=Canonical(),
        operations=None,
        authorization=None,
        telemetry=None,
    )
    orchestrator = ApplicationOrchestrator(None, deployed_versions("test", "test"))
    record = orchestrator.create_record(principal, "Original expression").model_copy(
        update={"canonical_ref": "canonical:owned", "canonical_version": 2, "state": "saved"}
    )
    changed = orchestrator.change_record(record, "Change only the cadence")
    intake = asyncio.run(execution.prepare_start(changed.start))
    semantic = IntentFormationInput.model_validate(intake.working_state["semantic_input"])
    assert semantic.working_intent.goal == payload.goal
    assert semantic.conversation_evidence_refs == ("original:expression",)
    assert semantic.latest_user_input.original_expression == "Change only the cadence"
    assert intake.working_state["expected_canonical_version"] == 2
    assert intake.conversation_id == record.start.input["conversation_id"]
    assert calls == [(principal, intake.conversation_id, 2)]
    assert changed.id == record.id and changed.start.agent_run_id != record.start.agent_run_id
    continued = changed.start.model_copy(
        update={
            "input": {
                **changed.start.input,
                "conversation_evidence_refs": [
                    "failed:edit",
                    "clarification:answer",
                    "original:expression",
                ],
            }
        }
    )
    continued_intake = asyncio.run(execution.prepare_start(continued))
    continued_value = IntentFormationInput.model_validate(
        continued_intake.working_state["semantic_input"]
    )
    assert continued_value.conversation_evidence_refs == (
        "original:expression",
        "failed:edit",
        "clarification:answer",
    )
    assert continued_value.working_intent.goal == payload.goal
    assert continued_intake.working_state["expected_canonical_version"] == 2
    legacy = continued.model_copy(
        update={
            "agent_definition": "semantic-v0.13",
            "versions": continued.versions.model_copy(
                update={"agent_definition": "semantic-v0.13", "prompt": "v0.12"}
            ),
        }
    )
    legacy_intake = asyncio.run(execution.prepare_start(legacy))
    assert legacy_intake.working_state["semantic_input"]["conversation_evidence_refs"] == [
        "original:expression"
    ]
    excessive = continued.model_copy(
        update={
            "input": {
                **continued.input,
                "conversation_evidence_refs": [f"earlier:{index}" for index in range(20)],
            }
        }
    )
    with pytest.raises(PortError, match="CONTEXT_INPUT_LIMIT"):
        asyncio.run(execution.prepare_start(excessive))
    with pytest.raises(PortError, match="REVISION_BASE_UNAVAILABLE"):
        asyncio.run(
            execution.prepare_start(
                changed.start.model_copy(update={"principal": Principal(user_id="foreign")})
            )
        )
