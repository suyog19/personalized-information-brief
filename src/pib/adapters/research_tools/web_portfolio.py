"""Offline public-web wire adapters pinned to existing October 2026 Atlas evidence.

Brave: schemas/{web,news}-get.json and BRV-REST-{web-filtered,news}
(2026-10-10); Perplexity: schemas/search-openapi.json and PPL-REST-*
(2026-10-10); Firecrawl: schemas/v2-contracts.json and execution-20261012/
evidence/search-{basic,filter,news}-01. No vendor SDK or implicit retry.

Brave/Perplexity responses have no authoritative monetary usage. They require
an operator-pinned per-request tariff. Firecrawl requires an operator-pinned USD
per credit tariff and authoritative creditsUsed. None is supplied by default.
Brave metadata retention additionally needs an account-specific rights basis;
the Atlas account established no storage exception. A transport is TEST-only.
"""

import math
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
from pydantic import JsonValue

from pib.adapters.research_tools.portfolio import PortfolioSearchAdapter
from pib.tools.discovery import DiscoveryCapability
from pib.tools.models import ToolResponse
from pib.tools.research import (
    DiscoveryCandidate,
    DiscoveryRightsGrant,
    SearchRequest,
    SearchResult,
    SourceToolStatus,
)
from pib.tools.web_provider_options import (
    BraveNewsRequest,
    BraveWebRequest,
    FirecrawlRequest,
    PerplexityRequest,
)


class _PinnedTariffAdapter(PortfolioSearchAdapter):
    def capability(self) -> DiscoveryCapability | None:
        if (
            not self.tariff_ref
            or self.cost_per_unit_usd is None
            or not math.isfinite(self.cost_per_unit_usd)
            or self.cost_per_unit_usd < 0
            or self.cost_per_unit_usd > self.max_cost_usd
        ):
            return None
        return super().capability()

    def _cost(self, units: object = 1) -> float:
        if (
            not self.tariff_ref
            or self.cost_per_unit_usd is None
            or isinstance(units, bool)
            or not isinstance(units, (int, float))
            or not math.isfinite(units)
            or units < 0
        ):
            raise ValueError("Missing authoritative usage or pinned tariff")
        cost = units * self.cost_per_unit_usd
        if not math.isfinite(cost) or cost < 0:
            raise ValueError("Invalid tariff cost")
        return cost

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        """Successful request-priced responses settle against the admitted tariff."""
        return self._cost()

    @staticmethod
    def _response(
        rows: object,
        request: SearchRequest,
        cost: float,
        response_ref: object = None,
    ) -> ToolResponse:
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("Malformed discovery results")
        candidates = []
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Malformed discovery candidate")
            candidates.append(
                DiscoveryCandidate(
                    url=row["url"],
                    title=row.get("title"),
                    published_at=row.get("date", row.get("page_age")),
                )
            )
        if response_ref is not None and not isinstance(response_ref, str):
            raise ValueError("Malformed discovery response identity")
        return ToolResponse(
            content=SearchResult(
                status=SourceToolStatus.OK,
                reason="Discovery metadata only; original-source admission and inspection required",
                candidates=tuple(candidates[: request.max_results]),
            ).model_dump(mode="json"),
            cost_usd=cost,
            provider_response_ref=response_ref,
        )


class BraveWebDiscoveryAdapter(_PinnedTariffAdapter):
    capability_ref = "brave.web.v0.1"
    provider_ref = "brave"
    tool_name = "research.search.brave.web"
    argument_contract = "brave-web-query-v0.1"
    description = (
        "Brave web discovery with country, language, safe-search and freshness controls. "
        "Requires explicit account-specific metadata storage/display rights and pinned "
        "per-request tariff; Atlas account has no retention exception. No answers or acquisition."
    )
    request_model = BraveWebRequest
    http_method = "GET"

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        if not isinstance(request, BraveWebRequest):
            raise ValueError("Brave web request required")
        params: dict[str, JsonValue] = request.options.model_dump(mode="json", exclude_none=True)
        params.update(
            q=request.query,
            count=request.max_results,
            text_decorations=False,
            result_filter="web",
            summary=False,
        )
        return (
            "https://api.search.brave.com/res/v1/web/search",
            {"X-Subscription-Token": self.api_key or "", "Accept": "application/json"},
            params,
        )

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        return self._response(payload["web"]["results"], request, self._cost())


class BraveNewsDiscoveryAdapter(_PinnedTariffAdapter):
    capability_ref = "brave.news.v0.1"
    provider_ref = "brave"
    tool_name = "research.search.brave.news"
    argument_contract = "brave-news-query-v0.1"
    description = (
        "Brave news discovery with country, language and freshness controls. Requires "
        "account-specific metadata retention/display rights and pinned per-request tariff. "
        "No durable storage right was established by the Atlas account. No answers or acquisition."
    )
    request_model = BraveNewsRequest
    http_method = "GET"

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        if not isinstance(request, BraveNewsRequest):
            raise ValueError("Brave news request required")
        params: dict[str, JsonValue] = request.options.model_dump(mode="json", exclude_none=True)
        params.update(q=request.query, count=request.max_results, extra_snippets=False)
        return (
            "https://api.search.brave.com/res/v1/news/search",
            {"X-Subscription-Token": self.api_key or "", "Accept": "application/json"},
            params,
        )

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        return self._response(payload["results"], request, self._cost())


