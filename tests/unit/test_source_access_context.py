"""Exact model requests, context attribution and legacy prompt compatibility."""

import asyncio
import itertools
import json

import pytest

from pib.agents.research.agent import ResearchAgent, research_investigation_binding
from pib.agents.research.skills import DECISION_INSTRUCTIONS, PROMPT_VERSION
from pib.application.capabilities import CapabilitySettings
from pib.bootstrap.research import AuthorizedResearchTools
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_configuration import configuration


@pytest.mark.parametrize("flags", tuple(itertools.product((False, True), repeat=3)))
@pytest.mark.parametrize("discovery", [False, True])
def test_exact_decision_context_matches_flags_without_extra_calls(tmp_path, flags, discovery):
    async def scenario():
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(None, None, path, config)
        tools.discovery_catalog = lambda: ()
        settings = CapabilitySettings(
            version=7,
            **dict(
                zip(
                    (
                        "allow_fetch_all_public",
                        "allow_inspect_all_public",
                        "allow_store_all_public",
                    ),
                    flags,
                    strict=True,
                )
            ),
        )
        access = await tools.source_access(settings)
        scopes = tools.access_scopes() if access.catalogue != "NOT_ENUMERATED" else ()
        input = context(source_access=access, source_scopes=scopes, discovery_available=discovery)
        model = Model(
            {
                "action": "finish",
                "skill": "synthesis",
                "summary": "Synthetic no-evidence conclusion",
            }
        )
        await ResearchAgent(model=model).decide(input, operation_ref="synthetic:decision")
        assert len(model.calls) == 1
        request, _ = model.calls[0]
        payload = json.loads(request.input_json)
        assert payload["source_access"]["public_fetch"] == flags[0]
        assert payload["source_access"]["public_inspect"] == flags[1]
        assert payload["source_access"]["public_store"] == flags[2]
        assert payload["source_access"]["settings_version"] == 7
        assert payload["discovery_available"] == discovery
        if all(flags):
            assert payload["source_scopes"] == []
        else:
            assert len(payload["source_scopes"]) == 1
            assert payload["source_scopes"][0]["allowed_operations"] == [
                "fetch",
                "inspect",
                "store",
                "display",
            ]
        assert "not an exhaustive allowlist" in request.instructions
        assert "Runtime admission is authoritative" in request.instructions
        assert "within admitted scopes" not in request.instructions
        assert "describe actual admitted capabilities" not in request.instructions
        assert request.prompt_version.endswith("-source-access-v0.1")
        body, digest = research_investigation_binding(input)
        assert body["source_access"] == access.model_dump(mode="json")
        changed = input.model_copy(
            update={"source_access": access.model_copy(update={"settings_version": 8})}
        )
        assert research_investigation_binding(changed)[1] != digest

    asyncio.run(scenario())


def test_legacy_decision_request_is_byte_compatible():
    async def scenario():
        model = Model(
            {"action": "finish", "skill": "synthesis", "summary": "Synthetic legacy decision"}
        )
        await ResearchAgent(model=model).decide(context(), operation_ref="synthetic:legacy")
        request, _ = model.calls[0]
        assert "source_access" not in json.loads(request.input_json)
        assert request.prompt_version == PROMPT_VERSION
        assert request.instructions.startswith(DECISION_INSTRUCTIONS)
        assert "within admitted scopes" in request.instructions

    asyncio.run(scenario())


def test_partial_grant_hints_describe_only_the_allowed_operations(tmp_path):
    config = configuration()
    partial = config.source_rights[0].model_copy(
        update={"allow_retain": False, "allow_display": False}
    )
    from pib.runtime.policy import fingerprint

    config = config.model_copy(
        update={
            "source_rights": (partial,),
            "program": config.program.model_copy(
                update={"source_policy_ref": fingerprint([partial.model_dump(mode="json")])}
            ),
        }
    )
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    tools = AuthorizedResearchTools(None, None, path, config)
    scopes = tools.access_scopes()
    assert len(scopes) == 1
    assert scopes[0].allowed_operations == ("fetch", "inspect")
    assert tools.catalog()[1] == ()  # Legacy context remains unchanged.


