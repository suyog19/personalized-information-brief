"""Recover noisy external locator metadata without changing evidence or financial gates."""

import asyncio

import httpx
import pytest

from pib.adapters.research_tools.discovery_metadata import normalize_candidates
from pib.adapters.research_tools.http import ExaSearchAdapter, discovery_url_allowed
from pib.adapters.research_tools.web_portfolio import (
    BraveNewsDiscoveryAdapter,
    BraveWebDiscoveryAdapter,
    FirecrawlSearchDiscoveryAdapter,
    PerplexitySearchDiscoveryAdapter,
)
from pib.tools.research import SearchResult, SourceToolStatus
from tests.unit.test_research_source_tools import NOW, discovery_grant
from tests.unit.test_tavily_parallel_discovery import adapter as portfolio_adapter
from tests.unit.test_tavily_parallel_discovery import payload
from tests.unit.test_web_portfolio_discovery import adapter as web_adapter


def batch(rows, max_results=10):
    return normalize_candidates(rows, max_results=max_results, url_allowed=discovery_url_allowed)


@pytest.mark.parametrize("value", [None, "", "  ", 17, True, {}, [], "x" * 1001])
def test_optional_bad_fields_are_missing_without_factual_coercion(value):
    result = batch(
        [{"url": "https://example.org/a", "title": value, "published_at": {"unknown": "date"}}]
    )
    assert len(result.candidates) == 1 and result.status == SourceToolStatus.OK
    assert result.candidates[0].title is None and result.candidates[0].published_at is None
    assert (
        not result.candidates[0].evidence_eligible
        and not result.candidates[0].source_rights_eligible
    )
    assert "omitted" in result.reason and len(result.reason) <= 500


def test_bad_items_are_isolated_and_usable_urls_survive():
    result = batch(
        [
            {"url": "https://example.org/a", "title": " Valid title "},
            None,
            {},
            "bad",
            {"url": "not-a-url"},
            {"url": "http://example.org"},
            {"url": "https://127.0.0.1/a"},
            {"url": "https://example.org/a?token=secret"},
            {"url": "https://example.org/b", "title": ""},
        ]
    )
    assert len(result.candidates) == 2 and result.skipped == 7
    assert result.candidates[0].title == "Valid title" and result.candidates[1].title is None
    assert "token" not in result.reason and "secret" not in str(result)


def test_sensitive_metadata_is_excluded_without_exposing_it_in_diagnostics():
    secret = "api_key=synthetic-private-not-a-credential"
    result = batch(
        [
            {"url": "https://example.org/a", "title": secret},
            {"url": "https://example.org/b", "title": "Public"},
        ]
    )
    assert len(result.candidates) == 1 and result.skipped == 1
    assert secret not in str(result)


def test_empty_all_invalid_and_capped_results_have_honest_bounded_outcomes():
    assert batch([]).status == SourceToolStatus.OK
    invalid = batch([None, {}])
    assert (
        invalid.status == SourceToolStatus.UNAVAILABLE and "No usable candidates" in invalid.reason
    )
    assert "does not establish source silence" in invalid.reason
    result = batch([{"url": f"https://example.org/{i}"} for i in range(12)], max_results=3)
    assert len(result.candidates) == 3 and result.capped == 9
    for rows in (None, {}, "not-a-list", [{}] * 101):
        with pytest.raises(ValueError):
            batch(rows)


