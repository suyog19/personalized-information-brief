"""Offline-ready REST discovery adapters; no answer/excerpt bytes become evidence.

Contracts: Atlas tavily/campaign/consolidated-20261010-v1 and parallel/evidence/
PAR-EXEC-* with parallel/plan.json. Prices are pinned PAYGO equivalents, not a
claim of account entitlement. Platform admission and live enablement remain separate.
"""

from typing import Any

from pydantic import JsonValue

from pib.adapters.research_tools.discovery_metadata import normalize_candidates
from pib.adapters.research_tools.http import discovery_url_allowed
from pib.adapters.research_tools.portfolio import PortfolioSearchAdapter
from pib.tools.models import ToolResponse
from pib.tools.research import (
    SearchRequest,
    SearchResult,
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


def _result(payload: dict[str, Any], request: SearchRequest, cost: float, ref: str) -> ToolResponse:
    batch = normalize_candidates(
        payload.get("results"),
        max_results=request.max_results,
        url_allowed=discovery_url_allowed,
        date_keys=("published_date", "publish_date"),
    )
    result = SearchResult(
        status=batch.status,
        reason=batch.reason,
        candidates=batch.candidates,
    )
    return ToolResponse(
        content=result.model_dump(mode="json"), cost_usd=cost, provider_response_ref=ref
    )


_TAVILY_ISO2_COUNTRIES: dict[str, str] = {
    "us": "united states",
    "usa": "united states",
    "gb": "united kingdom",
    "uk": "united kingdom",
    "in": "india",
    "ca": "canada",
    "au": "australia",
    "de": "germany",
    "fr": "france",
    "jp": "japan",
    "sg": "singapore",
    "cn": "china",
    "kr": "south korea",
    "nl": "netherlands",
    "se": "sweden",
    "ch": "switzerland",
    "es": "spain",
    "it": "italy",
    "br": "brazil",
    "mx": "mexico",
    "il": "israel",
    "ie": "ireland",
}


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
        # Tavily REST API only accepts `country` when topic == "general" and requires a
        # full lowercase country name (ISO-2 codes like "US" fail with HTTP 400).
        country = body.get("country")
        if isinstance(country, str):
            if body.get("topic", "general") != "general":
                body.pop("country", None)
            else:
                normalized = country.strip().lower()
                mapped = _TAVILY_ISO2_COUNTRIES.get(normalized)
                if mapped:
                    body["country"] = mapped
                elif len(normalized) <= 3:
                    body.pop("country", None)
                else:
                    body["country"] = normalized
        # Tavily REST API rejects path patterns ("openai.com/research") and wildcards ("*")
        # in include_domains/exclude_domains for topic="news" (and expects plain domains).
        for domain_key in ("include_domains", "exclude_domains"):
            raw_domains = body.get(domain_key)
            if isinstance(raw_domains, list):
                cleaned_domains: list[JsonValue] = []
                for entry in raw_domains:
                    if not isinstance(entry, str):
                        continue
                    dom = entry.strip().lower()
                    if "://" in dom:
                        dom = dom.split("://", 1)[1]
                    dom = dom.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
                    dom = dom.lstrip("*.").rstrip(".")
                    if dom and "*" not in dom and "." in dom and dom not in cleaned_domains:
                        cleaned_domains.append(dom)
                        if len(cleaned_domains) >= 20:
                            break
                if cleaned_domains:
                    body[domain_key] = cleaned_domains
                else:
                    body.pop(domain_key, None)
        if not body.get("include_domains"):
            body.pop("include_domains_mode", None)
        query_text = parsed.query
        if len(query_text) > 400:
            query_text = query_text[:400].rsplit(" ", 1)[0].strip() or query_text[:400]
        body.update(
            query=query_text,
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
