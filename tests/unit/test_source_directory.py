"""Scripted decisions and synthetic transports prove controls, not semantic quality."""

import hashlib
import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from pydantic import HttpUrl

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider
from pib.agents.research.agent import (
    ResearchAgent,
    research_input_json,
    research_investigation_binding,
)
from pib.core.errors import PortError
from pib.source_directory import (
    DirectoryConfigurationError,
    DirectoryIntegrityError,
    DirectorySnapshot,
    SourceDirectory,
    configured_source_directory,
)
from pib.tools.models import ToolPolicy
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_source_tools import NOW, inspector, page, source_grant

CATALOG = Path("config/source-directory/curated-sources-v0.1.json")


def admitted(path=CATALOG):
    return SourceDirectory(path, expected_digest=hashlib.sha256(path.read_bytes()).hexdigest())


def write_directory(tmp_path, sources):
    path = tmp_path / "directory.json"
    path.write_text(DirectorySnapshot(sources=tuple(sources)).model_dump_json(), encoding="utf-8")
    return admitted(path)


def test_import_preserves_all_candidates_and_disabled_rights():
    snapshot = admitted().snapshot()
    assert len(snapshot.sources) == 28
    assert sum(s.domain == "ai-ml" for s in snapshot.sources) == 14
    assert sum(s.domain == "cricket" for s in snapshot.sources) == 14
    assert sum(s.kind == "rss_discovery" for s in snapshot.sources) == 6
    assert all(s.usage_rights == "REVIEW_REQUIRED" for s in snapshot.sources)
    assert all(s.ingestion_state == "CURATED_NOT_ENABLED" for s in snapshot.sources)
    assert all(s.governance_status == "approved" for s in snapshot.sources)
    ndtv = next(s for s in snapshot.sources if s.source_id == "cr-ndtv-rss")
    assert ndtv.candidate_usage_rights == "PERSONAL_NONCOMMERCIAL_ONLY;HOLD"
    assert "DO NOT enable" in ndtv.caution
    assert "sha256:" in snapshot.provenance_ref


def test_missing_optional_is_normal_but_bad_config_is_distinct(tmp_path, monkeypatch):
    monkeypatch.delenv("PIB_CURATED_SOURCE_DIRECTORY_PATH", raising=False)
    monkeypatch.delenv("PIB_CURATED_SOURCE_DIRECTORY_SHA256", raising=False)
    assert configured_source_directory().snapshot() == DirectorySnapshot()
    with pytest.raises(DirectoryConfigurationError, match="unavailable or corrupt"):
        SourceDirectory(tmp_path / "missing", expected_digest="0" * 64).snapshot()
    with pytest.raises(DirectoryConfigurationError, match="not authorized"):
        SourceDirectory(CATALOG).snapshot()
    bad = tmp_path / "bad.json"
    bad.write_text('{"schema_version":"wrong"}')
    with pytest.raises(DirectoryConfigurationError, match="unavailable or corrupt"):
        admitted(bad).snapshot()
    monkeypatch.setenv("PIB_CURATED_SOURCE_DIRECTORY_SHA256", "0" * 64)
    monkeypatch.setenv("PIB_CURATED_SOURCE_DIRECTORY_ENABLED", "true")
    assert configured_source_directory().lookup()[1] == "FAILED"


@pytest.mark.parametrize("action", ["inspect", "search", "finish"])
def test_generic_research_may_choose_curated_or_search_or_no_source(action):
    snapshot = admitted().snapshot()
    source = snapshot.sources[0]
    output = {"action": action, "skill": "strategy", "summary": "Scripted tactical choice"}
    if action == "inspect":
        output["url"] = str(source.url)
    if action == "search":
        output["query"] = "unrelated astronomy original observations"
    model = Model(output)
    input = context(curated_sources=snapshot)
    decision = run(ResearchAgent(model=model).decide(input, operation_ref="curated-choice"))
    assert decision.action == action
    payload = json.loads(model.calls[0][0].input_json)
    assert len(payload["directory_catalog"]) == 28
    assert "curated_sources" not in payload
    assert "provenance_ref" not in payload["directory_catalog"][0]
    assert input.specialization_catalog is None
    assert "expected gap closure" in model.calls[0][0].instructions
    assert "curated-directory-v0.2" in model.calls[0][0].prompt_version
    # Synthesis/fulfilment payloads do not carry the full discovery directory.
    assert "curated_sources" not in json.loads(research_input_json(input))
    assert input.observations == ()