@pytest.mark.parametrize(
    "provider", ["exa", "tavily", "parallel", "brave-web", "brave-news", "perplexity", "firecrawl"]
)
@pytest.mark.parametrize("all_invalid", [False, True])
def test_every_http_adapter_keeps_partial_success_and_authoritative_known_cost(
    provider, all_invalid
):
    rows = [None, {"url": "invalid"}]
    if not all_invalid:
        nested = "untrusted"
        for _ in range(600):
            nested = {"nested": nested}
        rows.append({"url": "https://example.org/deep", "title": nested})
        rows += [
            {"url": "https://example.org/a", "title": "", "published_date": {}},
            {"url": "https://example.org/b", "title": "Useful"},
        ]
    calls = []

    def handler(request):
        calls.append(request)
        if provider == "exa":
            data = {"results": rows, "costDollars": {"total": 0.007}, "requestId": "fixture"}
        elif provider in {"tavily", "parallel"}:
            data = {**payload(provider), "results": rows}
        elif provider == "brave-web":
            data = {"web": {"results": rows}}
        elif provider == "brave-news":
            data = {"results": rows}
        elif provider == "perplexity":
            data = {"id": "fixture", "results": rows}
        else:
            data = {"success": True, "data": {"web": rows}, "creditsUsed": 1}
        return httpx.Response(200, json=data)

    if provider == "exa":
        item = ExaSearchAdapter(
            "fixture", discovery_grant, transport=httpx.MockTransport(handler), clock=lambda: NOW
        )
    elif provider in {"tavily", "parallel"}:
        item = portfolio_adapter(provider, handler)
    else:
        item = web_adapter(
            {
                "brave-web": BraveWebDiscoveryAdapter,
                "brave-news": BraveNewsDiscoveryAdapter,
                "perplexity": PerplexitySearchDiscoveryAdapter,
                "firecrawl": FirecrawlSearchDiscoveryAdapter,
            }[provider],
            handler,
        )
    response = asyncio.run(
        item.discover(
            {
                "query": "synthetic public evidence",
                "max_results": 5,
                **({} if provider == "exa" else {"options": {}}),
            }
        )
    )
    result = SearchResult.model_validate(response.content)
    assert len(calls) == 1
    assert (
        response.cost_usd
        == {
            "exa": 0.007,
            "tavily": 0.008,
            "parallel": 0.001,
            "brave-web": 0.001,
            "brave-news": 0.001,
            "perplexity": 0.001,
            "firecrawl": 0.001,
        }[provider]
    )
    assert len(result.candidates) == (0 if all_invalid else 2)
    assert result.status == (SourceToolStatus.UNAVAILABLE if all_invalid else SourceToolStatus.OK)
    assert "discovery-metadata-v0.1" in result.reason
    assert all(not c.evidence_eligible and not c.source_rights_eligible for c in result.candidates)


def test_retained_style_candidate_with_blank_title_can_checkpoint_and_continue(monkeypatch):
    from tests.presentation_support import run
    from tests.unit.test_portfolio_investigation import scripted_execution, search
    from tests.unit.test_research_agent import Model
    from tests.unit.test_research_dialogue_execution import runtime_record

    async def exercise():
        execution, launch, sessions, _, calls, _ = scripted_execution(monkeypatch)
        record = await runtime_record(execution, launch, ())
        # A valid retained adapter receipt may predate boundary normalization.
        original = execution.tools.execute

        async def blank(request):
            response = await original(request)
            content = dict(response.content)
            if "candidates" in content:
                content["candidates"] = [{**c, "title": " "} for c in content["candidates"]]
            return response.model_copy(update={"content": content})

        execution.tools.execute = blank
        execution.model = Model(search())
        first = await execution.step(record)
        assert first.result_ref is None and first.working_state["candidates"][0]["title"] is None
        assert len(calls) == 1
        record = record.model_copy(update={"working_state": first.working_state})
        await execution.step(record)
        assert len(calls) == 1  # existing duplicate prevention still applies
        assert sessions.finished is None

    run(exercise())


@pytest.mark.parametrize("kind", ["deep", "wide", "cyclic"])
def test_excessive_optional_metadata_excludes_only_its_item(kind):
    value = "untrusted"
    if kind == "deep":
        for _ in range(600):
            value = {"nested": value}
    elif kind == "wide":
        value = ["untrusted"] * 2000
    else:
        value = []
        value.append(value)
    result = batch(
        [
            {"url": "https://example.org/a", "title": value},
            {"url": "https://example.org/b", "title": "Valid"},
        ]
    )
    assert len(result.candidates) == 1 and result.skipped == 1
    assert result.candidates[0].title == "Valid"


def test_malformed_shared_exa_identity_preserves_known_charge():
    response_ref = "untrusted"
    for _ in range(600):
        response_ref = {"nested": response_ref}
    item = ExaSearchAdapter(
        "fixture",
        discovery_grant,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "requestId": response_ref,
                    "results": [{"url": "https://example.org/a", "title": "Public"}],
                    "costDollars": {"total": 0.007},
                },
            )
        ),
        clock=lambda: NOW,
    )
    response = asyncio.run(item.discover({"query": "synthetic evidence"}))
    assert response.cost_usd == 0.007
    assert response.content["status"] == "UNAVAILABLE"
    assert response.content["candidates"] == []
