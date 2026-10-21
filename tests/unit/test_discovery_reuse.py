"""RES-02/08 scripted coordination through real adapters and Runtime, no paid I/O."""

import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from pydantic import HttpUrl, ValidationError

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider, SourceDenied
from pib.adapters.research_tools.simulated import RegistryRecord, SimulatedRegistryAdapter
from pib.agents.research.agent import ResearchAgent
from pib.agents.research.discovery import discovery_request, historical_source_leads
from pib.agents.research.models import ResearchDecision, ResearchHistoryItem
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision
from pib.runtime.policy import fail
from pib.runtime.records import OperationStatus
from pib.runtime.tool import RuntimeTool
from pib.tools.discovery import EXA_CAPABILITY, REGISTRY_CAPABILITY
from pib.tools.models import ToolPolicy, ToolRequest
from pib.tools.research import InspectionResult, SearchResult
from tests.presentation_support import OWNER, run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_historical_review import historical
from tests.unit.test_research_source_tools import NOW, discovery_grant, inspector, page


class Ledger:
    """Contract fake; real PostgreSQL tests independently cover durable enforcement."""

    def __init__(self):
        self.operations = {}
        self.limit = 20
        self.reservations = []

    async def begin_operation(self, principal, operation):
        prior = self.operations.get(operation.operation_ref)
        if prior:
            if prior.request_fingerprint != operation.request_fingerprint:
                raise fail(ErrorCategory.INVALID_OPERATION, "OPERATION_CONFLICT")
            if prior.status != OperationStatus.SUCCEEDED:
                raise fail(ErrorCategory.INVALID_OPERATION, "AMBIGUOUS_OPERATION")
            return prior
        if len(self.operations) >= self.limit:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOOL_LIMIT")
        self.operations[operation.operation_ref] = operation
        self.reservations.append(operation.attribution["cost_reservation"])
        return operation

    async def finish_operation(self, principal, operation, usage):
        self.operations[operation.operation_ref] = operation.model_copy(update={"usage": usage})


def provider_fixture(*, registry_outcome="OK", exa_status=200):
    state = {"rights": discovery_grant(), "credential": True}
    exa_calls = []

    def search(request):
        exa_calls.append(json.loads(request.content))
        return httpx.Response(
            exa_status,
            json={
                "results": [{"url": "https://source.example/doc", "title": "Original record"}],
                "costDollars": {"total": 0.007},
                "requestId": "synthetic-exa-receipt",
            },
        )

    exa = ExaSearchAdapter(
        "synthetic-key",
        lambda: state["rights"],
        clock=lambda: NOW,
        transport=httpx.MockTransport(search),
    )
    registry = SimulatedRegistryAdapter(
        (
            RegistryRecord(
                collection="notices",
                record_kind="amendment",
                terms=("measurement",),
                candidate={"url": "https://source.example/doc", "title": "Amendment"},
            ),
        ),
        lambda: state["rights"],
        test_environment="TEST",
        credential_available=lambda: state["credential"],
        clock=lambda: NOW,
        outcome=registry_outcome,
    )
    provider = ResearchToolProvider(exa, inspector(page), additional_discovery=(registry,))
    return provider, registry, exa_calls, state


def decision(capability=REGISTRY_CAPABILITY, **changes):
    return ResearchDecision.model_validate(
        {
            "action": "search",
            "skill": "discovery",
            "summary": "Find authoritative amendment",
            "query": "measurement",
            "discovery_capability_ref": capability,
            "registry_options": {"collection": "notices", "record_kind": "amendment"}
            if capability == REGISTRY_CAPABILITY
            else None,
            **changes,
        }
    )


def runtime(provider, ledger, name="research.registry_search", *, allowed=True, gate=None):
    return RuntimeTool(
        provider=provider,
        repository=ledger,
        authorization=SimpleNamespace(
            authorize=AsyncMock(
                return_value=AuthorizationDecision(
                    allowed=allowed, policy_version="controlled-test", reason_code="TEST"
                )
            )
        ),
        gate=gate or SimpleNamespace(check=AsyncMock()),
        principal=OWNER,
        agent_run_id="run:test",
        versions=deployed_versions("scripted", "test"),
        policy=ToolPolicy(
            max_cost_usd=0.007 if name == "research.search" else 0, timeout_seconds=2
        ),
        telemetry=SimpleNamespace(emit=lambda _: None),
        revalidate=provider.revalidate,
    )


