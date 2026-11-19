"""Unpaid discovery/model accounting and retained-demo configuration controls."""

import asyncio
import json
from datetime import UTC, datetime

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.bootstrap.demo_setup import DemoSettings
from pib.bootstrap.research import ResearchConfiguration
from pib.core.errors import PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint
from pib.tools.models import ToolRequest, ToolResponse


def fixture(tmp_path, *, maximum=1, calls=4):
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_usd": maximum,
                "max_calls": calls,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )

    class Provider:
        async def generate(self, request, output_type):
            return ModelResponse(
                output={"decision": "PERMIT", "minimized_excerpt": ""},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0.002),
            )

    return LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010)


def request(operation="search:1"):
    return ToolRequest(
        operation_ref=operation,
        tool_name="research.search",
        tool_version="v0.1",
        arguments={"query": "Private query that must not enter accounting"},
    )


def test_search_and_model_use_one_allowance_and_preserve_content_free_history(tmp_path):
    budget = fixture(tmp_path)

    async def dispatch():
        stored = json.loads(budget.path.read_text())["calls"][-1]
        assert stored["status"] == "STARTED" and stored["charged_usd"] == 0.007
        return ToolResponse(content={"candidates": []}, cost_usd=0.005)

    async def exercise():
        await budget.execute_discovery(request(), 0.007, dispatch)
        await budget.generate(
            ModelRequest(
                operation_ref="model:1",
                instructions="fixture",
                input_json="{}",
                prompt_version="fixture",
                output_schema_version="fixture",
                max_output_tokens=10,
            ),
            PrivacyDecision,
        )

    asyncio.run(exercise())
    d = json.loads(budget.path.read_text())
    assert len(d["calls"]) == 2
    assert sum(c["charged_usd"] for c in d["calls"]) == 0.007
    assert d["calls"][0]["kind"] == "DISCOVERY"
    assert d["calls"][0]["input_tokens"] == d["calls"][0]["output_tokens"] == 0
    assert "Private query" not in budget.path.read_text()
    assert d["max_calls"] == 4 and d["max_usd"] == 1


@pytest.mark.parametrize("defect", ["money", "slots", "unknown", "duplicate"])
def test_no_dispatch_or_ledger_change_when_original_allowance_denies(tmp_path, defect):
    budget = fixture(tmp_path, maximum=0.006 if defect == "money" else 1)
    d = json.loads(budget.path.read_text())
    if defect in {"slots", "unknown", "duplicate"}:
        d["calls"] = [
            {
                "operation_hash": fingerprint(request().operation_ref)
                if defect == "duplicate"
                else "old",
                "status": "AMBIGUOUS_OR_FAILED" if defect == "unknown" else "COMPLETED",
                "charged_usd": 0.001,
                "input_tokens": 1,
                "output_tokens": 1,
            }
        ]
    if defect == "slots":
        d["max_calls"] = 1
    budget.path.write_text(json.dumps(d))
    before = budget.path.read_bytes()

    async def dispatch():
        pytest.fail("denied reservation must not dispatch")

    with pytest.raises(PortError):
        asyncio.run(budget.execute_discovery(request(), 0.007, dispatch))
    assert budget.path.read_bytes() == before


@pytest.mark.parametrize("failure", ["exception", "overrun", "cancel"])
def test_uncertain_search_holds_exposure_and_stops_fresh_work_after_restart(tmp_path, failure):
    budget = fixture(tmp_path)

    async def dispatch():
        if failure == "exception":
            raise RuntimeError("synthetic transport uncertainty")
        if failure == "cancel":
            raise asyncio.CancelledError()
        return ToolResponse(content={}, cost_usd=0.009)

    if failure == "overrun":
        asyncio.run(budget.execute_discovery(request(), 0.007, dispatch))
    else:
        with pytest.raises(RuntimeError if failure == "exception" else asyncio.CancelledError):
            asyncio.run(budget.execute_discovery(request(), 0.007, dispatch))
    entry = json.loads(budget.path.read_text())["calls"][0]
    assert entry["status"] == "AMBIGUOUS_OR_FAILED"
    assert entry["charged_usd"] == (0.009 if failure == "overrun" else 0.007)
    restarted = LocalAcceptanceBudget(
        budget.provider, budget.path, budget.input_price, budget.output_price
    )
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        asyncio.run(restarted.execute_discovery(request("fresh"), 0.007, dispatch))


