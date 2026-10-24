"""Engineering integration quarantine: historic reads survive, experimental execution does not."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from pib.application.models import ProductError
from pib.core.errors import PortError
from pib.persistence.research_execution import ResearchProgram
from tests.capability_support import StaticCapabilities
from tests.integration.test_integrated_research_storage import program
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_product_service import service_fixture


def experimental(value):
    return ResearchProgram.model_validate(
        {
            **value.model_dump(mode="json"),
            "attention_approval_ref": "unpaid-fixture",
            "brief_composition_approval_ref": "unpaid-fixture",
            "communication_meaning_version": "v0.1",
        }
    )


def test_program_quarantine_preserves_legacy_execution_and_historical_wire_schema():
    legacy = program()
    assert legacy.execution_supported
    value = experimental(legacy)
    wire = value.model_dump_json()
    assert not value.execution_supported
    assert "execution_supported" not in value.model_dump()
    assert ResearchProgram.model_validate_json(wire).model_dump_json() == wire
    assert "communication_meaning_version" not in legacy.model_dump()


def test_execution_quarantine_does_not_revoke_rights_for_retained_history():
    value = configuration()
    assert value.valid()
    retained = value.model_copy(update={"program": experimental(value.program)})
    assert retained.valid()
    assert not retained.program.execution_supported


def test_product_cannot_admit_experimental_research_or_dispatch_models():
    async def exercise():
        service, record, _, _, sessions, orchestrator, *_ = service_fixture()
        service.program = experimental(service.program)
        assert not await service.available(record.start.principal, record.id)
        with pytest.raises(ProductError) as error:
            await service.start(record.start.principal, record.id, record.edit_token)
        assert error.value.code == "UNAVAILABLE"
        assert sessions.admits == 0
        assert not orchestrator.calls

    asyncio.run(exercise())


@pytest.mark.parametrize("entry", ["start", "step"])
@pytest.mark.parametrize("admin", [False, True])
def test_retained_experimental_launch_cannot_resume_past_runtime_admission(
    monkeypatch, entry, admin
):
    async def exercise():
        runtime, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        # Retain a valid typed Start/Runtime envelope and an unfinished launch.
        # An unconstrained AsyncMock completion would falsely choose recovery.
        record = await runtime_record(runtime, launch, observations)
        launch = launch.model_copy(update={"program": experimental(launch.program)})
        sessions.value = launch
        sessions.program_ready = AsyncMock(return_value=True)
        sessions.finish = AsyncMock()
        runtime.capabilities = StaticCapabilities(enable_attention_intelligence=admin)
        with pytest.raises(PortError) as error:
            if entry == "start":
                await runtime.prepare_start(launch.start)
            else:
                await runtime.step(record)
        assert error.value.error.code == (
            "RESEARCH_LAUNCH_UNAVAILABLE" if entry == "start" else "RESEARCH_PROGRAM_UNAVAILABLE"
        )
        sessions.program_ready.assert_not_awaited()
        sessions.finish.assert_not_awaited()
        assert not model.calls

    asyncio.run(exercise())