def test_empty_directory_preserves_request_and_review_binding():
    input = context()
    assert "curated_sources" not in json.loads(research_input_json(input, directory=True))
    model = Model({"action": "finish", "skill": "synthesis", "summary": "Unrelated request"})
    run(ResearchAgent(model=model).decide(input, operation_ref="empty"))
    assert "curated-directory" not in model.calls[0][0].prompt_version
    assert "Curated Source Directory" not in model.calls[0][0].instructions
    bound = context(curated_sources=admitted().snapshot())
    assert research_investigation_binding(input)[1] != research_investigation_binding(bound)[1]


@pytest.mark.parametrize("status", ["suspended", "deprecated", "retired"])
def test_lifecycle_and_version_integrity_preserve_pinned_metadata(tmp_path, status):
    original = admitted().snapshot().sources[0]
    before = original.model_dump_json()
    directory = write_directory(
        tmp_path, [original.model_copy(update={"governance_status": status})]
    )
    assert directory.condition(original) == status.upper()
    updated = original.model_copy(update={"metadata_version": "v0.2", "caution": "New limitation"})
    assert write_directory(tmp_path, [updated]).condition(original) == "UPDATED_METADATA"
    with pytest.raises(DirectoryIntegrityError, match="without version increment"):
        write_directory(
            tmp_path, [updated.model_copy(update={"metadata_version": "v0.1"})]
        ).condition(original)
    assert write_directory(tmp_path, []).condition(original) == "UNAVAILABLE"
    assert (
        write_directory(
            tmp_path, [updated.model_copy(update={"url": HttpUrl("https://other.example/")})]
        ).condition(original)
        == "LOCATOR_CHANGED"
    )
    assert original.model_dump_json() == before


