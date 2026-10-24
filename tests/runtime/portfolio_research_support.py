"""Unpaid portfolio TEST composition over the existing research/Dapr fixture.

Scripted choices are deterministic coordination evidence, not model intelligence.
The existing original-source and independent reviewer fixtures remain unchanged.
"""

import asyncio
import json
import os
import sys
import time
from contextvars import ContextVar
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).parent))
import integrated_research_support as base  # noqa: E402

from pib.adapters.research_tools.http import (  # noqa: E402
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
)
from pib.adapters.research_tools.tavily_parallel import (  # noqa: E402
    ParallelSearchAdapter,
    TavilySearchAdapter,
)
from pib.adapters.research_tools.web_portfolio import (  # noqa: E402
    BraveNewsDiscoveryAdapter,
    BraveWebDiscoveryAdapter,
    FirecrawlSearchDiscoveryAdapter,
    PerplexitySearchDiscoveryAdapter,
)
from pib.agents.research.models import ResearchDecision  # noqa: E402
from pib.model.models import ModelResponse, ModelUsage  # noqa: E402
from pib.tools.models import ToolPolicy  # noqa: E402
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant  # noqa: E402


class PortfolioModel(base.ResearchModel):
    def __init__(self, database, mode):
        self.portfolio_case = os.environ["PIB_TEST_PORTFOLIO_CASE"]
        super().__init__(
            database, "inconclusive" if self.portfolio_case == "no-results" else "supported"
        )

    async def generate(self, request, output_type):
        if output_type is not ResearchDecision:
            return await super().generate(request, output_type)
        value = json.loads(request.input_json)
        offered = {item["capability_ref"] for item in value["discovery_capabilities"]}
        assert {
            "exa.metadata.v0.1",
            "tavily.search.v0.1",
            "parallel.search.v0.1",
            "brave.web.v0.1",
            "brave.news.v0.1",
            "perplexity.search.v0.1",
            "firecrawl.search.v0.1",
        } <= offered
        searches = [item for item in value["history"] if item["action"] == "search"]
        tavily = {
            "query": "synthetic current measurement announcement",
            "discovery_capability_ref": "tavily.search.v0.1",
            "provider_options": {"tavily": {"topic": "news", "search_depth": "basic"}},
        }
        if not value["history"] and self.portfolio_case == "bounded-parallel":
            output = {
                "action": "search_parallel",
                "skill": "discovery",
                "summary": "Bound two admitted operations for news and publisher coverage",
                "discovery_choices": [
                    tavily,
                    {
                        "query": "synthetic measurement publisher news",
                        "discovery_capability_ref": "brave.news.v0.1",
                        "provider_options": {"brave_news": {"freshness": "pw"}},
                    },
                ],
            }
        elif not value["history"]:
            output = {
                "action": "search",
                "skill": "discovery",
                "summary": "Use news-topic discovery rather than universal provider fan-out",
                **tavily,
            }
        elif (
            self.portfolio_case in {"sequential-complement", "settled-fallback"}
            and len(searches) == 1
        ):
            if self.portfolio_case == "settled-fallback":
                assert searches[0]["tool_status"] == "UNAVAILABLE"
                assert not value["observations"]
            output = {
                "action": "search",
                "skill": "discovery",
                "summary": "Use objective-driven context after settled failure or news coverage",
                "query": "synthetic measurement technical context",
                "discovery_capability_ref": "parallel.search.v0.1",
                "provider_options": {
                    "parallel": {
                        "objective": "Locate original measurement methodology and limits",
                        "mode": "fast",
                    }
                },
            }
        elif self.portfolio_case == "no-results":
            assert not value["candidates"] and not value["observations"]
            output = {
                "action": "finish",
                "skill": "synthesis",
                "summary": "Empty permitted discovery cannot establish the required measurement",
            }
        elif not value["observations"]:
            assert value["candidates"]
            output = {
                "action": "inspect",
                "skill": "inspection",
                "summary": "Current factual support requires original-source inspection",
                "url": "https://source.example/measurement",
            }
        else:
            output = {
                "action": "finish",
                "skill": "synthesis",
                "summary": "Current inspection establishes the narrow fixture requirement",
            }
        await base.count_call(
            self.database, output_type.__name__, request.operation_ref, value["run_ref"]
        )
        return ModelResponse(
            output=output_type.model_validate(output).model_dump(mode="json"),
            provider="test",
            model="test",
            provider_response_ref="scripted:" + request.operation_ref,
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
        )


class OriginalAdmission(PublicSourceInspector):
    def __init__(self):
        # Exercise the current per-operation admission interface without fetching.
        # Admin defaults remain OFF; only this synthetic original-source grant applies.
        grant = SourceRightsGrant(
            rights_ref="synthetic-source",
            host="source.example",
            expires_at=datetime.now(UTC) + timedelta(days=1),
            retention_until=datetime.now(UTC) + timedelta(days=1),
            allow_fetch=True,
            allow_retain=True,
            allow_display=True,
            acquisition_origin="CONTROLLED_FIXTURE",
        )
        super().__init__(lambda: (grant,))


