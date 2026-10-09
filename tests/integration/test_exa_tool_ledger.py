"""Concrete Exa adapter on real Runtime ledger; HTTP fixtures are unpaid."""

import json

import httpx
import pytest

from pib.adapters.exa.search import ExaSearch
from pib.core.errors import PortError
from pib.runtime.models import ResourceLimits
from pib.runtime.records import OperationStatus
from pib.tools.models import ToolRequest
from pib.tools.public_research import TOOL_VERSION
from tests.integration.test_research_runtime import client, prepared
from tests.integration.test_research_storage import DSN, run

pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


@pytest.mark.parametrize("status", [200, 503])
def test_exa_reserved_before_dispatch_and_replayed_or_left_ambiguous(status):
    async def exercise():
        values, ledger, versions = await prepared(
            ResourceLimits(max_tool_calls=2, max_cost_usd=0.007)
        )
        db, p, _, _, _, cmd, *_ = values
        calls = []

        async def respond(request):
            current = await ledger.get(p, cmd.runtime_run_ref)
            assert current.snapshot.usage.reserved_cost_usd == 0.007
            assert current.snapshot.usage.tool_calls == 1
            calls.append(request)
            return httpx.Response(
                status,
                stream=httpx.ByteStream(
                    json.dumps(
                        {
                            "results": [
                                {"url": "https://example.com/report", "title": "Fixture report"}
                            ],
                            "requestId": "fixture:receipt",
                        }
                    ).encode()
                ),
            )

        provider = ExaSearch("unpaid-fixture", transport=httpx.MockTransport(respond))
        tool = client(values, ledger, versions, provider, cost=0.007, timeout=5)
        request = ToolRequest(
            operation_ref="exa:one",
            tool_name="public_search",
            tool_version=TOOL_VERSION,
            arguments={"query": "fixture public report", "limit": 1},
        )
        if status == 200:
            first = await tool.execute(request)
            assert await tool.execute(request) == first
            current = await ledger.get(p, cmd.runtime_run_ref)
            assert current.snapshot.usage.cost_usd == 0.007
            assert current.snapshot.usage.reserved_cost_usd == 0
        else:
            with pytest.raises(PortError, match="TOOL_AMBIGUOUS"):
                await tool.execute(request)
            with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
                await tool.execute(request)
            current = await ledger.get(p, cmd.runtime_run_ref)
            assert current.snapshot.usage.cost_usd == 0
            assert current.snapshot.usage.reserved_cost_usd == 0.007
        assert len(calls) == 1
        with pytest.raises(PortError, match="COST_LIMIT"):
            await tool.execute(request.model_copy(update={"operation_ref": "exa:two"}))
        assert len(calls) == 1
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                    (cmd.runtime_run_ref, request.operation_ref),
                )
            ).fetchone()
            assert row["record"]["status"] == (
                OperationStatus.SUCCEEDED if status == 200 else OperationStatus.STARTED
            )

    run(exercise())
