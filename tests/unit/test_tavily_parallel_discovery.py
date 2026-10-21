"""Synthetic wire shapes derived from dated Atlas captures, never live provider calls."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pydantic import ValidationError

from pib.adapters.research_tools.tavily_parallel import ParallelSearchAdapter, TavilySearchAdapter
from pib.tools.research import (
    DiscoveryRightsGrant,
    SearchResult,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)
from pib.tools.tavily_parallel import ParallelOptions, TavilyOptions, TavilySearchRequest

NOW = datetime(2026, 10, 20, tzinfo=UTC)


def grant() -> DiscoveryRightsGrant:
    return DiscoveryRightsGrant(
        rights_ref="rights:synthetic-portfolio",
        expires_at=NOW + timedelta(days=1),
        retention_until=NOW + timedelta(days=1),
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )


def payload(provider: str) -> dict:
    result = {"url": "https://example.org/original", "title": "Synthetic original"}
    if provider == "tavily":
        return {"request_id": "synthetic-tavily", "usage": {"credits": 1}, "results": [result]}
    return {
        "search_id": "synthetic-parallel",
        "usage": [{"count": 1, "name": "sku_search"}],
        "results": [result],
    }


def adapter(provider: str, handler):
    cls = TavilySearchAdapter if provider == "tavily" else ParallelSearchAdapter
    return cls(
        "synthetic-not-a-credential",
        grant,
        max_cost_usd=0.02,
        tariff_ref=f"{provider}-atlas-20261010-v0.1",
        transport=httpx.MockTransport(handler),
        clock=lambda: NOW,
    )


@pytest.mark.parametrize("provider", ["tavily", "parallel"])
def test_metadata_discovery_is_not_evidence_and_retains_known_usage(provider):
    def handler(request):
        wire = json.loads(request.content)
        assert wire["query" if provider == "tavily" else "search_queries"]
        return httpx.Response(200, json=payload(provider))

    response = asyncio.run(
        adapter(provider, handler).discover(
            {
                "query": "synthetic public fact",
                "max_results": 1,
                "options": {},
            }
        )
    )
    result = SearchResult.model_validate(response.content)
    assert result.status == SourceToolStatus.OK
    assert result.rights_ref == grant().rights_ref
    assert result.retention_until == grant().retention_until
    assert not result.candidates[0].evidence_eligible
    assert response.cost_usd == (0.008 if provider == "tavily" else 0.001)


def test_tavily_preserves_topic_depth_filters_without_answer_or_content_acquisition():
    def handler(request):
        body = json.loads(request.content)
        assert body["topic"] == "news"
        assert body["search_depth"] == "advanced"
        assert body["start_date"] == "2026-09-01"
        assert body["include_domains"] == ["example.org"]
        assert body["include_domains_mode"] == "prefer"
        assert body["include_answer"] is False
        assert body["include_raw_content"] is False
        assert body["include_usage"] is True
        assert body["auto_parameters"] is False
        assert request.headers["authorization"].startswith("Bearer ")
        response = payload("tavily")
        response["usage"]["credits"] = 2
        response["results"][0]["content"] = "Must not be retained"
        return httpx.Response(200, json=response)

    response = asyncio.run(
        adapter("tavily", handler).discover(
            {
                "query": "synthetic news",
                "options": {
                    "topic": "news",
                    "search_depth": "advanced",
                    "start_date": "2026-09-01",
                    "include_domains": ["example.org"],
                    "include_domains_mode": "prefer",
                },
            }
        )
    )
    assert response.cost_usd == 0.016
    assert "Must not be retained" not in response.model_dump_json()


def test_parallel_preserves_objective_complementary_queries_and_freshness_policy():
    def handler(request):
        body = json.loads(request.content)
        assert body["objective"] == "Identify primary documentation"
        assert body["search_queries"] == ["synthetic question", "synthetic complementary query"]
        assert body["mode"] == "advanced"
        assert body["advanced_settings"]["source_policy"]["after_date"] == "2026-01-01"
        assert body["advanced_settings"]["fetch_policy"]["disable_cache_fallback"] is True
        assert request.headers["x-api-key"] == "synthetic-not-a-credential"
        response = payload("parallel")
        response["results"][0]["excerpts"] = ["Must not be retained"]
        return httpx.Response(200, json=response)

    response = asyncio.run(
        adapter("parallel", handler).discover(
            {
                "query": "synthetic question",
                "options": {
                    "objective": "Identify primary documentation",
                    "mode": "advanced",
                    "additional_queries": ["synthetic complementary query"],
                    "source_policy": {
                        "after_date": "2026-01-01",
                        "include_domains": ["example.org"],
                    },
                    "fetch_policy": {"max_age_seconds": 600, "disable_cache_fallback": True},
                },
            }
        )
    )
    assert response.cost_usd == 0.005
    assert "Must not be retained" not in response.model_dump_json()


@pytest.mark.parametrize("provider", ["tavily", "parallel"])
@pytest.mark.parametrize("fault", ["missing_usage", "boolean_usage"])
def test_dispatched_malformed_receipts_are_ambiguous_not_free(provider, fault):
    response = payload(provider)
    if fault == "missing_usage":
        del response["usage"]
    elif fault == "boolean_usage":
        response["usage"] = (
            {"credits": True}
            if provider == "tavily"
            else [
                {"name": "sku_search", "count": True},
            ]
        )
    elif fault == "missing_receipt":
        del response["request_id" if provider == "tavily" else "search_id"]
    else:
        response["results"][0]["url"] = "not a URL"
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=response)

    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(
            adapter(provider, handler).discover({"query": "synthetic question", "options": {}})
        )
    assert len(calls) == 1


@pytest.mark.parametrize("provider", ["tavily", "parallel"])
def test_invalid_extension_rejected_before_dispatch(provider):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=payload(provider))

    result = asyncio.run(
        adapter(provider, handler).discover(
            {
                "query": "synthetic question",
                "options": {"managed_research": True},
            }
        )
    )
    assert SearchResult.model_validate(result.content).status == SourceToolStatus.INVALID
    assert result.cost_usd == 0
    assert calls == []


def test_closed_bounded_provider_specific_options():
    with pytest.raises(ValidationError):
        TavilyOptions(start_date="2026-10-20", end_date="2026-01-01")
    with pytest.raises(ValidationError):
        ParallelOptions(mode="managed-agent")
    with pytest.raises(ValidationError):
        ParallelOptions(additional_queries=["x", "y", "z"])
    with pytest.raises(ValidationError):
        TavilySearchRequest(query="question", options={"filter_by_language": True})


@pytest.mark.parametrize("provider", ["tavily", "parallel"])
@pytest.mark.parametrize("fault", ["missing_receipt", "bad_url"])
def test_known_usage_survives_malformed_discovery_metadata(provider, fault):
    response = payload(provider)
    if fault == "missing_receipt":
        del response["request_id" if provider == "tavily" else "search_id"]
    else:
        response["results"][0]["url"] = "not a URL"
    result = asyncio.run(
        adapter(provider, lambda request: httpx.Response(200, json=response)).discover(
            {
                "query": "synthetic question",
                "options": {},
            }
        )
    )
    assert result.cost_usd == (0.008 if provider == "tavily" else 0.001)
    assert SearchResult.model_validate(result.content).status == SourceToolStatus.UNAVAILABLE
    assert result.content["candidates"] == []


@pytest.mark.parametrize(
    "mode,expected", [("basic", 0.005), ("advanced", 0.005), ("fast", 0.001), ("turbo", 0.001)]
)
def test_parallel_usage_sku_is_priced_by_requested_mode(mode, expected):
    result = asyncio.run(
        adapter("parallel", lambda request: httpx.Response(200, json=payload("parallel"))).discover(
            {
                "query": "synthetic question",
                "options": {"mode": mode},
            }
        )
    )
    assert result.cost_usd == expected


@pytest.mark.parametrize(
    "bad_usage",
    [
        [{"name": "sku_other", "count": 1}],
        [{"name": "sku_search", "count": -1}],
        [{"name": "sku_search", "count": 1.0}],
        [{"name": "sku_search", "count": 1}, {"name": "sku_other", "count": 1}],
    ],
)
def test_parallel_unknown_or_malformed_usage_never_settles_as_zero(bad_usage):
    response = payload("parallel")
    response["usage"] = bad_usage
    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(
            adapter("parallel", lambda request: httpx.Response(200, json=response)).discover(
                {
                    "query": "synthetic question",
                    "options": {},
                }
            )
        )
