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


@pytest.mark.parametrize("reader_version", ["v0.1", "v0.2", "v0.3"])
@pytest.mark.parametrize("attribution", [False, True])
def test_bound_research_context_reaches_real_composer_and_fidelity_without_extra_calls(
    monkeypatch, reader_version, attribution
):
    from dataclasses import replace

    from pib.application.research_capabilities import research_capability_snapshot
    from pib.core.final_brief import QualifiedBriefContent
    from tests.unit.test_reader_composition import guidance

    async def scenario():
        execution, launch, _, _, model, sessions, sources = fixture(monkeypatch)
        settings = CapabilitySettings(
            enable_brief_composition=True, enable_personalized_research=True
        )
        execution.capabilities = SimpleNamespace(current=AsyncMock(return_value=settings))
        launch = launch.model_copy(
            update={
                "program": launch.program.model_copy(
                    update={"personalization_approval_ref": "fixture"}
                ),
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "admin_capabilities": settings.model_dump(mode="json"),
                            "research_capabilities": research_capability_snapshot(
                                source_rights_correction=False,
                                reader_composition_version=reader_version,
                                selected_writing=attribution,
                            ),
                        },
                        "versions": launch.start.versions.model_copy(
                            update={
                                "capability_versions": {
                                    **launch.start.versions.capability_versions,
                                    "research-personalization": "v0.1",
                                    "brief-qualification-rendering": "v0.1",
                                }
                            }
                        ),
                    }
                ),
            }
        )
        sessions.value = launch
        context = replace(guidance(), task_ref=launch.admission.tracking_ref, purpose="research")

        async def retrieve(principal, task, purpose):
            assert principal == launch.start.principal and task == context.task_ref
            return replace(context, purpose=purpose)

        execution.personalization = SimpleNamespace(
            retrieve=retrieve,
            revalidate=AsyncMock(return_value=True),
        )
        execution.personal_state = SimpleNamespace(
            bind=AsyncMock(),
            check=AsyncMock(),
            restore=AsyncMock(side_effect=lambda principal, working: working),
            checkpoint=AsyncMock(side_effect=lambda principal, working: working),
        )
        execution.privacy = SimpleNamespace(permit_task_output=AsyncMock(return_value=True))
        original = model.generate
        _, content = brief_fixture()

        async def generate(request, output_type):
            if output_type is QualifiedBriefContent:
                model.calls.append(request)
                return ModelResponse(
                    output=QualifiedBriefContent(
                        content=content, qualification_renderings=()
                    ).model_dump(mode="json"),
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
        result = await execution.step(record)
        assert result.result_ref and finished[0].disposition == "PUBLISHED"
        assert finished[0].presentation_binding_fingerprint
        from pib.core.final_brief import READER_COMPOSITION_VERSIONS

        pair = READER_COMPOSITION_VERSIONS[reader_version]
        assert (finished[0].prompt_version, finished[0].fidelity_version) == pair
        started = next(e for e in sessions.events if e.kind == "brief.composition.started")
        assert started.data.get("writing_profile") == (
            "brief-reader-composition:" + reader_version if attribution else None
        )
        completed = next(e for e in sessions.events if e.kind == "brief.composition.completed")
        if attribution:
            assert completed.data["writing_profile"] == started.data["writing_profile"]
            assert completed.data["prompt_version"] == pair[0]
            assert completed.data["fidelity_version"] == pair[1]
        else:
            assert set(started.data) == {
                "admin_capabilities",
                "historical_approval_ref",
                "composer_version",
                "prompt_version",
                "fidelity_version",
            }
            assert set(completed.data) == {
                "disposition",
                "application_veto",
                "attempts",
                "input_fingerprint",
                "review_refs",
            }
        assert (started.data["prompt_version"], started.data["fidelity_version"]) == pair
        assert tuple(r.prompt_version for r in model.calls[-2:]) == pair
        assert len(model.calls) == 5  # Same decision/synthesis/review/compose/Fidelity roles.
        for request in model.calls[-2:]:
            import json

            assert (
                json.loads(request.input_json)["presentation_guidance"]["purpose"] == "presentation"
            )
        assert "Experienced in the subject" not in str(result.working_state)

    run(scenario())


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