@pytest.mark.parametrize(
    "rights",
    [
        "authorized",
        "missing",
        "expired",
        "revoked",
        "reservation-suspension",
        "fetch-suspension",
        "metadata-update",
        "lookup-failure",
        "lookup-failure-no-rights",
        "reservation-lookup-failure",
    ],
)
def test_curated_workflow_uses_runtime_and_real_inspection_rights(tmp_path, monkeypatch, rights):
    async def exercise():
        execution, launch, _, authorization, model, sessions, observations = fixture(monkeypatch)
        source = (
            admitted()
            .snapshot()
            .sources[0]
            .model_copy(update={"url": HttpUrl("https://source.example/doc")})
        )
        execution.source_directory = write_directory(tmp_path, [source])
        record = await runtime_record(execution, launch, observations)
        dispatched = []
        grant = source_grant()
        if rights == "expired":
            grant = grant.model_copy(update={"expires_at": NOW - timedelta(seconds=1)})
        grants = [] if rights in {"missing", "lookup-failure-no-rights"} else [grant]

        def suspend():
            execution.source_directory = write_directory(
                tmp_path, [source.model_copy(update={"governance_status": "suspended"})]
            )

        def transport(request):
            dispatched.append(str(request.url))
            result = page(request)
            if rights == "revoked" and request.url.path != "/robots.txt":
                grants.clear()
            if rights == "fetch-suspension" and request.url.path != "/robots.txt":
                suspend()
            if rights == "lookup-failure" and request.url.path != "/robots.txt":
                execution.source_directory.path = tmp_path / "unavailable.json"
            if rights == "authorized" and request.url.path != "/robots.txt":
                result = httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text='<h1>Original</h1><p>Result.</p><a href="/next">Next</a>',
                )
            return result

        provider = ResearchToolProvider(
            ExaSearchAdapter(None, lambda: None), inspector(transport, lambda: tuple(grants))
        )
        execution.tools.execute = provider.execute
        execution.tools.revalidate = provider.revalidate
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0, timeout_seconds=3)
        execution.telemetry = SimpleNamespace(emit=lambda _: None)

        async def begin(_, operation):
            if rights in {"lookup-failure-no-rights", "reservation-lookup-failure"}:
                execution.source_directory.path = tmp_path / "unavailable.json"
            if rights == "reservation-suspension":
                suspend()
            if rights == "metadata-update":
                execution.source_directory = write_directory(
                    tmp_path,
                    [
                        source.model_copy(
                            update={
                                "metadata_version": "v0.2",
                                "caution": "Updated curator limitation",
                            }
                        )
                    ],
                )
            return operation

        repository = SimpleNamespace(
            begin_operation=AsyncMock(side_effect=begin),
            finish_operation=AsyncMock(),
        )
        execution.operations = repository
        sessions.reserve, sessions.settle, sessions.store_source = (
            AsyncMock(),
            AsyncMock(),
            AsyncMock(),
        )

        async def store(_, __, observation, permit):
            sessions.sources = (*sessions.sources, observation)

        sessions.store_source.side_effect = store
        original_generate = model.generate
        selected_url = str(source.url)

        async def choose(request, output_type):
            result = await original_generate(request, output_type)
            return result.model_copy(
                update={
                    "output": {
                        "action": "inspect",
                        "skill": "inspection",
                        "summary": "Inspect scripted original",
                        "url": selected_url,
                    }
                }
            )

        model.generate = choose
        if rights in {"reservation-suspension", "fetch-suspension"}:
            with pytest.raises(PortError):
                await execution.step(record)
            assert any(e.kind == "curated-source.blocked" for e in sessions.events)
            sessions.store_source.assert_not_awaited()
            if rights == "reservation-suspension":
                assert dispatched == []
                # Retain the existing Runtime reservation/operation; never erase it to retry.
                sessions.reserve.assert_awaited_once()
            else:
                assert repository.finish_operation.call_args.args[1].status == "FAILED"
                assert repository.finish_operation.call_args.args[2]["cost_usd"] == 0
            return
        result = await execution.step(record)
        history = result.working_state["history"][-1]
        assert history["curated_source_attribution"] == source.attribution()
        allowed = rights in {
            "authorized",
            "metadata-update",
            "lookup-failure",
            "reservation-lookup-failure",
        }
        assert history["tool_status"] == ("OK" if allowed else "DENIED")
        assert sessions.store_source.await_count == (1 if allowed else 0)
        assert any(c.action == "pii.runtime.recover" for c in authorization.calls)
        assert repository.finish_operation.await_count == 1
        sessions.reserve.assert_awaited_once()
        sessions.settle.assert_awaited_once()
        if rights in {"missing", "expired", "lookup-failure-no-rights"}:
            assert dispatched == []
        inspection_event = next(e for e in sessions.events if e.kind == "research.inspect")
        assert inspection_event.data["evidence_acquired"] == allowed
        if rights in {"lookup-failure", "reservation-lookup-failure", "lookup-failure-no-rights"}:
            assert any(
                e.kind == "curated-directory.lookup" and e.data["status"] == "FAILED"
                for e in sessions.events
            )
        assert not sessions.finished  # Pointer metadata cannot publish a finding.
        if rights == "authorized":
            lead = result.working_state["candidates"][0]
            assert lead["url"] == "https://source.example/next"
            assert lead["curated_source_id"] == source.source_id
            suspend()
            selected_url = lead["url"]
            before = list(dispatched)
            next_record = record.model_copy(update={"working_state": result.working_state})
            replanned = await execution.step(next_record)
            assert replanned.working_state["history"][-1]["tool_status"] == "DENIED"
            assert (
                replanned.working_state["history"][-1]["curated_source_attribution"]
                == source.attribution()
            )
            assert dispatched == before

    run(exercise())


def test_suspension_after_decision_records_denial_without_dispatch(tmp_path, monkeypatch):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        source = admitted().snapshot().sources[0]
        execution.source_directory = write_directory(tmp_path, [source])
        record = await runtime_record(execution, launch, observations)
        original_generate = model.generate

        async def choose(request, output_type):
            response = await original_generate(request, output_type)
            execution.source_directory = write_directory(
                tmp_path, [source.model_copy(update={"governance_status": "suspended"})]
            )
            return response.model_copy(
                update={
                    "output": {
                        "action": "inspect",
                        "skill": "inspection",
                        "summary": "Scripted selected source",
                        "url": str(source.url),
                    }
                }
            )

        model.generate = choose
        result = await execution.step(record)
        assert result.working_state["history"][-1]["tool_status"] == "DENIED"
        assert any(e.kind == "curated-source.blocked" for e in sessions.events)
        assert (
            record.working_state["curated_sources"]["sources"][0]["governance_status"] == "approved"
        )

    run(exercise())


