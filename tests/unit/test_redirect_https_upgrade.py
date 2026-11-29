"""Same-host http:// redirects are fetched over https://; every other boundary is unchanged."""

import asyncio

import httpx
import pytest

from pib.adapters.research_tools.http import same_host_https_upgrade
from pib.tools.research import InspectRequest
from tests.unit.test_research_source_tools import inspector, page


@pytest.mark.parametrize(
    ("current", "target", "expected"),
    [
        # python.org's real behaviour: add a trailing slash, but on plain HTTP.
        (
            "https://www.python.org/downloads",
            "http://www.python.org/downloads/",
            "https://www.python.org/downloads/",
        ),
        (
            "https://Source.example/a",
            "http://source.example:80/b?x=1",
            "https://source.example/b?x=1",
        ),
        # Not the same host, an unusual port, credentials or an http origin: unchanged.
        ("https://source.example/a", "http://other.example/a", "http://other.example/a"),
        (
            "https://source.example/a",
            "http://source.example:8080/a",
            "http://source.example:8080/a",
        ),
        ("https://source.example/a", "http://u:p@source.example/a", "http://u:p@source.example/a"),
        ("http://source.example/a", "http://source.example/b", "http://source.example/b"),
        ("https://source.example/a", "https://source.example/b", "https://source.example/b"),
    ],
)
def test_upgrade_rule(current: str, target: str, expected: str) -> None:
    assert same_host_https_upgrade(current, target) == expected


def test_same_host_http_redirect_is_inspected_over_https() -> None:
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.scheme, request.url.path))
        if request.url.path == "/doc":
            return httpx.Response(301, headers={"location": "http://source.example/doc/"})
        return page(request)

    result = asyncio.run(
        inspector(handler).inspect(InspectRequest(url="https://source.example/doc"), "op")
    )
    assert result.status == "OK"
    assert ("https", "/doc/") in seen
    assert all(scheme == "https" for scheme, _ in seen)


def test_cross_host_http_redirect_is_still_denied() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(request.headers["host"])
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(301, headers={"location": "http://unapproved.example/doc"})

    result = asyncio.run(
        inspector(handler).inspect(InspectRequest(url="https://source.example/doc"), "op")
    )
    assert result.status == "DENIED"
    assert set(requested) == {"source.example"}