def test_catalog_admission_requires_current_credentials_and_every_right():
    provider, registry, calls, state = provider_fixture()
    assert len(provider.discovery_catalog()) == 2
    assert registry.capability().execution_kind == "CONTROLLED_SIMULATION"
    state["credential"] = False
    assert [c.capability_ref for c in provider.discovery_catalog()] == [EXA_CAPABILITY]
    provider.search.api_key = None
    assert provider.discovery_catalog() == ()
    state["credential"] = True
    for field in ("allow_query_submission", "allow_metadata_retention", "allow_metadata_display"):
        state["rights"] = discovery_grant().model_copy(update={field: False})
        assert provider.discovery_catalog() == ()
    state["rights"] = discovery_grant().model_copy(update={"expires_at": NOW})
    assert provider.discovery_catalog() == ()
    assert not registry.calls and not calls


@pytest.mark.parametrize(
    "changes",
    [
        {"discovery_capability_ref": "unregistered"},
        {"registry_options": None},
        {"discovery_capability_ref": EXA_CAPABILITY},
        {"registry_options": {"collection": "private", "record_kind": "amendment"}},
        {"registry_options": {"collection": "notices", "record_kind": "amendment", "cost": 0}},
    ],
)
def test_selection_extensions_reject_unknown_or_cross_contract_arguments(changes):
    provider, registry, calls, _ = provider_fixture()
    with pytest.raises((ValueError, ValidationError)):
        discovery_request(decision(**changes), provider.discovery_catalog(), "op")
    assert not registry.calls and not calls


def test_selection_extensions_survive_and_collection_changes_are_distinct():
    async def exercise():
        provider, registry, calls, _ = provider_fixture()
        request = discovery_request(decision(), provider.discovery_catalog(), "registry:1")
        result = await runtime(provider, Ledger()).execute(request)
        assert result.content["candidates"][0]["evidence_eligible"] is False
        assert registry.calls[0].registry_options.collection == "notices"
        assert not calls
        other = discovery_request(
            decision(
                registry_options={
                    "collection": "publications",
                    "record_kind": "amendment",
                }
            ),
            provider.discovery_catalog(),
            "registry:2",
        )
        assert (await runtime(provider, Ledger()).execute(other)).content["candidates"] == []
        assert len(registry.calls) == 2

    run(exercise())


@pytest.mark.parametrize("failure", ["iam", "budget", "operation_limit"])
def test_runtime_controls_prevent_dispatch(failure):
    async def exercise():
        provider, registry, calls, _ = provider_fixture()
        ledger = Ledger()
        gate = SimpleNamespace(check=AsyncMock())
        if failure == "operation_limit":
            ledger.limit = 0
        if failure == "budget":
            ledger.begin_operation = AsyncMock(
                side_effect=fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "BUDGET_EXHAUSTED")
            )
        request = discovery_request(decision(), provider.discovery_catalog(), "blocked")
        with pytest.raises(PortError):
            await runtime(provider, ledger, allowed=failure != "iam", gate=gate).execute(request)
        assert not registry.calls and not calls

    run(exercise())


def test_ambiguity_replay_preserves_started_receipt_without_retry():
    async def exercise():
        provider, registry, calls, _ = provider_fixture(registry_outcome="AMBIGUOUS")
        ledger = Ledger()
        request = discovery_request(decision(), provider.discovery_catalog(), "uncertain")
        with pytest.raises(PortError, match="TOOL_AMBIGUOUS"):
            await runtime(provider, ledger).execute(request)
        assert ledger.operations["uncertain"].status == OperationStatus.STARTED
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await runtime(provider, ledger).execute(request)
        assert len(registry.calls) == 1 and not calls
        assert ledger.reservations == [0]

    run(exercise())


def test_successful_replay_rechecks_rights_and_changed_arguments_conflict():
    async def exercise():
        provider, registry, _, state = provider_fixture()
        ledger = Ledger()
        request = discovery_request(decision(), provider.discovery_catalog(), "stable")
        first = await runtime(provider, ledger).execute(request)
        assert await runtime(provider, ledger).execute(request) == first
        assert len(registry.calls) == 1
        with pytest.raises(PortError, match="OPERATION_CONFLICT"):
            await runtime(provider, ledger).execute(
                request.model_copy(
                    update={
                        "arguments": {**request.arguments, "query": "changed"},
                    }
                )
            )
        state["rights"] = None
        with pytest.raises(SourceDenied):
            await runtime(provider, ledger).execute(request)
        direct = await provider.execute(request.model_copy(update={"operation_ref": "direct"}))
        assert direct.content["status"] == "DENIED" and len(registry.calls) == 1

    run(exercise())


