"""RES-02 real PostgreSQL operation authority with offline provider transports."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.research_tools.http import SourceDenied
from pib.agents.research.discovery import discovery_request
from pib.core.errors import PortError
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from pib.runtime.records import OperationStatus
from pib.tools.discovery import EXA_CAPABILITY
from tests.integration.test_research_runtime import Policy, Telemetry, client, prepared
from tests.integration.test_research_storage import DSN, run
from tests.unit.test_discovery_reuse import decision, provider_fixture
from tests.unit.test_research_source_tools import NOW

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PIB_TEST_POSTGRES_DSN required")


def test_registry_postgres_replay_changed_arguments_and_revoked_rights():
    async def exercise():
        values, ledger, versions = await prepared()
        provider, registry, calls, state = provider_fixture()
        request = discovery_request(decision(), provider.discovery_catalog(), "registry:stable")
        tool = client(values, ledger, versions, provider, cost=0, timeout=3)
        tool.revalidate = provider.revalidate
        first = await tool.execute(request)
        restarted = client(
            values,
            PostgresRuntimeRepository(values[0], versions),
            versions,
            provider,
            cost=0,
            timeout=3,
        )
        restarted.revalidate = provider.revalidate
        assert await restarted.execute(request) == first
        assert len(registry.calls) == 1 and not calls
        with pytest.raises(PortError):
            await restarted.execute(
                request.model_copy(
                    update={
                        "arguments": {**request.arguments, "query": "changed"},
                    }
                )
            )
        state["rights"] = state["rights"].model_copy(update={"expires_at": NOW - timedelta(days=1)})
        with pytest.raises(SourceDenied):
            await restarted.execute(request)
        assert len(registry.calls) == 1
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.tool_calls == 1 and usage.cost_usd == 0

    run(exercise())


@pytest.mark.parametrize("failure", ["iam", "limit", "budget"])
def test_registry_postgres_admission_prevents_adapter_dispatch(failure):
    async def exercise():
        limits = (
            ResourceLimits(max_tool_calls=1, max_cost_usd=0.001)
            if failure == "budget"
            else (ResourceLimits(max_tool_calls=1))
        )
        values, ledger, versions = await prepared(limits)
        provider, registry, calls, _ = provider_fixture()
        if failure == "limit":
            first = discovery_request(decision(), provider.discovery_catalog(), "first")
            await client(values, ledger, versions, provider, cost=0, timeout=3).execute(first)
        request = discovery_request(
            decision(EXA_CAPABILITY) if failure == "budget" else decision(),
            provider.discovery_catalog(),
            "blocked",
        )
        with pytest.raises(PortError):
            await client(
                values,
                ledger,
                versions,
                provider,
                policy=Policy(denied="pii.runtime.recover") if failure == "iam" else None,
                cost=0.007 if failure == "budget" else 0,
                timeout=3,
            ).execute(request)
        assert len(registry.calls) == (1 if failure == "limit" else 0) and not calls

    run(exercise())


def test_ambiguous_exa_retains_paid_exposure_and_prevents_registry_fallback():
    async def exercise():
        values, ledger, versions = await prepared()
        provider, registry, calls, _ = provider_fixture(exa_status=503)
        request = discovery_request(
            decision(EXA_CAPABILITY), provider.discovery_catalog(), "uncertain"
        )
        with pytest.raises(PortError, match="TOOL_AMBIGUOUS"):
            await client(values, ledger, versions, provider, cost=0.007, timeout=3).execute(request)
        # Reconstruct the repository: the financial/dispatch fence is persisted.
        restarted = PostgresRuntimeRepository(values[0], versions)
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await client(values, restarted, versions, provider, cost=0.007, timeout=3).execute(
                request
            )
        # The generic operation ledger fences identity replay; the existing Runtime
        # lifecycle halts the entire research run, preventing a new fallback action.
        retry = client(values, restarted, versions, provider, cost=0.007, timeout=3)
        execution = SimpleNamespace(
            step_identity=lambda _: "uncertain-step",
            step=AsyncMock(),
        )

        async def retry_step(record):
            return await retry.execute(request)

        execution.step.side_effect = retry_step
        service = RuntimeService(
            repository=restarted, execution=execution, authorization=Policy(), telemetry=Telemetry()
        )
        assert (await service.advance(values[5].runtime_run_ref))["status"] == "FAILED"
        assert (await service.advance(values[5].runtime_run_ref))["status"] == "FAILED"
        assert execution.step.await_count == 1
        alternate = discovery_request(decision(), provider.discovery_catalog(), "alternate")
        with pytest.raises(PortError):
            await client(values, restarted, versions, provider, cost=0, timeout=3).execute(
                alternate
            )
        assert len(calls) == 1 and not registry.calls
        record = await restarted.get(values[1], values[5].runtime_run_ref)
        assert record.snapshot.usage.reserved_cost_usd == pytest.approx(0.007)
        async with values[0].transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                    (values[5].runtime_run_ref, "uncertain"),
                )
            ).fetchone()
        assert row["record"]["status"] == OperationStatus.STARTED

    run(exercise())
