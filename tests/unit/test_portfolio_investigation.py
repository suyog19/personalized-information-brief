"""Adaptive coordination/reuse controls with scripted decisions, real adapters and passages."""

import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider
from pib.adapters.research_tools.tavily_parallel import ParallelSearchAdapter, TavilySearchAdapter
from pib.agents.research.agent import ResearchAgent
from pib.agents.research.discovery import discovery_requests
from pib.agents.research.models import ResearchDecision
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.policy import fail
from pib.tools.models import ToolPolicy
from tests.presentation_support import OWNER, run
from tests.unit.test_discovery_reuse import Ledger
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_historical_review import historical
from tests.unit.test_research_source_tools import NOW, discovery_grant, inspector, page


def portfolio_fixture():
    calls = []
    inspections = []

    def wire(request):
        calls.append((request.url.host, json.loads(request.content)))
        locator = {"url": "https://source.example/doc", "title": "Primary measurement"}
        if request.url.host == "api.tavily.com":
            return httpx.Response(
                200,
                json={
                    "results": [locator],
                    "usage": {"credits": 1},
                    "request_id": "fixture-tavily",
                },
            )
        if request.url.host == "api.parallel.ai":
            return httpx.Response(
                200,
                json={
                    "results": [locator],
                    "usage": [{"name": "sku_search", "count": 1}],
                    "search_id": "fixture-parallel",
                },
            )
        return httpx.Response(200, json={"results": [locator], "costDollars": {"total": 0.007}})

    def original(request):
        if request.url.path != "/robots.txt":
            inspections.append(str(request.url))
        return page(request)

    transport = httpx.MockTransport(wire)
    provider = ResearchToolProvider(
        ExaSearchAdapter("test", discovery_grant, transport=transport, clock=lambda: NOW),
        inspector(original),
        additional_discovery=tuple(
            cls(
                "test",
                discovery_grant,
                max_cost_usd=0.08,
                tariff_ref="atlas-offline-test",
                transport=transport,
                clock=lambda: NOW,
            )
            for cls in (TavilySearchAdapter, ParallelSearchAdapter)
        ),
    )
    return provider, calls, inspections


def search(**changes):
    return {
        "action": "search",
        "skill": "discovery",
        "summary": "Find current primary record",
        "query": "measurement",
        "discovery_capability_ref": "tavily.search.v0.1",
        "provider_options": {"tavily": {"topic": "news", "search_depth": "basic"}},
        **changes,
    }


def scripted_execution(monkeypatch, previous=()):
    execution, launch, _, _, _, sessions, _ = fixture(monkeypatch)
    provider, calls, inspections = portfolio_fixture()
    sessions.sources = ()
    sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()

    async def store_source(principal, run_ref, source, permit):
        sessions.sources = (*sessions.sources, source)

    sessions.store_source = store_source
    execution.operations = Ledger()
    execution.telemetry = SimpleNamespace(emit=lambda _: None)

    def policy(name):
        if name == "research.inspect":
            return ToolPolicy(max_cost_usd=0, timeout_seconds=2)
        capability = next((c for c in provider.discovery_catalog() if c.tool_name == name), None)
        if capability is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "NOT_ADMITTED")
        return ToolPolicy(max_cost_usd=capability.max_cost_usd, timeout_seconds=2)

    execution.tools = SimpleNamespace(
        catalog=lambda: (True, ()),
        discovery_catalog=provider.discovery_catalog,
        policy=policy,
        execute=provider.execute,
        revalidate=provider.revalidate,
        revalidate_evidence=AsyncMock(),
    )
    if previous:
        execution.research_history = SimpleNamespace(
            select=AsyncMock(return_value=tuple(p.run_ref for p in previous)),
            assemble=AsyncMock(return_value=previous),
        )
    return execution, launch, sessions, provider, calls, inspections


def test_duplicate_discovery_is_prevented_but_explicit_revalidation_executes(monkeypatch):
    async def exercise():
        execution, launch, _, _, calls, _ = scripted_execution(monkeypatch)
        record = await runtime_record(execution, launch, ())
        for index, reason in enumerate((None, None, "Verify a newly reported correction")):
            execution.model = Model(search(revalidation_reason=reason))
            result = await execution.step(record)
            record = record.model_copy(update={"working_state": result.working_state})
            assert len(calls) == (1 if index < 2 else 2)
        history = record.working_state["history"]
        assert history[0]["tool_status"] == "OK"
        assert history[1]["tool_status"] == "INVALID"
        assert "Duplicate search prevented" in history[1]["summary"]
        assert history[2]["tool_status"] == "OK"

    run(exercise())