def test_history_leads_keep_time_lineage_and_failures_without_current_authority():
    old = historical()
    contexts = (old, old.model_copy(update={"run_ref": "another:run", "status": "INCONCLUSIVE"}))
    leads = historical_source_leads(contexts)
    assert len(leads) == 2 and leads[0].url == leads[1].url
    assert leads[0].observed_at == old.source_attribution[0].observed_at
    assert leads[1].status == "INCONCLUSIVE"
    assert all(
        x.authority == "HISTORICAL_CONTEXT_ONLY" and x.eligibility == "UNKNOWN" for x in leads
    )
    assert historical_source_leads(()) == ()
    assert len(historical_source_leads((old, old))) == 1


@pytest.mark.parametrize(
    "mode,expected_searches,expected_inspections",
    [
        ("new", 1, 1),
        ("repeat", 0, 1),
        ("stale", 0, 1),
        ("unsuitable", 2, 1),
        ("unavailable", 2, 1),
    ],
)
def test_efficiency_counts_real_agent_tool_coordination(
    mode, expected_searches, expected_inspections, record_property
):
    """Script chooses actions; real adapters/Runtime produce receipts and source observations."""

    async def exercise():
        provider, registry, exa_calls, _ = provider_fixture(
            registry_outcome="UNAVAILABLE" if mode == "unavailable" else "OK"
        )
        ledger = Ledger()
        old = historical()
        source = old.source_attribution[0].model_copy(
            update={"source_url": HttpUrl("https://source.example/doc")}
        )
        if mode == "stale":
            source = source.model_copy(update={"observed_at": NOW - timedelta(days=365)})
        old = old.model_copy(update={"source_attribution": (source,)})
        history = (old,) if mode in {"repeat", "stale"} else ()
        current = context(
            discovery_available=True,
            historical_context=history,
            historical_source_leads=historical_source_leads(history),
        )
        current = current.model_copy(
            update={"discovery_capabilities": provider.discovery_catalog()}
        )
        script = []
        if mode in {"unsuitable", "unavailable"}:
            script.append(
                decision(
                    registry_options={
                        "collection": "publications",
                        "record_kind": "amendment",
                    }
                )
            )
        if mode not in {"repeat", "stale"}:
            script.append(decision(EXA_CAPABILITY))
        script.extend(
            [
                ResearchDecision(
                    action="inspect",
                    skill="inspection",
                    url="https://source.example/doc",
                    summary="Verify current original passage using a known locator",
                ),
                ResearchDecision(
                    action="finish",
                    skill="synthesis",
                    summary="Stop with inspected evidence; retain calibration uncertainty",
                    gaps=("Calibration is not established by this controlled passage",),
                ),
            ]
        )
        inspections = 0
        for index, scripted in enumerate(script):
            model = Model(scripted.model_dump(mode="json"))
            actual = await ResearchAgent(model=model).decide(
                current, operation_ref=f"decision:{index}"
            )
            supplied = json.loads(model.calls[0][0].input_json)
            assert supplied["historical_source_leads"] == [
                x.model_dump(mode="json") for x in historical_source_leads(history)
            ]
            if actual.action == "finish":
                assert current.observations and actual.gaps
                break
            if actual.action == "search":
                request = discovery_request(actual, provider.discovery_catalog(), f"op:{index}")
            else:
                request = ToolRequest(
                    operation_ref=f"op:{index}",
                    tool_name="research.inspect",
                    tool_version="v0.1",
                    arguments={"url": str(actual.url)},
                )
            response = await runtime(provider, ledger, request.tool_name).execute(request)
            result = (
                SearchResult.model_validate(response.content)
                if actual.action == "search"
                else (InspectionResult.model_validate(response.content))
            )
            if actual.action == "inspect":
                inspections += 1
                assert result.observation.retrieved_at == NOW
                assert result.observation.observation_ref not in old.evidence_refs
                current = current.model_copy(update={"observations": (result.observation,)})
            current = current.model_copy(
                update={
                    "history": (
                        *current.history,
                        ResearchHistoryItem(
                            action_ref=request.operation_ref,
                            action=actual.action,
                            summary=actual.summary + " " + result.reason,
                            tool_status=result.status,
                        ),
                    )
                }
            )
        record_property("discovery_operations", len(exa_calls) + len(registry.calls))
        record_property("inspection_operations", inspections)
        record_property("durable_receipts", len(ledger.operations))
        assert len(exa_calls) + len(registry.calls) == expected_searches
        assert inspections == expected_inspections
        assert len(ledger.operations) == expected_searches + expected_inspections
        assert all(op.status == OperationStatus.SUCCEEDED for op in ledger.operations.values())
        # No financial benefit inferred: Exa response cost is a synthetic test tariff.

    run(exercise())


