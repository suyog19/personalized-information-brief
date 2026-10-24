"""Real ResearchExecution/Composer/Fidelity control paths with scripted, unpaid models."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.application.capabilities import CapabilitySettings
from pib.core.errors import PortError
from pib.core.final_brief import FinalBriefContent
from pib.model.models import ModelResponse, ModelUsage
from tests.presentation_support import run
from tests.unit.test_final_brief import fixture as brief_fixture
from tests.unit.test_research_dialogue_execution import fixture, runtime_record


@pytest.mark.parametrize("enabled", [False, True])
def test_current_flag_and_admission_snapshot_control_real_composer_without_reference(
    monkeypatch, enabled
):
    async def scenario():
        execution, launch, _, _, model, sessions, sources = fixture(monkeypatch)
        settings = CapabilitySettings(enable_brief_composition=enabled)
        execution.capabilities = SimpleNamespace(current=AsyncMock(return_value=settings))
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "admin_capabilities": settings.model_dump(mode="json"),
                        }
                    }
                )
            }
        )
        assert launch.program.brief_composition_approval_ref is None
        sessions.value = launch
        original = model.generate
        _, content = brief_fixture()

        async def generate(request, output_type):
            if output_type is FinalBriefContent:
                model.calls.append(request)
                return ModelResponse(
                    output=content.model_dump(mode="json"),
                    provider="scripted",
                    model="fixture",
                    usage=ModelUsage(),
                )
            return await original(request, output_type)

        model.generate = generate
        finished = []

        async def finish(principal, ref, intent, completion, composition=None):
            sessions.finished = completion
            finished.append(composition)

        sessions.finish = finish
        record = await runtime_record(execution, launch, sources)
        await execution.step(record)
        assert sessions.finished is not None
        assert (finished[0] is not None) is enabled
        assert len(model.calls) == (5 if enabled else 3)
        if enabled:
            assert finished[0].disposition == "PUBLISHED"
            assert finished[0].attempts[0].fidelity.verdict == "ACCEPT"

    run(scenario())


def test_default_off_with_historical_attention_preserves_research_outcome(monkeypatch):
    async def scenario():
        execution, launch, _, _, model, sessions, sources = fixture(monkeypatch)
        launch = launch.model_copy(
            update={
                "program": launch.program.model_copy(
                    update={
                        "attention_approval_ref": "historical-attention",
                        "brief_composition_approval_ref": "historical",
                    }
                )
            }
        )
        sessions.value = launch
        record = await runtime_record(execution, launch, sources)
        await execution.step(record)
        assert sessions.finished is not None and len(model.calls) == 3
        assert not any(event.kind == "brief.composition.started" for event in sessions.events)

    run(scenario())


def test_disable_after_composer_response_stops_fidelity_and_retains_research(monkeypatch):
    async def scenario():
        execution, launch, _, _, model, sessions, sources = fixture(monkeypatch)
        reader = AsyncMock(return_value=CapabilitySettings(enable_brief_composition=True))
        execution.capabilities = SimpleNamespace(current=reader)
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "admin_capabilities": reader.return_value.model_dump(mode="json"),
                        }
                    }
                )
            }
        )
        sessions.value = launch
        original = model.generate
        _, content = brief_fixture()

        async def generate(request, output_type):
            if output_type is FinalBriefContent:
                model.calls.append(request)
                reader.return_value = CapabilitySettings(enable_brief_composition=False)
                return ModelResponse(
                    output=content.model_dump(mode="json"),
                    provider="scripted",
                    model="fixture",
                    usage=ModelUsage(),
                )
            return await original(request, output_type)

        model.generate = generate
        record = await runtime_record(execution, launch, sources)
        with pytest.raises(PortError, match="BRIEF_COMPOSITION_DISABLED"):
            await execution.step(record)
        assert sessions.finished is not None and len(model.calls) == 4
        assert any(event.kind == "brief.composition.failed" for event in sessions.events)

    run(scenario())