@pytest.mark.parametrize("stale", [False, True])
def test_repeat_reuses_locator_and_retains_current_evidence_coverage(
    monkeypatch, stale, record_property
):
    async def exercise():
        # Baseline: rediscover then inspect the admitted current original passage.
        baseline, launch, base_sessions, _, base_calls, base_inspections = scripted_execution(
            monkeypatch
        )
        record = await runtime_record(baseline, launch, ())
        baseline.model = Model(search())
        step = await baseline.step(record)
        record = record.model_copy(update={"working_state": step.working_state})
        inspect = {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Verify current primary evidence",
            "url": "https://source.example/doc",
        }
        baseline.model = Model(inspect)
        await baseline.step(record)
        baseline_source = base_sessions.sources[-1]
        assert len(base_calls) == 1 and len(base_inspections) == 1
        old = historical()
        attribution = old.source_attribution[0].model_dump(mode="json")
        attribution["source_url"] = "https://source.example/doc"
        if stale:
            attribution["observed_at"] = (NOW - timedelta(days=365)).isoformat()
        old = type(old).model_validate(
            {**old.model_dump(mode="json"), "source_attribution": [attribution]}
        )
        repeat, next_launch, sessions, _, calls, inspections = scripted_execution(
            monkeypatch, (old,)
        )
        repeat.model = Model(inspect)
        current = await runtime_record(repeat, next_launch, ())
        result = await repeat.step(current)
        source = sessions.sources[-1]
        supplied = json.loads(repeat.model.calls[0][0].input_json)
        assert supplied["historical_source_leads"][0]["eligibility"] == "UNKNOWN"
        assert supplied["historical_context"][0]["unresolved_questions"] == list(
            old.unresolved_questions
        )
        assert supplied["observations"] == []
        assert not calls and len(inspections) == 1
        assert (
            source.excerpt == baseline_source.excerpt
            and source.content_sha256 == baseline_source.content_sha256
        )
        assert source.retrieved_at == NOW and source.observation_ref not in old.evidence_refs
        assert result.working_state["observation_refs"] == [source.observation_ref]
        assert "Measured result 42." in source.excerpt
        record_property("baseline_discovery_calls", len(base_calls))
        record_property("reuse_discovery_calls", len(calls))
        record_property("retained_current_inspection_calls", len(inspections))
        record_property("rediscoveries_avoided", len(base_calls) - len(calls))
        record_property("identical_current_passage_sha256", source.content_sha256)

    run(exercise())


def test_complementary_contracts_keep_locator_origins_without_claiming_independence(monkeypatch):
    async def exercise():
        execution, launch, _, _, calls, _ = scripted_execution(monkeypatch)
        record = await runtime_record(execution, launch, ())
        for output in (
            search(),
            search(
                discovery_capability_ref="parallel.search.v0.1",
                provider_options={
                    "parallel": {"objective": "Find original methodology limits", "mode": "fast"}
                },
            ),
        ):
            execution.model = Model(output)
            result = await execution.step(record)
            record = record.model_copy(update={"working_state": result.working_state})
        assert len(calls) == 2
        candidate = result.working_state["candidates"][0]
        assert set(candidate["discovery_capability_refs"]) == {
            "tavily.search.v0.1",
            "parallel.search.v0.1",
        }
        assert len(result.working_state["candidates"]) == 1
        assert result.working_state["observation_refs"] == []
        assert calls[1][1]["objective"] == "Find original methodology limits"

    run(exercise())


def test_private_identifier_in_provider_objective_is_denied_before_dispatch(monkeypatch):
    async def exercise():
        execution, launch, _, _, calls, _ = scripted_execution(monkeypatch)
        execution.model = Model(
            search(
                discovery_capability_ref="parallel.search.v0.1",
                provider_options={"parallel": {"objective": "private account " + OWNER.user_id}},
            )
        )
        record = await runtime_record(execution, launch, ())
        with pytest.raises(PortError, match="RESEARCH_PRIVATE_IDENTIFIER_QUERY"):
            await execution.step(record)
        assert not calls

    run(exercise())


