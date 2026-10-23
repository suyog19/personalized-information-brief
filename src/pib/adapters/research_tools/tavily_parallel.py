"""Offline-ready REST discovery adapters; no answer/excerpt bytes become evidence.

Contracts: Atlas tavily/campaign/consolidated-20261010-v1 and parallel/evidence/
PAR-EXEC-* with parallel/plan.json. Prices are pinned PAYGO equivalents, not a
claim of account entitlement. Platform admission and live enablement remain separate.
"""

from typing import Any

from pydantic import JsonValue

from pib.adapters.research_tools.portfolio import PortfolioSearchAdapter
from pib.tools.models import ToolResponse
from pib.tools.research import (
    DiscoveryCandidate,
    SearchRequest,
    SearchResult,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)
from pib.tools.tavily_parallel import ParallelSearchRequest, TavilySearchRequest


def _integer(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise ToolDispatchAmbiguous("Missing or malformed authoritative provider usage")
    return value


def _receipt(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ToolDispatchAmbiguous("Missing or malformed provider receipt")
    return value


def _candidates(payload: dict[str, Any], request: SearchRequest) -> tuple[DiscoveryCandidate, ...]:
    rows = payload.get("results")
    if not isinstance(rows, list) or len(rows) > request.max_results:
        raise ToolDispatchAmbiguous("Malformed or unbounded provider results")
    candidates = []
    for row in rows:
        if not isinstance(row, dict):
            raise ToolDispatchAmbiguous("Malformed provider candidate")
        candidates.append(
            DiscoveryCandidate(
                url=row["url"],
                title=row.get("title"),
                published_at=row.get("published_date", row.get("publish_date")),
            )
        )
    return tuple(candidates)


def _result(payload: dict[str, Any], request: SearchRequest, cost: float, ref: str) -> ToolResponse:
    result = SearchResult(
        status=SourceToolStatus.OK,
        reason="Provider metadata locators only; original source inspection remains required",
        candidates=_candidates(payload, request),
    )
    return ToolResponse(
        content=result.model_dump(mode="json"), cost_usd=cost, provider_response_ref=ref
    )


class TavilySearchAdapter(PortfolioSearchAdapter):
    capability_ref = "tavily.search.v0.1"
    provider_ref = "tavily"
    tool_name = "research.search.tavily"
    argument_contract = "tavily-query-v0.1"
    description = (
        "Tavily metadata discovery with general/news/finance topics, depth, domain preference, "
        "language and publication-date filters; no generated answers or retained article content."
    )
    request_model = TavilySearchRequest

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        parsed = TavilySearchRequest.model_validate(request.model_dump(mode="json"))
        body: dict[str, JsonValue] = parsed.options.model_dump(mode="json", exclude_none=True)
        body.update(
            query=parsed.query,
            max_results=parsed.max_results,
            auto_parameters=False,
            include_answer=False,
            include_raw_content=False,
            include_usage=True,
        )
        return "https://api.tavily.com/search", {"Authorization": f"Bearer {self.api_key}"}, body

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        usage = payload.get("usage")
        if not isinstance(usage, dict):
            raise ToolDispatchAmbiguous("Tavily response lacks authoritative credit usage")
        credits = _integer(usage.get("credits"))
        return round(
            credits * (self.cost_per_unit_usd if self.cost_per_unit_usd is not None else 0.008), 12
        )

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        return _result(
            payload, request, self.usage_cost(payload, request), _receipt(payload, "request_id")
        )


class ParallelSearchAdapter(PortfolioSearchAdapter):
    capability_ref = "parallel.search.v0.1"
    provider_ref = "parallel"
    tool_name = "research.search.parallel"
    argument_contract = "parallel-query-v0.1"
    description = (
        "Parallel objective-driven Search with complementary queries, mode, location, source "
        "policy and fetch freshness controls; bounded excerpts discarded, no managed research."
    )
    request_model = ParallelSearchRequest

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        parsed = ParallelSearchRequest.model_validate(request.model_dump(mode="json"))
        options = parsed.options
        advanced: dict[str, JsonValue] = {
            "max_results": parsed.max_results,
            "excerpt_settings": {"max_chars_per_result": options.max_chars_per_result},
        }
        for key in ("source_policy", "fetch_policy", "location"):
            value = options.model_dump(mode="json", exclude_none=True).get(key)
            if value is not None:
                advanced[key] = value
        body: dict[str, JsonValue] = {
            "search_queries": [parsed.query, *options.additional_queries],
            "mode": options.mode,
            "advanced_settings": advanced,
            "max_chars_total": options.max_chars_total,
        }
        if options.objective:
            body["objective"] = options.objective
        return "https://api.parallel.ai/v1/search", {"x-api-key": str(self.api_key)}, body

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        parsed = ParallelSearchRequest.model_validate(request.model_dump(mode="json"))
        usage = payload.get("usage")
        if not isinstance(usage, list) or len(usage) != 1:
            raise ToolDispatchAmbiguous("Parallel response lacks a single authoritative Search SKU")
        unit = usage[0]
        if not isinstance(unit, dict) or unit.get("name") != "sku_search":
            raise ToolDispatchAmbiguous("Parallel response returned an unrecognized usage SKU")
        count = _integer(unit.get("count"))
        tariff = (
            self.cost_per_unit_usd
            if self.cost_per_unit_usd is not None
            else (0.005 if parsed.options.mode in {"basic", "advanced"} else 0.001)
        )
        return round(count * tariff, 12)

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        return _result(
            payload, request, self.usage_cost(payload, request), _receipt(payload, "search_id")
        )