WIRE_OPERATION: ContextVar[str] = ContextVar("portfolio_wire_operation")


class PortfolioTools(base.RightsTools):
    def __init__(self, database, sessions, mode):
        super().__init__(database, sessions, "supported")
        self.portfolio_case = os.environ["PIB_TEST_PORTFOLIO_CASE"]
        grant = DiscoveryRightsGrant(
            rights_ref="synthetic-discovery",
            expires_at=datetime.now(UTC) + timedelta(days=1),
            retention_until=datetime.now(UTC) + timedelta(days=1),
            allow_query_submission=True,
            allow_metadata_retention=True,
            allow_metadata_display=True,
        )
        locator = {"url": "https://source.example/measurement", "title": "Controlled measurement"}

        async def wire(request):
            host = request.url.host
            tool = {
                "api.exa.ai": "research.search",
                "api.tavily.com": "research.search.tavily",
                "api.parallel.ai": "research.search.parallel",
                "api.search.brave.com": "research.search.brave.news"
                if "/news/" in request.url.path
                else "research.search.brave.web",
                "api.perplexity.ai": "research.search.perplexity",
                "api.firecrawl.dev": "research.search.firecrawl",
            }[host]
            await base.count_call(self.database, "portfolio:" + tool, WIRE_OPERATION.get(), "tool")
            if host == "api.exa.ai":
                payload = {"results": [locator], "costDollars": {"total": 0.007}}
            elif host == "api.tavily.com":
                body = json.loads(request.content)
                assert body["topic"] == "news" and body["include_answer"] is False
                payload = {
                    "request_id": "test-tavily",
                    "usage": {"credits": 1},
                    "results": [locator],
                }
                if self.portfolio_case == "settled-fallback":
                    payload["results"] = [{"url": "malformed-candidate"}]
                elif self.portfolio_case == "ambiguous-stop":
                    del payload["usage"]
                elif self.portfolio_case == "no-results":
                    payload["results"] = []
            elif host == "api.parallel.ai":
                body = json.loads(request.content)
                assert body["objective"] == "Locate original measurement methodology and limits"
                payload = {
                    "search_id": "test-parallel",
                    "usage": [{"name": "sku_search", "count": 1}],
                    "results": [
                        locator,
                        {"url": "https://source.example/context", "title": "Context"},
                    ],
                }
            elif host == "api.search.brave.com":
                assert request.url.params["freshness"] == "pw"
                payload = {"results": [locator]}
            elif host == "api.perplexity.ai":
                payload = {"id": "test-perplexity", "results": [locator]}
            elif host == "api.firecrawl.dev":
                payload = {"success": True, "creditsUsed": 2, "data": {"web": [locator]}}
            else:
                raise AssertionError("Unregistered mock provider host")
            return httpx.Response(200, json=payload)

        transport = httpx.MockTransport(wire)
        exa = ExaSearchAdapter("test-noncredential", lambda: grant, transport=transport)
        additional = tuple(
            adapter(
                "test-noncredential",
                lambda: grant,
                max_cost_usd=0.08,
                tariff_ref="test-pinned-tariff",
                cost_per_unit_usd=0.001,
                transport=transport,
            )
            for adapter in (
                TavilySearchAdapter,
                ParallelSearchAdapter,
                BraveWebDiscoveryAdapter,
                BraveNewsDiscoveryAdapter,
                PerplexitySearchDiscoveryAdapter,
                FirecrawlSearchDiscoveryAdapter,
            )
        )
        self.router = ResearchToolProvider(
            exa, OriginalAdmission(), additional_discovery=additional
        )

    def discovery_catalog(self):
        return self.router.discovery_catalog()

    def policy(self, tool_name):
        capability = next((c for c in self.discovery_catalog() if c.tool_name == tool_name), None)
        return ToolPolicy(
            max_cost_usd=capability.max_cost_usd if capability else 0, timeout_seconds=20
        )

    async def execute(self, request):
        if request.tool_name == "research.inspect":
            await base.count_call(self.database, "portfolio:inspect", request.operation_ref, "tool")
            return await super().execute(request)
        token = WIRE_OPERATION.set(request.operation_ref)
        try:
            return await self.router.execute(request)
        finally:
            WIRE_OPERATION.reset(token)

    async def revalidate(self, request, response):
        if request.tool_name != "research.inspect":
            await self.router.revalidate(request, response)


def application(dsn, mode="supported", *, dapr_host=None):
    if os.environ["PIB_TEST_PORTFOLIO_CASE"] == "no-results":
        mode = "inconclusive"
    with (
        patch.object(base, "ResearchModel", PortfolioModel),
        patch.object(base, "RightsTools", PortfolioTools),
    ):
        return base.application(dsn, mode, dapr_host=dapr_host)


def main():
    app, _, _ = application(os.environ["PIB_TEST_POSTGRES_DSN"])
    app.runtime.start_worker()
    Path(os.environ["PIB_TEST_WORKER_READY"]).write_text("ready", encoding="utf-8")
    while True:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(app.runtime.reconcile())
        time.sleep(0.2)


if __name__ == "__main__":
    main()