class PerplexitySearchDiscoveryAdapter(_PinnedTariffAdapter):
    capability_ref = "perplexity.search.v0.1"
    provider_ref = "perplexity"
    tool_name = "research.search.perplexity"
    argument_contract = "perplexity-query-v0.1"
    description = (
        "Standalone Search API web/fast modes; domain, recency, language, country, date "
        "and snippet-token bounds. Requires pinned per-request tariff; response contains "
        "no usage. No Sonar answers, people search, managed research or inferred context modes."
    )
    request_model = PerplexityRequest

    def __init__(
        self,
        api_key: str | None,
        grant: Callable[[], DiscoveryRightsGrant | None],
        *,
        max_cost_usd: float,
        tariff_ref: str | None = None,
        cost_per_unit_usd: float | None = None,
        fast_tariff_ref: str | None = None,
        fast_cost_per_unit_usd: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        live_authorization: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__(
            api_key,
            grant,
            max_cost_usd=max_cost_usd,
            tariff_ref=tariff_ref,
            cost_per_unit_usd=cost_per_unit_usd,
            transport=transport,
            clock=clock,
            live_authorization=live_authorization,
        )
        if fast_cost_per_unit_usd is not None and (
            not math.isfinite(fast_cost_per_unit_usd) or fast_cost_per_unit_usd < 0
        ):
            raise ValueError("Invalid Fast Search tariff")
        self.fast_tariff_ref = fast_tariff_ref
        self.fast_cost_per_unit_usd = fast_cost_per_unit_usd

    def _fast_admitted(self) -> bool:
        return (
            bool(self.fast_tariff_ref)
            and self.fast_cost_per_unit_usd is not None
            and (self.fast_cost_per_unit_usd <= self.max_cost_usd)
        )

    def capability(self) -> DiscoveryCapability | None:
        capability = super().capability()
        if capability is None:
            return None
        mode_admission = (
            " Web and Fast modes admitted; Fast has a separate pinned tariff."
            if self._fast_admitted()
            else " Currently web-only: Fast unavailable; separate tariff not admitted."
        )
        return capability.model_copy(
            update={"description": capability.description + mode_admission}
        )

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        options = arguments.get("options")
        if (
            isinstance(options, dict)
            and options.get("search_type") == "fast"
            and not self._fast_admitted()
        ):
            return self._result(SourceToolStatus.DENIED, "Fast Search tariff not admitted")
        return await super().discover(arguments)

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        if not isinstance(request, PerplexityRequest):
            raise ValueError("Perplexity search request required")
        if request.options.search_type == "fast":
            if not self.fast_tariff_ref or self.fast_cost_per_unit_usd is None:
                raise ValueError("Fast Search tariff not admitted")
            return self.fast_cost_per_unit_usd
        return self._cost()

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        if not isinstance(request, PerplexityRequest):
            raise ValueError("Perplexity search request required")
        body: dict[str, JsonValue] = request.options.model_dump(mode="json", exclude_none=True)
        for key in ("search_domain_filter", "search_language_filter"):
            if not body[key]:
                del body[key]
        body.update(query=request.query, max_results=request.max_results)
        return (
            "https://api.perplexity.ai/search",
            {"Authorization": f"Bearer {self.api_key or ''}"},
            body,
        )

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        return self._response(
            payload["results"], request, self.usage_cost(payload, request), payload["id"]
        )


class FirecrawlSearchDiscoveryAdapter(_PinnedTariffAdapter):
    capability_ref = "firecrawl.search.v0.1"
    provider_ref = "firecrawl"
    tool_name = "research.search.firecrawl"
    argument_contract = "firecrawl-query-v0.1"
    description = (
        "Firecrawl v2 search discovery of web/news locators with domain, category, "
        "location, country and time filters. Requires creditsUsed and pinned USD/credit. "
        "Search candidates are not source evidence. Acquisition/scrape, crawl, extraction, "
        "images, enterprise options and managed agents are separate and excluded."
    )
    request_model = FirecrawlRequest

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        credits = payload["creditsUsed"]
        if (
            payload.get("success") is not True
            or isinstance(credits, bool)
            or not isinstance(credits, int)
        ):
            raise ValueError("Missing authoritative completed Firecrawl credit usage")
        return self._cost(credits)

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        if not isinstance(request, FirecrawlRequest):
            raise ValueError("Firecrawl discovery request required")
        options = request.options
        body: dict[str, JsonValue] = {
            "query": request.query,
            "limit": request.max_results,
            "sources": list(options.sources),
            "safe": options.safe,
            "domainTools": False,
            "highlights": False,
        }
        for name in ("tbs", "location", "country"):
            value = getattr(options, name)
            if value is not None:
                body[name] = value
        if options.include_domains:
            body["includeDomains"] = list(options.include_domains)
        if options.exclude_domains:
            body["excludeDomains"] = list(options.exclude_domains)
        if options.categories:
            body["categories"] = [{"type": category} for category in options.categories]
        return (
            "https://api.firecrawl.dev/v2/search",
            {"Authorization": f"Bearer {self.api_key or ''}"},
            body,
        )

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        if not isinstance(request, FirecrawlRequest) or payload.get("success") is not True:
            raise ValueError("Firecrawl search did not return a successful result")
        rows: list[Any] = []
        for source in request.options.sources:
            source_rows = payload["data"].get(source, [])
            if not isinstance(source_rows, list):
                raise ValueError("Malformed Firecrawl source results")
            rows.extend(source_rows)
        return self._response(rows, request, self.usage_cost(payload, request), payload.get("id"))
