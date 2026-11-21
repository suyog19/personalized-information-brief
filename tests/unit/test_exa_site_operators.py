"""Exa does not interpret web-search site: operators; the adapter maps them to filters."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter, exa_search_body
from pib.tools.research import DiscoveryRightsGrant, SearchRequest

NOW = datetime(2026, 10, 13, tzinfo=UTC)


def discovery_grant() -> DiscoveryRightsGrant:
    return DiscoveryRightsGrant(
        rights_ref="discovery",
        expires_at=NOW + timedelta(days=1),
        retention_until=NOW + timedelta(days=1),
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        (
            "site:docs.python.org/3.13/whatsnew/3.13.html Python 3.13 what's new",
            {
                "query": "Python 3.13 what's new",
                "includeDomains": ["docs.python.org/3.13/whatsnew/3.13.html"],
            },
        ),
        # Review: keep the path so only the Python 2 docs are excluded.
        (
            "Python installation guide -site:docs.python.org/2/",
            {"query": "Python installation guide", "excludeDomains": ["docs.python.org/2/"]},
        ),
        # Review: keep exclusions when sites are also included (Exa honours both).
        (
            "site:docs.python.org site:peps.python.org -site:peps.python.org free threading",
            {
                "query": "free threading",
                "includeDomains": ["docs.python.org", "peps.python.org"],
                "excludeDomains": ["peps.python.org"],
            },
        ),
        # Review: the host comes from the start; a URL in a query parameter is ignored.
        (
            "site:example.org/redirect?url=https://other.org release notes",
            {"query": "release notes", "includeDomains": ["example.org/redirect"]},
        ),
        (
            "SITE:https://PEPS.Python.org/pep-0703/#spec site:peps.python.org/pep-0703/ gil",
            {"query": "gil", "includeDomains": ["peps.python.org/pep-0703/"]},
        ),
        (
            "site:docs.python.org",
            {"query": "docs.python.org", "includeDomains": ["docs.python.org"]},
        ),
        (
            "a  site:docs.python.org   b\tc",
            {"query": "a  b\tc", "includeDomains": ["docs.python.org"]},
        ),
        ('"site:docs.python.org" quoted', {"query": '"site:docs.python.org" quoted'}),
        ("site: python release notes", {"query": "site: python release notes"}),
        ("site:localhost cpython", {"query": "site:localhost cpython"}),
        (
            "site:ftp://example.org/files list",
            {"query": "list", "includeDomains": ["example.org/files"]},
        ),
    ],
)
def test_exa_body_translates_site_operators_to_domain_filters(
    query: str, expected: dict[str, object]
) -> None:
    assert exa_search_body(query, 7) == {"type": "auto", "numResults": 7, **expected}


# Review: ordinary queries are forwarded exactly as written.
@pytest.mark.parametrize(
    "query",
    ['exact phrase "a  b"', "  leading and trailing  ", "tabs\tand\nnewlines", "plain query"],
)
def test_exa_body_forwards_queries_without_operators_verbatim(query: str) -> None:
    assert exa_search_body(query, 5) == {"query": query, "type": "auto", "numResults": 5}


def test_exa_domain_filters_are_deduplicated_and_bounded() -> None:
    hosts = " ".join(f"site:h{i}.example.org site:h{i}.example.org" for i in range(12))
    body = exa_search_body(hosts + " topic -site:spam.example -site:spam.example", 5)
    assert body["query"] == "topic"
    assert body["includeDomains"] == [f"h{i}.example.org" for i in range(10)]
    assert body["excludeDomains"] == ["spam.example"]


def test_exa_site_operator_reaches_wire_as_domain_filter() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.exa.ai/search"
        assert json.loads(request.content) == {
            "query": "release notes",
            "type": "auto",
            "numResults": 5,
            "includeDomains": ["docs.python.org/3/whatsnew"],
        }
        return httpx.Response(
            200,
            json={
                "results": [{"url": "https://docs.python.org/3/whatsnew/3.13.html"}],
                "costDollars": {"total": 0.007},
            },
        )

    adapter = ExaSearchAdapter(
        "fixture-only", discovery_grant, transport=httpx.MockTransport(handler), clock=lambda: NOW
    )
    response = asyncio.run(
        adapter.search(SearchRequest(query="site:docs.python.org/3/whatsnew release notes"))
    )
    assert response.content["status"] == "OK" and response.cost_usd == 0.007