def test_two_adapter_instances_cannot_overspend_shared_slot(tmp_path):
    first = fixture(tmp_path, calls=1)
    second = LocalAcceptanceBudget(
        first.provider, first.path, first.input_price, first.output_price
    )
    called = []

    async def dispatch():
        called.append(1)
        await asyncio.sleep(0.02)
        return ToolResponse(content={}, cost_usd=0.005)

    async def exercise():
        results = await asyncio.gather(
            first.execute_discovery(request("one"), 0.007, dispatch),
            second.execute_discovery(request("two"), 0.007, dispatch),
            return_exceptions=True,
        )
        assert sum(isinstance(r, PortError) for r in results) == 1

    asyncio.run(exercise())
    assert len(called) == 1 and len(json.loads(first.path.read_text())["calls"]) == 1


def test_opted_in_configuration_preserves_programme_and_persists_without_renewal():
    legacy = DemoSettings(installation="a" * 32, created_at=datetime.now(UTC))
    enabled = legacy.model_copy(update={"web_discovery": "shared-exa-v1"})
    restored = DemoSettings.model_validate_json(enabled.model_dump_json())
    before, after = legacy.configuration(), restored.configuration()
    assert before.discovery_mode == "DISABLED"
    assert after.discovery_mode == "EXA_METADATA" and after.discovery_admitted()
    assert before.program == after.program and before.source_policy == after.source_policy
    assert before.token_capacity == after.token_capacity
    assert after.discovery_rights.expires_at == before.program.expires_at
    assert after.shared_discovery.allowance_ref == before.program.approval_ref
    assert after.discovery_rights.rights_ref != before.program.provider_rights_ref
    assert restored.configuration() == after
    body = after.model_dump(mode="json")
    body["shared_discovery"]["program_fingerprint"] = "b" * 64
    with pytest.raises(ValueError, match="unchanged Development"):
        ResearchConfiguration.model_validate(body)


def test_actual_exa_adapter_charges_shared_ledger_through_authorized_tools(tmp_path):
    import httpx

    from pib.adapters.research_tools.http import create_research_tool_provider
    from pib.bootstrap.research import AuthorizedResearchTools

    cfg = DemoSettings(
        installation="a" * 32, created_at=datetime.now(UTC), web_discovery="shared-exa-v1"
    ).configuration()
    config_path = tmp_path / "research.json"
    config_path.write_text(cfg.model_dump_json())
    budget = fixture(tmp_path)
    sent = []

    def transport(req):
        sent.append(json.loads(req.content))
        assert req.url == "https://api.exa.ai/search"
        return httpx.Response(
            200,
            json={
                "requestId": "synthetic:exa",
                "costDollars": {"total": 0.005},
                "results": [{"url": "https://example.org/original", "title": "Synthetic metadata"}],
            },
        )

    provider = create_research_tool_provider(
        api_key="synthetic-not-a-real-key",
        discovery_grant=lambda: cfg.discovery_rights,
        source_grants=lambda: (),
    )
    provider.search.transport = httpx.MockTransport(transport)
    tools = AuthorizedResearchTools(
        provider, None, config_path, cfg, shared_discovery_budget=budget
    )

    async def exercise():
        result = await tools.execute(request())
        assert result.cost_usd == 0.005 and result.provider_response_ref == "synthetic:exa"
        assert result.content["status"] == "OK"
        assert len(result.content["candidates"]) == 1

    asyncio.run(exercise())
    assert sent == [{"query": request().arguments["query"], "type": "auto", "numResults": 5}]
    assert json.loads(budget.path.read_text())["calls"][0]["charged_usd"] == 0.005
