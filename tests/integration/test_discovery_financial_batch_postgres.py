"""Real PostgreSQL ledger witnesses for bounded offline discovery batches."""

import pytest

from pib.core.errors import ErrorCategory, PortError
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail
from pib.runtime.records import OperationStatus
from pib.runtime.tool_batch import execute_tool_batch
from pib.tools.models import ToolRequest
from tests.integration.test_research_runtime import Provider, client, prepared
from tests.integration.test_research_storage import DSN, run

pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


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


async def rows(values, ledger):
    return tuple(
        [
            await ledger.operation(values[1], values[5].runtime_run_ref, req.operation_ref)
            for req in requests()
        ]
    )


def test_aggregate_reservation_rejects_all_dispatches_and_releases_known_aborted_member():
    async def exercise():
        values, ledger, versions = await prepared(ResourceLimits(max_cost_usd=0.025))
        providers = (Provider(), Provider())
        tools = tuple(client(values, ledger, versions, p, timeout=1) for p in providers)
        with pytest.raises(PortError, match="COST_LIMIT"):
            await execute_tool_batch(tuple(zip(tools, requests(), strict=True)))
        assert [p.calls for p in providers] == [0, 0]
        first, second = await rows(values, ledger)
        assert first.status == OperationStatus.FAILED
        assert first.error_code == "TOOL_BATCH_NOT_DISPATCHED"
        assert first.usage["cost_usd"] == 0
        assert second is None
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.cost_usd == 0 and usage.reserved_cost_usd == 0

    run(exercise())


def test_ambiguous_provider_retains_exposure_and_blocks_different_provider_identity():
    async def exercise():
        values, ledger, versions = await prepared()
        providers = (Provider("ambiguous"), Provider())
        tools = tuple(client(values, ledger, versions, p, timeout=1) for p in providers)
        outcomes = await execute_tool_batch(tuple(zip(tools, requests(), strict=True)))
        assert isinstance(outcomes[0], PortError)
        assert not isinstance(outcomes[1], BaseException)
        first, second = await rows(values, ledger)
        assert first.status == OperationStatus.STARTED
        assert second.status == OperationStatus.SUCCEEDED
        assert second.usage["cost_usd"] == pytest.approx(0.01)
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.cost_usd == pytest.approx(0.01)
        assert usage.reserved_cost_usd == pytest.approx(0.02)
        third = Provider()
        with pytest.raises(PortError, match="UNRESOLVED_EXTERNAL_OPERATION"):
            await client(values, ledger, versions, third).execute(
                ToolRequest(
                    operation_ref="tool:firecrawl:fallback",
                    tool_name="research.search.firecrawl",
                    tool_version="v0.1",
                    arguments={"query": "synthetic alternate provider"},
                )
            )
        assert third.calls == 0

    run(exercise())


def test_fixed_batch_member_set_cannot_expand_after_reservation():
    async def exercise():
        values, ledger, versions = await prepared()
        first_provider, other_provider = Provider(), Provider()
        first_tool = client(values, ledger, versions, first_provider)
        await first_tool.prepare(requests()[0])
        changed = ToolRequest(
            operation_ref="tool:batch:third",
            tool_name="research.search.firecrawl",
            tool_version="v0.1",
            arguments={"query": "synthetic"},
            batch_ref="batch:synthetic",
            batch_operation_refs=(requests()[0].operation_ref, "tool:batch:third"),
        )
        with pytest.raises(PortError, match="UNRESOLVED_EXTERNAL_OPERATION|TOOL_BATCH_CONFLICT"):
            await client(values, ledger, versions, other_provider).prepare(changed)
        assert first_provider.calls == other_provider.calls == 0

    run(exercise())


def test_revoked_completed_member_keeps_known_failed_charge_and_sibling_success():
    async def reject(request, response):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_RIGHTS_REVOKED")

    async def exercise():
        values, ledger, versions = await prepared()
        providers = (Provider(), Provider())
        tools = tuple(client(values, ledger, versions, p, timeout=1) for p in providers)
        tools[0].revalidate = reject
        outcomes = await execute_tool_batch(tuple(zip(tools, requests(), strict=True)))
        assert isinstance(outcomes[0], PortError)
        assert outcomes[0].error.code == "TOOL_RESPONSE_REVOKED"
        first, second = await rows(values, ledger)
        assert first.status == OperationStatus.FAILED and first.result is None
        assert first.usage["cost_usd"] == pytest.approx(0.01)
        assert second.status == OperationStatus.SUCCEEDED
        assert second.usage["cost_usd"] == pytest.approx(0.01)
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.cost_usd == pytest.approx(0.02) and usage.reserved_cost_usd == 0

    run(exercise())