@pytest.mark.parametrize(
    "feed",
    [s for s in admitted().snapshot().sources if s.kind in {"rss_discovery", "rss_directory"}],
)
def test_feed_metadata_never_grants_acquisition(feed):
    def forbidden(request):
        raise AssertionError("unlicensed feed must not dispatch")

    from pib.tools.research import InspectRequest

    result = run(inspector(forbidden, lambda: ()).inspect(InspectRequest(url=feed.url), "feed"))
    assert result.status == "DENIED"
    assert result.observation is None


def test_publisher_grouping_is_preserved_without_creating_evidence():
    sources = admitted().snapshot().sources
    for prefix, group in [("cr-icc-", "icc"), ("ai-arxiv", "arxiv"), ("cr-espn-", "espncricinfo")]:
        entries = [s for s in sources if s.source_id.startswith(prefix)]
        assert len(entries) > 1
        assert {s.attribution()["origin_group"] for s in entries} == {group}
        assert all("independent authors" in s.origin_limitation for s in entries)


def test_tampered_pinned_directory_stops_before_model(tmp_path, monkeypatch):
    async def exercise():
        execution, launch, _, _, model, _, observations = fixture(monkeypatch)
        execution.source_directory = admitted()
        record = await runtime_record(execution, launch, observations)
        record.working_state["curated_sources"]["sources"][0]["caution"] = "Unadmitted replacement"
        with pytest.raises(PortError, match="CURATED_DIRECTORY_SNAPSHOT_CHANGED"):
            await execution.step(record)
        assert not model.calls

    run(exercise())


def test_specialized_research_can_use_directory_without_changing_skill_versions():
    from pib.agents.research.specializations import AI_ML_RESEARCH, default_specialization_catalog

    skills = default_specialization_catalog().snapshot(("ai-ml-research",))
    source = admitted().snapshot().sources[0]
    model = Model(
        {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Scripted relevant original",
            "url": str(source.url),
            "specializations": [AI_ML_RESEARCH.reference.model_dump()],
        }
    )
    input = context(
        curated_sources=DirectorySnapshot(sources=(source,)),
        specialization_catalog=skills,
        selected_specializations=(AI_ML_RESEARCH.reference,),
    )
    decision = run(ResearchAgent(model=model).decide(input, operation_ref="specialized-curated"))
    assert str(decision.url) == str(source.url)
    assert decision.specializations == (AI_ML_RESEARCH.reference,)
    assert skills.definitions[0].reference == AI_ML_RESEARCH.reference


def test_configuration_corruption_during_run_is_observable_and_fail_open(tmp_path, monkeypatch):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        execution.source_directory = write_directory(tmp_path, [admitted().snapshot().sources[0]])
        record = await runtime_record(execution, launch, observations)
        pinned = record.working_state["curated_sources"]
        execution.source_directory.path.write_text("{}")
        result = await execution.step(record)
        assert result.result_ref
        assert model.calls
        assert "curated_sources" not in json.loads(model.calls[0].input_json)
        assert result.working_state["curated_sources"] == pinned
        assert any(
            e.kind == "curated-directory.lookup" and e.data["status"] == "FAILED"
            for e in sessions.events
        )

    run(exercise())


def test_new_runs_only_admit_current_approved_metadata(tmp_path, monkeypatch):
    async def exercise():
        execution, launch, _, _, _, _, _ = fixture(monkeypatch)
        source = admitted().snapshot().sources[0]
        retired = source.model_copy(update={"governance_status": "retired"})
        execution.source_directory = write_directory(tmp_path, [retired])
        intake = await execution.prepare_start(launch.start)
        assert "curated_sources" not in intake.working_state

    run(exercise())