@pytest.mark.parametrize("public", [False, True])
def test_actual_context_builder_serializes_access_and_binds_independent_review(
    monkeypatch, tmp_path, public
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def scenario():
        execution, launch, history, authorization, model, sessions, observations = fixture(
            monkeypatch
        )
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(None, None, path, config)
        execution.tools.source_access = tools.source_access
        execution.tools.access_scopes = tools.access_scopes
        execution.tools.catalog = tools.catalog
        execution.capabilities = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(
                    allow_fetch_all_public=public,
                    allow_inspect_all_public=public,
                    allow_store_all_public=public,
                )
            )
        )
        start = launch.start.model_copy(
            update={
                "versions": launch.start.versions.model_copy(
                    update={
                        "capability_versions": {
                            **launch.start.versions.capability_versions,
                            "research-source-access": "v0.1",
                        }
                    }
                )
            }
        )
        launch = launch.model_copy(update={"start": start})
        sessions.value = launch
        record = await runtime_record(execution, launch, observations)
        result = await execution.step(record)
        assert result.result_ref and sessions.finished
        assert len(model.calls) == 3  # Existing decision, synthesis, independent review.
        decision, synthesis, review = [json.loads(r.input_json) for r in model.calls]
        assert decision["source_access"]["public_fetch"] is public
        assert synthesis["source_access"] == decision["source_access"]
        assert bool(decision["source_scopes"]) is not public
        assert review["investigation"]["source_access"] == decision["source_access"]
        assert model.calls[0].prompt_version.endswith("-source-access-v0.1")

    asyncio.run(scenario())


async def _bind_new_access(execution, record, sessions, tmp_path):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    config = configuration()
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    tools = AuthorizedResearchTools(None, None, path, config)
    execution.tools.source_access = tools.source_access
    execution.tools.access_scopes = tools.access_scopes
    execution.tools.catalog = tools.catalog
    settings = await execution.capabilities.current()
    execution.capabilities = SimpleNamespace(
        current=AsyncMock(
            return_value=settings.model_copy(
                update={
                    "allow_fetch_all_public": True,
                    "allow_inspect_all_public": True,
                    "allow_store_all_public": True,
                }
            )
        )
    )
    start = sessions.value.start
    versions = start.versions.model_copy(
        update={
            "capability_versions": {
                **start.versions.capability_versions,
                "research-source-access": "v0.1",
            }
        }
    )
    data = dict(start.input)
    if "research_capabilities" in data:
        pinned = data["research_capabilities"]
        data["research_capabilities"] = {
            **pinned,
            "versions": {**pinned["versions"], "research-source-access": "v0.1"},
        }
    sessions.value = sessions.value.model_copy(
        update={"start": start.model_copy(update={"versions": versions, "input": data})}
    )
    return record.model_copy(
        update={"snapshot": record.snapshot.model_copy(update={"versions": versions})}
    )


@pytest.mark.parametrize("pathway", ["correction", "gap"])
def test_serialized_correction_and_gap_resumption_keep_access_without_extra_model_stage(
    monkeypatch, tmp_path, pathway
):
    async def scenario():
        from tests.unit.test_bounded_research_correction import bounded
        from tests.unit.test_evidence_gap_recovery import configured

        counts = []
        for enabled in (False, True):
            if pathway == "correction":
                execution, record, sessions, model = await bounded(monkeypatch)
            else:
                execution, record, sessions, model, _ = await configured(monkeypatch, "finish")
            if enabled:
                record = await _bind_new_access(execution, record, sessions, tmp_path)
            first = await execution.step(record)
            assert first.result_ref is None
            result = first
            for _ in range(6):
                record = record.model_copy(
                    update={"working_state": json.loads(json.dumps(result.working_state))}
                )
                result = await execution.step(record)
                if result.result_ref:
                    break
            assert result.result_ref and sessions.finished
            counts.append(len(model.calls))
            if enabled:
                requests = [call[0] if isinstance(call, tuple) else call for call in model.calls]
                payloads = [json.loads(request.input_json) for request in requests]
                for payload in payloads:
                    access = payload.get("source_access") or payload.get("investigation", {}).get(
                        "source_access"
                    )
                    assert access is not None and access["public_fetch"] is True
                assert any(
                    (
                        p.get("correction_feedback")
                        if pathway == "correction"
                        else p.get("gap_recovery")
                    )
                    for p in payloads
                )
        assert counts[0] == counts[1]

    asyncio.run(scenario())