def test_successful_replay_with_revoked_release_does_not_erase_original_charge_or_redispatch():
    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider()
        runtime = client(values, ledger, versions, provider, timeout=1)
        await runtime.execute(
            ToolRequest(
                operation_ref=requests()[0].operation_ref,
                tool_name="research.search.tavily",
                tool_version="v0.1",
                arguments={"query": "fixture"},
            )
        )

        async def reject(request, response):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_RIGHTS_REVOKED")

        runtime.revalidate = reject
        with pytest.raises(PortError, match="SYNTHETIC_RIGHTS_REVOKED"):
            await runtime.execute(
                ToolRequest(
                    operation_ref=requests()[0].operation_ref,
                    tool_name="research.search.tavily",
                    tool_version="v0.1",
                    arguments={"query": "fixture"},
                )
            )
        first = (await rows(values, ledger))[0]
        assert first.status == OperationStatus.SUCCEEDED
        assert first.usage["cost_usd"] == pytest.approx(0.01)
        assert provider.calls == 1

    run(exercise())


def test_incomplete_batch_waits_until_every_member_is_admitted_before_first_dispatch():
    async def exercise():
        values, ledger, versions = await prepared()
        first_provider, second_provider = Provider("ambiguous"), Provider()
        first_tool = client(values, ledger, versions, first_provider)
        with pytest.raises(PortError, match="TOOL_AMBIGUOUS|TOOL_BATCH"):
            await first_tool.execute(requests()[0])
        assert first_provider.calls == 0
        # The first operation is retained as admitted but never dispatched. Adding
        # its fixed missing member completes admission before the first actual I/O.
        await client(values, ledger, versions, second_provider).execute(requests()[1])
        assert second_provider.calls == 1
        first, second = await rows(values, ledger)
        assert first.status == OperationStatus.STARTED
        assert second.status == OperationStatus.SUCCEEDED
        assert first.attribution["dispatch_started"] is True

    run(exercise())


def test_incomplete_batch_cannot_dispatch_before_every_member_is_reserved():
    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider()
        runtime = client(values, ledger, versions, provider)
        with pytest.raises(PortError, match="TOOL_BATCH"):
            await runtime.execute(requests()[0])
        assert provider.calls == 0

    run(exercise())


def test_known_tariff_overrun_is_retained_and_freezes_cross_provider_fallback():
    async def exercise():
        values, ledger, versions = await prepared()
        first, fallback = Provider(), Provider()
        request = ToolRequest(
            operation_ref="tool:overrun",
            tool_name="research.search.tavily",
            tool_version="v0.1",
            arguments={"query": "fixture"},
        )
        with pytest.raises(PortError, match="TOOL_TARIFF_EXCEEDED"):
            await client(values, ledger, versions, first, cost=0.005).execute(request)
        row = await ledger.operation(values[1], values[5].runtime_run_ref, request.operation_ref)
        assert row.status == OperationStatus.FAILED and row.result is None
        assert row.usage["cost_usd"] == pytest.approx(0.01)
        with pytest.raises(PortError, match="TOOL_TARIFF_FROZEN"):
            await client(values, ledger, versions, fallback).execute(
                ToolRequest(
                    operation_ref="tool:fallback",
                    tool_name="research.search.parallel",
                    tool_version="v0.1",
                    arguments={"query": "fixture"},
                )
            )
        assert first.calls == 1 and fallback.calls == 0
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.cost_usd == pytest.approx(0.01) and usage.reserved_cost_usd == 0

    run(exercise())


def test_completed_batch_retains_durable_dispatch_markers_and_independent_receipts():
    async def exercise():
        values, ledger, versions = await prepared()
        providers = (Provider(), Provider())
        tools = tuple(client(values, ledger, versions, p, timeout=1) for p in providers)
        outcomes = await execute_tool_batch(tuple(zip(tools, requests(), strict=True)))
        assert all(not isinstance(outcome, BaseException) for outcome in outcomes)
        records = await rows(values, ledger)
        assert all(row.attribution.get("dispatch_started") is True for row in records)
        assert all(row.usage["cost_usd"] == pytest.approx(0.01) for row in records)

    run(exercise())


def test_cross_tenant_same_user_cannot_admit_another_provider_operation():
    async def exercise():
        values, ledger, versions = await prepared()
        principal = values[1]
        foreign = principal.model_copy(update={"tenant_id": "different-synthetic-tenant"})
        foreign_values = (values[0], foreign, *values[2:])
        provider = Provider()
        request = ToolRequest(
            operation_ref="tool:foreign:provider",
            tool_name="research.search.brave.news",
            tool_version="v0.1",
            arguments={"query": "public information"},
        )
        with pytest.raises(PortError):
            await client(foreign_values, ledger, versions, provider, timeout=1).execute(request)
        assert provider.calls == 0
        assert (
            await ledger.operation(principal, values[5].runtime_run_ref, request.operation_ref)
            is None
        )
        usage = (await ledger.get(principal, values[5].runtime_run_ref)).snapshot.usage
        assert usage.tool_calls == 0 and usage.reserved_cost_usd == 0

    run(exercise())
