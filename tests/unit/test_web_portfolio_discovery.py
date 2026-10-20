"""Offline wire compatibility and safety; no claim of live provider verification."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pydantic import ValidationError

from pib.adapters.research_tools.web_portfolio import (
    BraveNewsDiscoveryAdapter,
    BraveWebDiscoveryAdapter,
    FirecrawlSearchDiscoveryAdapter,
    PerplexitySearchDiscoveryAdapter,
)
from pib.tools.research import (
    DiscoveryRightsGrant,
    SearchResult,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)
from pib.tools.web_provider_options import (
    BraveNewsOptions,
    BraveNewsRequest,
    BraveWebOptions,
    BraveWebRequest,
    FirecrawlOptions,
    FirecrawlRequest,
    PerplexityOptions,
    PerplexityRequest,
)

NOW = datetime(2026, 10, 20, tzinfo=UTC)
GRANT = DiscoveryRightsGrant(
    rights_ref="test-explicit-account-rights",
    expires_at=NOW + timedelta(days=1),
    retention_until=NOW + timedelta(days=2),
    allow_query_submission=True,
    allow_metadata_retention=True,
    allow_metadata_display=True,
)


def adapter(adapter_type, handler=lambda request: httpx.Response(200, json={}), **kwargs):
    return adapter_type(
        "test-noncredential",
        lambda: GRANT,
        max_cost_usd=0.1,
        tariff_ref="test-pinned-tariff-20261020",
        cost_per_unit_usd=0.001,
        transport=httpx.MockTransport(handler),
        clock=lambda: NOW,
        **kwargs,
    )


def test_brave_web_contract_retains_filters_without_answer_or_snippets():
    item = adapter(BraveWebDiscoveryAdapter)
    url, headers, params = item.build_request(
        BraveWebRequest(
            query="site:docs.python.org itertools batched",
            max_results=3,
            options=BraveWebOptions(country="US", search_lang="en", freshness="pw"),
        )
    )
    assert url == "https://api.search.brave.com/res/v1/web/search"
    assert headers["X-Subscription-Token"] == "test-noncredential"
    assert params == {
        "q": "site:docs.python.org itertools batched",
        "count": 3,
        "country": "US",
        "search_lang": "en",
        "freshness": "pw",
        "safesearch": "strict",
        "text_decorations": False,
        "result_filter": "web",
        "summary": False,
    }


def test_brave_news_contract_has_separate_operation():
    item = adapter(BraveNewsDiscoveryAdapter)
    url, _, params = item.build_request(
        BraveNewsRequest(query="NASA Artemis", options=BraveNewsOptions(freshness="pw"))
    )
    assert url.endswith("/news/search")
    assert params["extra_snippets"] is False
    assert "summary" not in params
    assert item.capability_ref != BraveWebDiscoveryAdapter.capability_ref


def test_perplexity_preserves_web_fast_contract_and_explicit_token_bounds():
    item = adapter(PerplexitySearchDiscoveryAdapter)
    url, _, body = item.build_request(
        PerplexityRequest(
            query="NASA updates",
            max_results=3,
            options=PerplexityOptions(
                search_type="fast",
                search_recency_filter="month",
                search_domain_filter=("nasa.gov",),
                country="IN",
                search_language_filter=("en",),
            ),
        )
    )
    assert url == "https://api.perplexity.ai/search"
    assert body["search_type"] == "fast"
    assert body["search_domain_filter"] == ["nasa.gov"]
    assert body["max_tokens"] == 900
    assert body["search_recency_filter"] == "month"
    assert "model" not in body


def test_firecrawl_discovery_preserves_sources_filters_and_excludes_acquisition():
    item = adapter(FirecrawlSearchDiscoveryAdapter)
    url, _, body = item.build_request(
        FirecrawlRequest(
            query="IANA example domain",
            max_results=1,
            options=FirecrawlOptions(
                sources=("web", "news"), include_domains=("example.com",), tbs="qdr:y"
            ),
        )
    )
    assert url == "https://api.firecrawl.dev/v2/search"
    assert body["sources"] == ["web", "news"]
    assert body["includeDomains"] == ["example.com"]
    assert body["tbs"] == "qdr:y"
    assert body["domainTools"] is False
    assert "scrapeOptions" not in body


@pytest.mark.parametrize(
    ("request_type", "options"),
    [
        (BraveWebRequest, {"summary": True}),
        (BraveNewsRequest, {"extra_snippets": True}),
        (PerplexityRequest, {"search_type": "people"}),
        (PerplexityRequest, {"search_mode": "academic"}),
        (FirecrawlRequest, {"scrapeOptions": {"formats": ["markdown"]}}),
        (FirecrawlRequest, {"sources": ["images"]}),
        (FirecrawlRequest, {"sources": ["web", "web"]}),
        (PerplexityRequest, {"search_after_date_filter": "2026-01-01"}),
        (PerplexityRequest, {"search_after_date_filter": "02/30/2026"}),
        (PerplexityRequest, {"search_after_date_filter": "1/1/2026"}),
        (
            PerplexityRequest,
            {"search_after_date_filter": "10/10/2026", "search_before_date_filter": "01/01/2026"},
        ),
    ],
)
def test_out_of_scope_provider_features_cannot_enter_discovery(request_type, options):
    with pytest.raises(ValidationError):
        request_type.model_validate({"query": "example", "options": options})


@pytest.mark.parametrize(
    ("adapter_type", "search_request", "payload", "expected_cost"),
    [
        (
            BraveWebDiscoveryAdapter,
            BraveWebRequest(query="example", options=BraveWebOptions()),
            {"web": {"results": [{"url": "https://example.com", "title": "Example"}]}},
            0.001,
        ),
        (
            BraveNewsDiscoveryAdapter,
            BraveNewsRequest(query="example", options=BraveNewsOptions()),
            {"results": [{"url": "https://example.com"}]},
            0.001,
        ),
        (
            PerplexitySearchDiscoveryAdapter,
            PerplexityRequest(query="example", options=PerplexityOptions()),
            {"id": "test-search-result", "results": [{"url": "https://example.com"}]},
            0.001,
        ),
        (
            FirecrawlSearchDiscoveryAdapter,
            FirecrawlRequest(query="example", options=FirecrawlOptions()),
            {"success": True, "creditsUsed": 2, "data": {"web": [{"url": "https://example.com"}]}},
            0.002,
        ),
    ],
)
def test_mock_dispatch_returns_candidates_not_current_evidence(
    adapter_type, search_request, payload, expected_cost
):
    calls = []

    def handler(wire):
        calls.append(wire)
        if wire.method == "POST":
            assert "query" in json.loads(wire.content)
        else:
            assert wire.url.params["q"] == "example"
        return httpx.Response(200, json=payload)

    item = adapter(adapter_type, handler)
    response = asyncio.run(item.discover(search_request.model_dump(mode="json")))
    result = SearchResult.model_validate(response.content)
    assert len(calls) == 1
    assert response.cost_usd == expected_cost
    assert result.status == SourceToolStatus.OK
    assert len(result.candidates) == 1
    assert result.candidates[0].evidence_eligible is False
    assert result.candidates[0].source_rights_eligible is False


@pytest.mark.parametrize("credits", [None, True, -1, 1.5, "2", float("nan")])
def test_firecrawl_malformed_usage_never_settles_zero(credits):
    item = adapter(FirecrawlSearchDiscoveryAdapter)
    with pytest.raises(ValueError):
        item.usage_cost(
            {"success": True, "creditsUsed": credits},
            FirecrawlRequest(query="example", options=FirecrawlOptions()),
        )


@pytest.mark.parametrize(
    "adapter_type",
    [
        BraveWebDiscoveryAdapter,
        BraveNewsDiscoveryAdapter,
        PerplexitySearchDiscoveryAdapter,
        FirecrawlSearchDiscoveryAdapter,
    ],
)
def test_no_pinned_tariff_means_not_eligible(adapter_type):
    item = adapter_type(
        "test-noncredential",
        lambda: GRANT,
        max_cost_usd=0.1,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})),
        clock=lambda: NOW,
    )
    assert item.capability() is None


def test_brave_cannot_admit_without_metadata_storage_exception():
    calls = []
    item = BraveWebDiscoveryAdapter(
        "test-noncredential",
        lambda: GRANT.model_copy(update={"allow_metadata_retention": False}),
        max_cost_usd=0.1,
        tariff_ref="test-pinned-tariff",
        cost_per_unit_usd=0.001,
        transport=httpx.MockTransport(lambda wire: calls.append(wire)),
        clock=lambda: NOW,
    )
    assert item.capability() is None
    result = asyncio.run(item.discover({"query": "example", "options": {}}))
    assert result.content["status"] == "DENIED"
    assert not calls


def test_invalid_provider_options_reject_before_dispatch():
    calls = []
    item = adapter(
        FirecrawlSearchDiscoveryAdapter,
        lambda wire: calls.append(wire),
    )
    response = asyncio.run(
        item.discover({"query": "example", "options": {"scrapeOptions": {"formats": ["markdown"]}}})
    )
    assert response.content["status"] == "INVALID"
    assert response.cost_usd == 0
    assert not calls


def test_completed_malformed_metadata_preserves_authoritative_request_charge():
    item = adapter(
        PerplexitySearchDiscoveryAdapter,
        lambda wire: httpx.Response(200, json={"id": "test-id", "results": [{"url": "bad"}]}),
    )
    response = asyncio.run(item.discover({"query": "example", "options": {}}))
    assert response.content["status"] == "UNAVAILABLE"
    assert response.cost_usd == 0.001
    assert not response.content["candidates"]


def test_missing_firecrawl_usage_remains_ambiguous_after_dispatch():
    calls = []

    def handler(wire):
        calls.append(wire)
        return httpx.Response(200, json={"success": True, "data": {"web": []}})

    item = adapter(FirecrawlSearchDiscoveryAdapter, handler)
    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(item.discover({"query": "example", "options": {}}))
    assert len(calls) == 1


def test_firecrawl_overrun_retains_actual_charge_and_withholds_metadata():
    item = adapter(
        FirecrawlSearchDiscoveryAdapter,
        lambda wire: httpx.Response(
            200,
            json={"success": True, "creditsUsed": 101, "data": {"web": []}},
        ),
    )
    response = asyncio.run(item.discover({"query": "example", "options": {}}))
    assert response.content["status"] == "UNAVAILABLE"
    assert response.cost_usd == 0.101
    assert not response.content["candidates"]


def test_real_transport_is_not_admitted_even_with_synthetic_account_grant():
    item = BraveWebDiscoveryAdapter(
        "test-noncredential",
        lambda: GRANT,
        max_cost_usd=0.1,
        tariff_ref="test-pinned-tariff",
        cost_per_unit_usd=0.001,
        clock=lambda: NOW,
    )
    assert item.capability() is None
    response = asyncio.run(item.discover({"query": "example", "options": {}}))
    assert response.content["status"] == "DENIED"


def test_perplexity_fast_requires_separate_mode_tariff_before_dispatch():
    calls = []
    item = adapter(PerplexitySearchDiscoveryAdapter, lambda wire: calls.append(wire))
    response = asyncio.run(item.discover({"query": "example", "options": {"search_type": "fast"}}))
    assert response.content["status"] == "DENIED"
    assert not calls


def test_perplexity_fast_uses_its_separate_pinned_mode_tariff():
    item = adapter(
        PerplexitySearchDiscoveryAdapter,
        lambda wire: httpx.Response(200, json={"id": "test-fast", "results": []}),
        fast_tariff_ref="test-fast-tariff-20261020",
        fast_cost_per_unit_usd=0.0005,
    )
    response = asyncio.run(item.discover({"query": "example", "options": {"search_type": "fast"}}))
    assert response.content["status"] == "OK"
    assert response.cost_usd == 0.0005


def test_perplexity_captured_publication_date_format_is_preserved():
    options = PerplexityOptions(
        search_after_date_filter="01/01/2026", search_before_date_filter="10/10/2026"
    )
    _, _, body = adapter(PerplexitySearchDiscoveryAdapter).build_request(
        PerplexityRequest(query="NASA Artemis mission technology updates", options=options)
    )
    assert body["search_after_date_filter"] == "01/01/2026"
    assert body["search_before_date_filter"] == "10/10/2026"


@pytest.mark.parametrize(
    ("fast_options", "description"),
    [
        ({}, "Currently web-only: Fast unavailable"),
        ({"fast_tariff_ref": "test-fast"}, "Currently web-only: Fast unavailable"),
        (
            {"fast_tariff_ref": "test-fast", "fast_cost_per_unit_usd": 0.2},
            "Currently web-only: Fast unavailable",
        ),
        (
            {"fast_tariff_ref": "test-fast", "fast_cost_per_unit_usd": 0.001},
            "Web and Fast modes admitted; Fast has a separate pinned tariff",
        ),
    ],
)
def test_perplexity_descriptor_reports_current_mode_tariff_eligibility(fast_options, description):
    capability = adapter(PerplexitySearchDiscoveryAdapter, **fast_options).capability()
    assert capability is not None
    assert description in capability.description