def test_duplicate_parallel_choices_and_unadmitted_provider_rejected_before_tools():
    provider, calls, _ = portfolio_fixture()
    first = {
        key: value for key, value in search().items() if key not in {"action", "skill", "summary"}
    }
    for choices in ((first, first), (first, {**first, "discovery_capability_ref": "unadmitted"})):
        output = ResearchDecision(
            action="search_parallel",
            skill="discovery",
            summary="Complementary coverage",
            discovery_choices=choices,
        )
        with pytest.raises(ValueError):
            discovery_requests(output, provider.discovery_catalog(), "bounded")
    assert not calls


def test_exhausted_action_allowance_stops_without_selecting_any_provider():
    provider, calls, _ = portfolio_fixture()
    model = Model(search())
    current = context().model_copy(
        update={"remaining_actions": 0, "discovery_capabilities": provider.discovery_catalog()}
    )
    actual = run(ResearchAgent(model=model).decide(current, operation_ref="stop"))
    assert actual.action == "finish" and not model.calls and not calls


def test_prior_failure_gaps_and_evaluator_objections_inform_next_contract(monkeypatch):
    async def exercise():
        old = historical().model_copy(
            update={
                "status": "INCONCLUSIVE:UNAVAILABLE",
                "limitations": ("Prior discovery did not obtain original methodology",),
            }
        )
        execution, launch, _, _, calls, _ = scripted_execution(monkeypatch, (old,))
        execution.model = Model(
            search(
                discovery_capability_ref="parallel.search.v0.1",
                provider_options={
                    "parallel": {"objective": "Find original methodology and calibration"}
                },
                summary="Investigate the retained methodology gap and independent review objection",
            )
        )
        record = await runtime_record(execution, launch, ())
        record = record.model_copy(
            update={
                "working_state": {
                    **record.working_state,
                    "objections": ["Calibration requires original methodology evidence"],
                }
            }
        )
        await execution.step(record)
        payload = json.loads(execution.model.calls[0][0].input_json)
        assert payload["historical_context"][0]["status"] == "INCONCLUSIVE:UNAVAILABLE"
        assert payload["evaluator_objections"] == [
            "Calibration requires original methodology evidence"
        ]
        assert payload["observations"] == []
        assert calls[0][1]["objective"] == "Find original methodology and calibration"

    run(exercise())


def test_router_never_turns_postdispatch_validation_into_zero_charge():
    from pib.tools.models import ToolRequest, ToolResponse

    async def exercise():
        provider, _, _ = portfolio_fixture()
        descriptor = next(c for c in provider.discovery_catalog() if c.provider_ref == "tavily")
        faulty = SimpleNamespace(
            capability=lambda: descriptor,
            discover=AsyncMock(
                return_value=ToolResponse(
                    content={"status": "INVALID_PROVIDER_STATUS"}, cost_usd=0.013
                )
            ),
        )
        provider.discovery[descriptor.tool_name] = faulty
        result = await provider.execute(
            ToolRequest(
                operation_ref="known-invalid",
                tool_name=descriptor.tool_name,
                tool_version="v0.1",
                arguments={"query": "measurement"},
            )
        )
        assert result.content["status"] == "UNAVAILABLE" and result.cost_usd == 0.013
        assert result.content["candidates"] == []

    run(exercise())


def test_private_locator_is_withheld_after_known_provider_usage():
    async def exercise():
        adapter = TavilySearchAdapter(
            "test",
            discovery_grant,
            max_cost_usd=0.08,
            tariff_ref="offline-dated-tariff",
            clock=lambda: NOW,
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    200,
                    json={
                        "results": [{"url": "http://127.0.0.1/private"}],
                        "usage": {"credits": 1},
                        "request_id": "synthetic",
                    },
                )
            ),
        )
        result = await adapter.discover({"query": "measurement", "options": {}})
        assert result.content["status"] == "UNAVAILABLE" and result.cost_usd == 0.008
        assert result.content["candidates"] == []

    run(exercise())
