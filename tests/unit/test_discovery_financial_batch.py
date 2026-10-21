"""Financial batch control paths; synthetic providers do not establish semantic quality."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.policy import fail
from pib.runtime.records import OperationStatus
from pib.runtime.tool import PreparedTool, RuntimeTool
from pib.runtime.tool_batch import execute_tool_batch
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse


def requests():
    refs = ("tool:batch:tavily", "tool:batch:parallel")
    return tuple(
        ToolRequest(
            operation_ref=ref,
            tool_name=f"research.search.{provider}",
            tool_version="v0.1",
            arguments={"query": "synthetic public information", "options": {}},
            batch_ref="batch:synthetic",
            batch_operation_refs=refs,
        )
        for ref, provider in zip(refs, ("tavily", "parallel"), strict=True)
    )


class Ledger:
    def __init__(self, events, ceiling=1):
        self.events, self.ceiling, self.rows, self.costs = events, ceiling, {}, {}

    async def begin_operation(self, principal, operation):
        self.events.append(("reserved", operation.operation_ref))
        if (len(self.rows) + 1) * 0.02 > self.ceiling:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "COST_LIMIT")
        self.rows[operation.operation_ref] = operation
        return operation

    async def mark_batch_dispatched(self, principal, run_id, batch_ref, operation_refs):
        if any(ref not in self.rows for ref in operation_refs):
            raise fail(ErrorCategory.INVALID_OPERATION, "TOOL_BATCH_INCOMPLETE")

    async def finish_operation(self, principal, operation, usage):
        self.rows[operation.operation_ref] = operation
        self.costs[operation.operation_ref] = usage["cost_usd"]


class Provider:
    def __init__(self, events, name, mode="success"):
        self.events, self.name, self.mode, self.calls = events, name, mode, 0

    async def execute(self, request):
        self.calls += 1
        self.events.append(("dispatch", self.name))
        if self.mode == "ambiguous":
            raise RuntimeError("synthetic uncertain dispatch")
        return ToolResponse(content={"candidate": self.name}, cost_usd=0.01)


def tool(ledger, provider, events, revalidate=None, denied=False):
    async def authorize(request):
        events.append(("authorized", provider.name))
        return AuthorizationDecision(
            allowed=not denied, policy_version="fixture", reason_code="fixture"
        )

    return RuntimeTool(
        provider=provider,
        repository=ledger,
        authorization=SimpleNamespace(authorize=authorize),
        gate=SimpleNamespace(check=AsyncMock()),
        principal=Principal(user_id="fixture-owner"),
        agent_run_id="fixture-run",
        versions=deployed_versions("test", "test"),
        policy=ToolPolicy(max_cost_usd=0.02, timeout_seconds=1),
        telemetry=SimpleNamespace(emit=lambda event: None),
        revalidate=revalidate,
    )


def test_batch_authorizes_and_reserves_every_operation_before_first_dispatch():
    events = []
    ledger = Ledger(events)
    providers = [Provider(events, name) for name in ("tavily", "parallel")]
    tools = [tool(ledger, provider, events) for provider in providers]
    outcomes = asyncio.run(execute_tool_batch(tuple(zip(tools, requests(), strict=True))))
    first_dispatch = next(i for i, event in enumerate(events) if event[0] == "dispatch")
    assert sum(event[0] == "authorized" for event in events[:first_dispatch]) == 2
    assert sum(event[0] == "reserved" for event in events[:first_dispatch]) == 2
    assert all(isinstance(outcome, ToolResponse) for outcome in outcomes)
    assert set(ledger.costs.values()) == {0.01}


@pytest.mark.parametrize("reject", ["budget", "authorization"])
def test_batch_admission_failure_prevents_every_dispatch_and_settles_known_aborts(reject):
    events = []
    ledger = Ledger(events, ceiling=0.025 if reject == "budget" else 1)
    providers = [Provider(events, name) for name in ("tavily", "parallel")]
    tools = [
        tool(ledger, provider, events, denied=reject == "authorization" and i == 1)
        for i, provider in enumerate(providers)
    ]
    with pytest.raises(PortError):
        asyncio.run(execute_tool_batch(tuple(zip(tools, requests(), strict=True))))
    assert [provider.calls for provider in providers] == [0, 0]
    assert all(row.status == OperationStatus.FAILED for row in ledger.rows.values())
    assert set(ledger.costs.values()) == {0}


def test_partial_ambiguity_preserves_known_sibling_charge_and_uncertain_exposure():
    events = []
    ledger = Ledger(events)
    providers = [Provider(events, "tavily", "ambiguous"), Provider(events, "parallel")]
    tools = [tool(ledger, provider, events) for provider in providers]
    outcomes = asyncio.run(execute_tool_batch(tuple(zip(tools, requests(), strict=True))))
    assert isinstance(outcomes[0], BaseException)
    assert isinstance(outcomes[1], ToolResponse)
    assert ledger.rows[requests()[0].operation_ref].status == OperationStatus.STARTED
    assert ledger.rows[requests()[1].operation_ref].status == OperationStatus.SUCCEEDED
    assert requests()[0].operation_ref not in ledger.costs
    assert ledger.costs[requests()[1].operation_ref] == 0.01


def test_prepared_operation_cannot_dispatch_twice_or_be_falsely_aborted():
    async def exercise():
        events = []
        ledger = Ledger(events)
        provider = Provider(events, "tavily")
        runtime = tool(ledger, provider, events)
        prepared = await runtime.prepare(single_request())
        await runtime.dispatch(prepared)
        with pytest.raises((PortError, ValueError)):
            await runtime.dispatch(prepared)
        with pytest.raises((PortError, ValueError)):
            await runtime.abort_prepared(prepared)
        assert provider.calls == 1
        assert ledger.costs[requests()[0].operation_ref] == 0.01

    asyncio.run(exercise())


def test_known_response_revoked_before_release_preserves_failed_charge_without_content():
    async def reject(request, response):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_REVOKED")

    async def exercise():
        events = []
        ledger = Ledger(events)
        provider = Provider(events, "tavily")
        runtime = tool(ledger, provider, events, revalidate=reject)
        with pytest.raises(PortError, match="TOOL_RESPONSE_REVOKED"):
            await runtime.execute(single_request())
        row = ledger.rows[requests()[0].operation_ref]
        assert row.status == OperationStatus.FAILED
        assert row.result is None
        assert ledger.costs[requests()[0].operation_ref] == 0.01

    asyncio.run(exercise())


def single_request():
    return ToolRequest(
        operation_ref=requests()[0].operation_ref,
        tool_name="research.search.tavily",
        tool_version="v0.1",
        arguments={"query": "synthetic public fact"},
    )


def test_forged_prepared_object_cannot_change_authorized_request():
    async def exercise():
        events = []
        ledger = Ledger(events)
        provider = Provider(events, "tavily")
        runtime = tool(ledger, provider, events)
        prepared = await runtime.prepare(single_request())
        forged = PreparedTool(
            prepared.request.model_copy(update={"tool_name": "research.search.evil"}),
            prepared.operation,
        )
        with pytest.raises((PortError, ValueError)):
            await runtime.dispatch(forged)
        assert provider.calls == 0

    asyncio.run(exercise())


def test_mutated_prepared_arguments_cannot_bypass_request_fingerprint():
    async def exercise():
        events = []
        ledger = Ledger(events)
        provider = Provider(events, "tavily")
        runtime = tool(ledger, provider, events)
        prepared = await runtime.prepare(single_request())
        prepared.request.arguments["query"] = "changed after reservation"
        with pytest.raises((PortError, ValueError)):
            await runtime.dispatch(prepared)
        assert provider.calls == 0

    asyncio.run(exercise())


def test_batch_cannot_mix_run_authorities_or_split_aggregate_budget():
    events = []
    ledger = Ledger(events)
    providers = [Provider(events, name) for name in ("tavily", "parallel")]
    tools = [tool(ledger, provider, events) for provider in providers]
    tools[1].agent_run_id = "different-run"
    with pytest.raises((PortError, ValueError)):
        asyncio.run(execute_tool_batch(tuple(zip(tools, requests(), strict=True))))
    assert [provider.calls for provider in providers] == [0, 0]
    assert ledger.rows == {}
