"""Directory v0.2 control paths; scripted choices are not semantic relevance evidence."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchAgent, research_input_json
from pib.agents.research.models import DirectoryResearchDecision, ResearchDecision
from pib.application.task_privacy_outputs import research_output_document
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.policy import fail, fingerprint
from pib.source_directory import SourceDirectory, configured_source_directory
from pib.tools.models import ToolPolicy
from tests.presentation_support import run
from tests.unit.test_discovery_reuse import Ledger, provider_fixture
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_source_directory import CATALOG, admitted, write_directory


def choice(ids=(), **changes):
    return {
        "action": "search",
        "skill": "discovery",
        "summary": "Scripted advisory selection",
        "query": "measurement original evidence",
        "curated_source_ids": list(ids),
        **changes,
    }


@pytest.mark.parametrize("domain", ["ai-ml", "cricket", None])
def test_same_decision_selects_bounded_domain_advice_without_extra_call(domain):
    snapshot = admitted().snapshot()
    selected = tuple(s.source_id for s in snapshot.sources if s.domain == domain)[:4]
    model = Model(choice(selected))
    first = context(curated_sources=snapshot, directory_gap_search_available=True)
    decision = run(ResearchAgent(model=model).decide(first, operation_ref="selection"))
    assert decision.curated_source_ids == selected
    assert len(model.calls) == 1
    request, schema = model.calls[0]
    assert schema is DirectoryResearchDecision
    payload = json.loads(request.input_json)
    assert "curated_sources" not in payload
    assert len(payload["directory_catalog"]) == 28
    assert all("digest" in item for item in payload["directory_catalog"])
    later = first.model_copy(update={"curated_source_selection": selected})
    projected = json.loads(research_input_json(later, directory=True))
    records = projected["curated_sources"]["sources"]
    assert len(records) <= 4
    assert {s["source_id"] for s in records} == set(selected)
    assert all(s["domain"] == domain for s in records)
    assert all(s["caution"] and s["provenance_ref"] for s in records)
    assert first.observations == later.observations == ()
    assert "curated_source_selection" not in json.loads(research_input_json(later))


@pytest.mark.parametrize(
    "ids",
    [
        ("unknown-source",),
        ("ai-arxiv", "ai-arxiv"),
        tuple(s.source_id for s in admitted().snapshot().sources[:5]),
    ],
)
def test_unknown_duplicate_or_excess_selection_never_dispatches(ids):
    model = Model(choice(ids))
    with pytest.raises((ValueError, ValidationError)):
        run(
            ResearchAgent(model=model).decide(
                context(curated_sources=admitted().snapshot()),
                operation_ref="invalid-selection",
            )
        )


def test_selected_subset_cannot_be_silently_replaced():
    snapshot = admitted().snapshot()
    selected = (snapshot.sources[0].source_id,)
    model = Model(choice((snapshot.sources[-1].source_id,)))
    with pytest.raises(ValueError, match="pinned suggestions"):
        run(
            ResearchAgent(model=model).decide(
                context(curated_sources=snapshot, curated_source_selection=selected),
                operation_ref="changed-selection",
            )
        )


def test_disabled_configuration_does_not_read_file_and_preserves_baseline(monkeypatch):
    monkeypatch.setenv("PIB_CURATED_SOURCE_DIRECTORY_PATH", "missing-file.json")
    monkeypatch.setenv("PIB_CURATED_SOURCE_DIRECTORY_SHA256", "invalid")
    monkeypatch.delenv("PIB_CURATED_SOURCE_DIRECTORY_ENABLED", raising=False)
    directory = configured_source_directory()
    directory.snapshot = lambda: pytest.fail("disabled directory must not be read")
    assert directory.lookup()[1] == "DISABLED"
    output = {"action": "finish", "skill": "synthesis", "summary": "Ordinary research"}
    model = Model(output)
    run(ResearchAgent(model=model).decide(context(), operation_ref="baseline"))
    request, schema = model.calls[0]
    assert schema is ResearchDecision
    assert "directory" not in request.prompt_version
    assert "curated" not in request.input_json


@pytest.mark.parametrize("kind", ["missing", "malformed", "digest", "oversized", "empty"])
def test_lookup_failure_or_empty_configuration_does_not_block_admission(
    tmp_path, monkeypatch, kind
):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        path = tmp_path / "directory.json"
        if kind == "malformed":
            path.write_text('{"sources": "not-an-array"}')
        elif kind == "oversized":
            path.write_text(" " * 131073)
        elif kind == "empty":
            path.write_text('{"sources": []}')
        execution.source_directory = admitted(path) if path.exists() else SourceDirectory(path)
        if kind == "digest":
            execution.source_directory = SourceDirectory(CATALOG, expected_digest="0" * 64)
        record = await runtime_record(execution, launch, observations)
        result = await execution.step(record)
        assert result.result_ref
        assert model.calls
        assert "curated_sources" not in record.working_state
        lookups = [e for e in sessions.events if e.kind == "curated-directory.lookup"]
        assert lookups[-1].data["status"] == ("EMPTY" if kind == "empty" else "FAILED")
        assert lookups[-1].data["attempted"]

    run(exercise())


def test_selected_references_are_admitted_privacy_bindings_but_gaps_stay_narrative():
    snapshot = admitted().snapshot()
    selected = (snapshot.sources[0].source_id,)
    decision = DirectoryResearchDecision.model_validate(choice(selected))
    document = research_output_document(
        DirectoryResearchDecision,
        decision.model_dump(mode="json"),
        context(curated_sources=snapshot),
    )
    assert document
    with pytest.raises(ValueError, match="outside admitted"):
        research_output_document(
            DirectoryResearchDecision,
            choice(("foreign-source",)),
            context(curated_sources=snapshot),
        )


def test_one_gap_search_preserves_ordinary_discovery_and_records_candidates_not_evidence(
    monkeypatch,
):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        execution.source_directory = admitted()
        provider, _, dispatched, _ = provider_fixture()
        execution.tools = provider
        execution.tools.revalidate_evidence = AsyncMock()
        execution.tools.catalog = lambda: (True, ())
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0.007, timeout_seconds=2)
        execution.operations = Ledger()
        execution.telemetry = SimpleNamespace(emit=lambda _: None)
        sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()
        record = await runtime_record(execution, launch, observations)
        source_id = admitted().snapshot().sources[0].source_id
        original = model.generate
        output = choice(
            (source_id,),
            directory_gap_target="Independent measurement",
            gaps=("Independent measurement",),
        )

        async def choose(request, output_type):
            assert issubclass(output_type, ResearchDecision)
            response = await original(request, output_type)
            return response.model_copy(update={"output": output})

        model.generate = choose
        first = await execution.step(record)
        assert first.working_state["directory_gap_search_used"] is True
        assert len(dispatched) == 1
        assert first.working_state["observation_refs"] == record.working_state["observation_refs"]
        assert first.working_state["candidates"]
        guidance = next(e for e in sessions.events if e.kind == "curated-directory.guidance")
        assert guidance.data["selected_count"] == 1 and not guidance.data["evidence_acquired"]
        outcome = next(e for e in sessions.events if e.kind == "research.search")
        assert outcome.data["directory_gap_target"] == "Independent measurement"
        assert not outcome.data["evidence_acquired"]
        record = record.model_copy(update={"working_state": first.working_state})
        limited = await execution.step(record)
        assert len(dispatched) == 1
        assert sessions.events[-1].kind == "curated-directory.gap-search-limited"
        assert not sessions.events[-1].data["dispatched"]
        # Ordinary exploration is not capped by the directory's special allowance.
        output = choice((source_id,), query="another useful open web question")
        record = record.model_copy(update={"working_state": limited.working_state})
        ordinary = await execution.step(record)
        assert len(dispatched) == 2
        assert ordinary.working_state["directory_gap_search_used"] is True
        assert len(model.calls) == 3
        assert "directory_catalog" not in json.loads(model.calls[1].input_json)
        assert len(json.loads(model.calls[1].input_json)["curated_sources"]["sources"]) == 1

    run(exercise())


@pytest.mark.parametrize("failure", ["budget", "iam"])
def test_directory_targeted_search_cannot_bypass_execution_gates(monkeypatch, failure):
    async def exercise():
        execution, launch, _, authorization, model, sessions, observations = fixture(monkeypatch)
        execution.source_directory = admitted()
        provider, _, dispatched, _ = provider_fixture()
        execution.tools = provider
        execution.tools.revalidate_evidence = AsyncMock()
        execution.tools.catalog = lambda: (True, ())
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0.007, timeout_seconds=2)
        execution.operations = Ledger()
        execution.telemetry = SimpleNamespace(emit=lambda _: None)
        sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()
        record = await runtime_record(execution, launch, observations)
        original = model.generate

        async def choose(request, output_type):
            result = await original(request, output_type)
            return result.model_copy(
                update={
                    "output": choice(
                        (admitted().snapshot().sources[0].source_id,),
                        directory_gap_target="Measurement",
                        gaps=("Measurement",),
                    )
                }
            )

        model.generate = choose
        if failure == "budget":
            sessions.reserve.side_effect = fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TEST_BUDGET")
        else:
            original_authorize = authorization.authorize

            async def deny_tool(request):
                result = await original_authorize(request)
                return (
                    result.model_copy(update={"allowed": False})
                    if request.action == "pii.runtime.recover"
                    else result
                )

            authorization.authorize = deny_tool
        with pytest.raises(PortError):
            await execution.step(record)
        assert dispatched == []

    run(exercise())


def test_changed_selected_pin_stops_before_model(monkeypatch):
    async def exercise():
        execution, launch, _, _, model, _, observations = fixture(monkeypatch)
        execution.source_directory = admitted()
        record = await runtime_record(execution, launch, observations)
        record.working_state["curated_source_selection"] = ["foreign-source"]
        record.working_state["curated_source_selection_fingerprint"] = fingerprint([])
        with pytest.raises(PortError, match="CURATED_DIRECTORY_SELECTION_CHANGED"):
            await execution.step(record)
        assert model.calls == []

    run(exercise())


def test_same_version_live_metadata_corruption_falls_back_without_rewriting_pin(
    tmp_path, monkeypatch
):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        source = admitted().snapshot().sources[0]
        execution.source_directory = write_directory(tmp_path, [source])
        record = await runtime_record(execution, launch, observations)
        original_pin = record.working_state["curated_sources"]
        execution.source_directory = write_directory(
            tmp_path,
            [source.model_copy(update={"caution": "Unversioned live edit"})],
        )
        result = await execution.step(record)
        assert result.result_ref
        assert result.working_state["curated_sources"] == original_pin
        assert "curated_sources" not in json.loads(model.calls[0].input_json)
        assert any(
            e.kind == "curated-directory.lookup" and e.data["status"] == "FAILED"
            for e in sessions.events
        )

    run(exercise())


def test_large_valid_gap_diagnostics_are_projected_without_blocking_research(monkeypatch):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        execution.source_directory = admitted()
        record = await runtime_record(execution, launch, observations)
        original = model.generate

        async def choose(request, output_type):
            response = await original(request, output_type)
            if issubclass(output_type, ResearchDecision):
                response = response.model_copy(
                    update={
                        "output": {
                            "action": "finish",
                            "skill": "synthesis",
                            "summary": "Disclose limitations",
                            "curated_source_ids": [],
                            "gaps": ["Unknown " + "x" * 7990] * 3,
                        }
                    }
                )
            return response

        model.generate = choose
        result = await execution.step(record)
        assert result.result_ref
        event = next(e for e in sessions.events if e.kind == "curated-directory.guidance")
        assert event.data["projection_truncated"]
        assert event.data["record_fingerprint"]

    run(exercise())


@pytest.mark.parametrize(
    "changes",
    [
        {
            "action": "search_parallel",
            "query": None,
            "discovery_choices": [
                {"query": "one", "discovery_capability_ref": "exa.metadata.v0.1"},
                {"query": "two", "discovery_capability_ref": "exa.metadata.v0.1"},
            ],
        },
        {"curated_source_ids": []},
        {"gaps": []},
    ],
)
def test_directory_gap_search_requires_one_operation_selected_advice_and_exact_gap(changes):
    output = choice(
        (admitted().snapshot().sources[0].source_id,),
        gaps=["Measurement"],
        directory_gap_target="Measurement",
    )
    output.update(changes)
    with pytest.raises(ValueError, match="directory gap search"):
        run(
            ResearchAgent(model=Model(output)).decide(
                context(curated_sources=admitted().snapshot()),
                operation_ref="invalid-gap-search",
            )
        )


def test_exhausted_action_allowance_cannot_create_directory_search():
    model = Model(choice())
    decision = run(
        ResearchAgent(model=model).decide(
            context(curated_sources=admitted().snapshot()).model_copy(
                update={"remaining_actions": 0}
            ),
            operation_ref="exhausted",
        )
    )
    assert decision.action == "finish" and not model.calls