def test_execution_binds_registered_registry_and_records_exact_selection(monkeypatch):
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def exercise():
        execution, launch, _, _, _, sessions, _ = fixture(monkeypatch)
        provider, registry, calls, _ = provider_fixture()
        execution.model = Model(decision().model_dump(mode="json"))
        execution.operations = Ledger()
        sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()
        execution.telemetry = SimpleNamespace(emit=lambda _: None)

        def policy(name):
            capability = next(
                (c for c in provider.discovery_catalog() if c.tool_name == name), None
            )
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
        old = historical()
        execution.research_history = SimpleNamespace(
            select=AsyncMock(return_value=(old.run_ref,)),
            assemble=AsyncMock(return_value=(old,)),
        )
        record = await runtime_record(execution, launch, ())
        result = await execution.step(record)
        assert len(registry.calls) == 1 and not calls
        entry = result.working_state["history"][-1]
        assert entry["discovery_capability_ref"] == REGISTRY_CAPABILITY
        assert entry["discovery_query"] == "measurement"
        assert entry["registry_options"] == {"collection": "notices", "record_kind": "amendment"}
        sessions.reserve.assert_awaited_once()
        sessions.settle.assert_awaited_once()
        payload = json.loads(execution.model.calls[0][0].input_json)
        assert payload["historical_source_leads"] and not payload["observations"]
        # Re-assembly, rather than retained locator copies, controls later visibility.
        execution.research_history.assemble.return_value = ()
        next_record = record.model_copy(update={"working_state": result.working_state})
        with pytest.raises(PortError, match="RESEARCH_HISTORY_EXPIRED_OR_CHANGED"):
            await execution.step(next_record)
        assert len(execution.model.calls) == 1 and len(registry.calls) == 1

    run(exercise())


@pytest.mark.parametrize(
    "changes",
    [
        {"tool_name": "research.unknown"},
        {"tool_version": "v9"},
        {"arguments": {"query": "measurement", "registry_options": {"collection": "notices"}}},
        {
            "arguments": {
                "query": "measurement",
                "max_results": 8,
                "registry_options": {"collection": "notices", "record_kind": "amendment"},
            }
        },
    ],
)
def test_direct_unregistered_or_invalid_requests_never_dispatch(changes):
    async def exercise():
        provider, registry, calls, _ = provider_fixture()
        request = discovery_request(decision(), provider.discovery_catalog(), "direct")
        response = await provider.execute(request.model_copy(update=changes))
        assert response.content["status"] == "INVALID" and response.cost_usd == 0
        assert not calls and not registry.calls

    run(exercise())


def test_simulation_has_no_dev_composition_or_configuration_mode():
    from pib.bootstrap.research import ResearchConfiguration
    from tests.unit.test_research_configuration import configuration

    with pytest.raises(ValueError, match="TEST"):
        SimulatedRegistryAdapter(
            (), discovery_grant, test_environment="DEV", credential_available=lambda: True
        )
    value = configuration().model_dump(mode="json")
    value["discovery_mode"] = "TEST_REGISTRY"
    with pytest.raises(ValidationError):
        ResearchConfiguration.model_validate(value)


def test_dev_replay_rejects_registered_but_ineligible_simulated_capability(tmp_path):
    from pib.bootstrap.research import AuthorizedResearchTools
    from tests.unit.test_research_configuration import configuration

    async def exercise():
        provider, registry, _, _ = provider_fixture()
        request = discovery_request(decision(), provider.discovery_catalog(), "prior:test")
        response = await provider.execute(request)
        configuration_value = configuration()
        path = tmp_path / "program.json"
        path.write_text(configuration_value.model_dump_json(), encoding="utf-8")
        tools = AuthorizedResearchTools(provider, None, path, configuration_value)
        assert tools.ready()
        assert all(c.capability_ref != REGISTRY_CAPABILITY for c in tools.discovery_catalog())
        with pytest.raises(PortError, match="DISCOVERY_NOT_ADMITTED"):
            await tools.execute(request)
        with pytest.raises(PortError, match="DISCOVERY_NOT_ADMITTED"):
            await tools.revalidate(request, response)
        assert len(registry.calls) == 1

    run(exercise())


def test_removed_registration_cannot_release_retained_success():
    async def exercise():
        provider, registry, _, _ = provider_fixture()
        ledger = Ledger()
        request = discovery_request(decision(), provider.discovery_catalog(), "removed")
        await runtime(provider, ledger).execute(request)
        provider.discovery.pop("research.registry_search")
        with pytest.raises(SourceDenied, match="no longer registered"):
            await runtime(provider, ledger).execute(request)
        assert len(registry.calls) == 1

    run(exercise())
