"""Unpaid transport fixtures test real adapter parsing and security boundaries."""

import asyncio
import hashlib
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
    SourceDenied,
    create_research_tool_provider,
)
from pib.tools.models import ToolRequest
from pib.tools.research import (
    DiscoveryRightsGrant,
    InspectionResult,
    InspectRequest,
    SearchRequest,
    SourceRightsGrant,
    ToolDispatchAmbiguous,
)

NOW = datetime(2026, 10, 13, tzinfo=UTC)


def source_grant(host: str = "source.example") -> SourceRightsGrant:
    return SourceRightsGrant(
        rights_ref="rights_1",
        host=host,
        expires_at=NOW + timedelta(days=1),
        retention_until=NOW + timedelta(days=2),
        allow_fetch=True,
        allow_retain=True,
        allow_display=True,
        acquisition_origin="CONTROLLED_FIXTURE",
        attribution_notice="Controlled synthetic fixture; explicit test-owner permission.",
    )


def discovery_grant() -> DiscoveryRightsGrant:
    return DiscoveryRightsGrant(
        rights_ref="discovery_1",
        expires_at=NOW + timedelta(days=1),
        retention_until=NOW + timedelta(days=2),
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )


async def public_dns(host: str) -> tuple[str, ...]:
    return ("93.184.216.34",)


def inspector(handler: object, grants: object = None) -> PublicSourceInspector:
    # Fixture injection is deliberately confined to tests; production pins real DNS/TLS.
    return PublicSourceInspector(
        (lambda: (source_grant(),)) if grants is None else grants,  # type: ignore[arg-type]
        transport=httpx.MockTransport(handler),  # type: ignore[arg-type]
        resolver=public_dns,
        clock=lambda: NOW,
    )


def page(request: httpx.Request) -> httpx.Response:
    assert request.headers["host"] == "source.example"
    assert request.url.host == "93.184.216.34"
    assert request.extensions["sni_hostname"] == "source.example"
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /\n")
    return httpx.Response(
        200,
        headers={"content-type": "text/html"},
        text="<title>Original</title><script>FAKE</script><h1>First</h1><p>"
        + "Introduction " * 60
        + "</p><h2>Evidence</h2><p>Measured result 42.</p>",
    )


def test_default_denied_without_any_network_dispatch() -> None:
    provider = create_research_tool_provider()
    response = asyncio.run(
        provider.execute(
            ToolRequest(
                operation_ref="op1",
                tool_name="research.search",
                tool_version="v0.1",
                arguments={"query": "primary result"},
            )
        )
    )
    assert response.content["status"] == "DENIED"
    assert response.cost_usd == 0
    denied = asyncio.run(
        inspector(page, lambda: ()).inspect(InspectRequest(url="https://source.example/doc"), "op2")
    )
    assert denied.status == "DENIED"


def test_selected_section_not_repeated_irrelevant_prefix_and_exact_hash() -> None:
    result = asyncio.run(
        inspector(page).inspect(
            InspectRequest(url="https://source.example/doc", section="Evidence"), "op1"
        )
    )
    assert result.status == "OK"
    assert result.observation is not None
    assert result.observation.excerpt == "Evidence \nMeasured result 42. "
    assert result.text_offset is not None and result.text_offset > 600
    assert "FAKE" not in result.observation.excerpt
    assert result.observation.source_title == "Original"
    assert (
        result.observation.content_sha256
        == hashlib.sha256(result.observation.excerpt.encode()).hexdigest()
    )
    assert result.truncated
    assert result.source_lineage == (result.original_url,)
    assert result.lineage_rights_refs == ("rights_1",)


def test_source_grant_attribution_obligation_propagates_with_inspected_passage() -> None:
    grant = source_grant().model_copy(update={"attribution_notice": "Fixture permission notice"})
    result = asyncio.run(
        inspector(page, lambda: (grant,)).inspect(
            InspectRequest(url="https://source.example/doc"), "op"
        )
    )
    assert result.status == "OK" and result.attribution_notice == "Fixture permission notice"


def test_offset_window_and_missing_section_truthful() -> None:
    fixture = inspector(
        lambda req: httpx.Response(
            404 if req.url.path == "/robots.txt" else 200,
            headers={"content-type": "text/plain"},
            text="0123456789" * 30,
        )
    )
    result = asyncio.run(
        fixture.inspect(
            InspectRequest(url="https://source.example/doc", offset=101, max_characters=100), "op1"
        )
    )
    assert result.observation is not None
    assert result.observation.excerpt == ("0123456789" * 30)[101:201]
    result2 = asyncio.run(
        fixture.inspect(InspectRequest(url="https://source.example/doc", section="absent"), "op2")
    )
    assert result2.status == "UNAVAILABLE" and result2.observation is None


@pytest.mark.parametrize(
    "url",
    [
        "http://source.example/doc",
        "https://user:secret@source.example/doc",
        "https://source.example:8443/doc",
        "https://localhost/doc",
        "https://source.example/allowed/%252e%252e/private",
        "https://source.example/doc?api_key=private",
        "https://source.example/doc?token=private",
        "https://source.example/doc?X-Amz-Signature=private",
        "https://source.example/doc?%2561pi_key=private",
        "https://source.example/doc#token=private",
    ],
)
def test_unsafe_url_denied(url: str) -> None:
    result = asyncio.run(inspector(page).inspect(InspectRequest(url=url), "op1"))
    assert result.status == "DENIED"


def test_mixed_public_private_dns_fails_closed() -> None:
    async def unsafe(host: str) -> tuple[str, ...]:
        return ("93.184.216.34", "127.0.0.1")

    fixture = inspector(page)
    fixture.resolver = unsafe
    result = asyncio.run(fixture.inspect(InspectRequest(url="https://source.example/doc"), "op"))
    assert result.status == "DENIED" and "DNS" in result.reason


def test_redirect_target_requires_separate_live_rights() -> None:
    requested = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(request.headers["host"])
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"location": "https://unapproved.example/doc"})

    result = asyncio.run(
        inspector(handler).inspect(InspectRequest(url="https://source.example/doc"), "op")
    )
    assert result.status == "DENIED"
    assert set(requested) == {"source.example"}


@pytest.mark.parametrize(
    "policy",
    [
        "User-agent: *\nDisallow: /",
        "User-agent: *\nCrawl-delay: 10",
    ],
)
def test_robots_denial_and_pacing_no_source_fetch(policy: str) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(200, text=policy)

    result = asyncio.run(
        inspector(handler).inspect(InspectRequest(url="https://source.example/doc"), "op")
    )
    assert result.status == "DENIED" and calls == ["/robots.txt"]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF"),
        httpx.Response(200, headers={"content-type": "text/plain"}, content=b"x" * 1_000_001),
        httpx.Response(429),
    ],
)
def test_unavailable_content_is_never_observation(response: httpx.Response) -> None:
    fixture = inspector(
        lambda req: httpx.Response(404) if req.url.path == "/robots.txt" else response
    )
    result = asyncio.run(fixture.inspect(InspectRequest(url="https://source.example/doc"), "op"))
    assert result.status == "UNAVAILABLE" and result.observation is None


def test_rights_revoked_during_fetch_and_cached_reuse() -> None:
    current = [source_grant()]

    def handler(request: httpx.Request) -> httpx.Response:
        result = page(request)
        if request.url.path != "/robots.txt":
            current.clear()
        return result

    fixture = inspector(handler, lambda: tuple(current))
    result = asyncio.run(fixture.inspect(InspectRequest(url="https://source.example/doc"), "op"))
    assert result.status == "DENIED" and result.observation is None
    current.append(source_grant())
    provider = ResearchToolProvider(
        ExaSearchAdapter(None, lambda: None), inspector(page, lambda: tuple(current))
    )
    request = ToolRequest(
        operation_ref="op",
        tool_name="research.inspect",
        tool_version="v0.1",
        arguments={"url": "https://source.example/doc"},
    )
    cached = asyncio.run(provider.execute(request))
    assert InspectionResult.model_validate(cached.content).status == "OK"
    current.clear()
    with pytest.raises(SourceDenied):
        asyncio.run(provider.revalidate(request, cached))
    observation = InspectionResult.model_validate(cached.content).observation
    assert observation is not None
    with pytest.raises(SourceDenied):
        asyncio.run(provider.revalidate_observation(observation))


def test_expiry_permission_and_path_prefix_are_all_required() -> None:
    denied_grants = [
        source_grant().model_copy(update={"expires_at": NOW}),
        source_grant().model_copy(update={"retention_until": NOW}),
        source_grant().model_copy(update={"allow_display": False}),
        source_grant().model_copy(update={"allow_retain": False}),
        source_grant().model_copy(update={"path_prefix": "/public"}),
    ]
    for grant in denied_grants:
        result = asyncio.run(
            inspector(page, lambda grant=grant: (grant,)).inspect(
                InspectRequest(url="https://source.example/publicity/doc"), "op"
            )
        )
        assert result.status == "DENIED"


def test_cached_replay_rechecks_robots_and_original_dns() -> None:
    denied = [False]

    def handler(request: httpx.Request) -> httpx.Response:
        if denied[0] and request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /")
        return page(request)

    provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector(handler))
    request = ToolRequest(
        operation_ref="op",
        tool_name="research.inspect",
        tool_version="v0.1",
        arguments={"url": "https://source.example/doc"},
    )
    cached = asyncio.run(provider.execute(request))
    denied[0] = True
    with pytest.raises(SourceDenied):
        asyncio.run(provider.revalidate(request, cached))


def test_retained_lineage_release_checks_all_grants_without_network() -> None:
    current = [
        source_grant(),
        source_grant("redirect.example").model_copy(update={"rights_ref": "rights_2"}),
    ]

    def no_network(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Retained view must not fetch during polling")

    provider = ResearchToolProvider(
        ExaSearchAdapter(None, lambda: None), inspector(no_network, lambda: tuple(current))
    )
    urls = ("https://source.example/doc", "https://redirect.example/doc")
    provider.check_source_lineage(urls, ("rights_1", "rights_2"))
    current.pop(0)
    with pytest.raises(SourceDenied):
        provider.check_source_lineage(urls, ("rights_1", "rights_2"))
    with pytest.raises(SourceDenied):
        provider.check_source_lineage((), ())
    with pytest.raises(SourceDenied):
        provider.check_source_lineage(urls, ("rights_2",))


def test_discovery_grant_revoked_in_flight_releases_no_candidates_but_records_cost() -> None:
    current = [discovery_grant()]

    def handler(request: httpx.Request) -> httpx.Response:
        current.clear()
        return httpx.Response(
            200,
            json={
                "results": [{"url": "https://source.example/doc", "title": "Original"}],
                "requestId": "req1",
                "costDollars": {"total": 0.007},
            },
        )

    adapter = ExaSearchAdapter(
        "fixture-only",
        lambda: current[0] if current else None,
        transport=httpx.MockTransport(handler),
        clock=lambda: NOW,
    )
    response = asyncio.run(adapter.search(SearchRequest(query="primary")))
    assert response.content["status"] == "DENIED"
    assert response.content["candidates"] == [] and response.cost_usd == 0.007


def test_obvious_query_credentials_never_leave_adapter() -> None:
    def no_network(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Credential-bearing query must not be dispatched")

    adapter = ExaSearchAdapter(
        "fixture-only",
        discovery_grant,
        transport=httpx.MockTransport(no_network),
        clock=lambda: NOW,
    )
    response = asyncio.run(adapter.search(SearchRequest(query="api_key=do-not-send")))
    assert response.content["status"] == "DENIED" and response.cost_usd == 0
    assert "do-not-send" not in response.model_dump_json()


def test_source_excerpt_credentials_are_not_released_or_fingerprinted() -> None:
    fixture = inspector(
        lambda request: (
            httpx.Response(404)
            if request.url.path == "/robots.txt"
            else httpx.Response(
                200,
                headers={"content-type": "text/plain"},
                text="api_key=do-not-retain",
            )
        )
    )
    result = asyncio.run(fixture.inspect(InspectRequest(url="https://source.example/doc"), "op"))
    assert result.status == "DENIED" and result.observation is None
    assert "do-not-retain" not in result.model_dump_json()


def test_secret_provider_identifier_is_withheld_and_known_charge_survives() -> None:
    adapter = ExaSearchAdapter(
        "fixture-only",
        discovery_grant,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "results": [],
                    "requestId": "api_key=do-not-retain",
                    "costDollars": {"total": 0.007},
                },
            )
        ),
        clock=lambda: NOW,
    )
    response = asyncio.run(adapter.search(SearchRequest(query="primary")))
    assert response.content["status"] == "UNAVAILABLE" and response.cost_usd == 0.007
    assert "do-not-retain" not in response.model_dump_json()


def test_opaque_provider_identifier_is_not_mistaken_for_payment_content() -> None:
    ref = "b5f724f5c57ffa78045587476567e775d0c1c8855ce7f454eb051102a1e30a56"
    adapter = ExaSearchAdapter(
        "fixture-only",
        discovery_grant,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "results": [],
                    "requestId": ref,
                    "costDollars": {"total": 0.007},
                },
            )
        ),
        clock=lambda: NOW,
    )
    response = asyncio.run(adapter.search(SearchRequest(query="primary")))
    assert response.provider_response_ref == ref and response.content["status"] == "OK"


def test_exa_exact_wire_contract_metadata_only_and_cost() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.exa.ai/search"
        assert request.headers["x-api-key"] == "fixture-only"
        assert json.loads(request.content) == {"query": "primary", "type": "auto", "numResults": 5}
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "https://source.example/doc",
                        "title": "Original",
                        "text": "NEVER EVIDENCE",
                        "highlights": ["NEVER RETAIN"],
                    },
                    {"url": "https://source.example/doc?token=private", "title": "secret"},
                ],
                "requestId": "req1",
                "costDollars": {"total": 0.007},
            },
        )

    adapter = ExaSearchAdapter(
        "fixture-only", discovery_grant, transport=httpx.MockTransport(handler), clock=lambda: NOW
    )
    provider = ResearchToolProvider(adapter, inspector(page))
    response = asyncio.run(
        provider.execute(
            ToolRequest(
                operation_ref="op",
                tool_name="research.search",
                tool_version="v0.1",
                arguments={"query": "primary"},
            )
        )
    )
    assert "NEVER" not in response.model_dump_json()
    assert "private" not in response.model_dump_json()
    assert response.cost_usd == 0.007 and response.provider_response_ref == "req1"
    candidates = response.content["candidates"]
    assert isinstance(candidates, list)
    assert candidates[0]["evidence_eligible"] is False  # type: ignore[index]
    assert candidates[0]["source_rights_eligible"] is True  # type: ignore[index]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(429),
        httpx.Response(200, text="not JSON"),
        httpx.Response(200, json={"results": [], "costDollars": {"total": "unknown"}}),
    ],
)
def test_paid_dispatch_failure_is_ambiguous(response: httpx.Response) -> None:
    adapter = ExaSearchAdapter(
        "fixture-only",
        discovery_grant,
        transport=httpx.MockTransport(lambda req: response),
        clock=lambda: NOW,
    )
    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(adapter.search(SearchRequest(query="primary")))


def test_reported_tariff_overrun_preserves_actual_charge_but_releases_no_candidates() -> None:
    adapter = ExaSearchAdapter(
        "fixture-only",
        discovery_grant,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "results": [{"url": "https://source.example/doc", "title": "Withheld"}],
                    "costDollars": {"total": 1},
                },
            )
        ),
        clock=lambda: NOW,
    )
    response = asyncio.run(adapter.search(SearchRequest(query="primary")))
    assert response.cost_usd == 1
    assert response.content["status"] == "UNAVAILABLE"
    assert response.content["candidates"] == []
    assert "Withheld" not in response.model_dump_json()


def test_independent_source_requires_license_and_notice_and_exact_path() -> None:
    base = source_grant().model_copy(update={"acquisition_origin": "INDEPENDENT_ORIGINAL"})
    adapter = inspector(page, lambda: (base,))
    with pytest.raises(SourceDenied):
        adapter.grant_for("https://source.example/doc")
    admitted = base.model_copy(
        update={
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "source_mapping_url": "https://source.example/license-map",
            "path_prefix": "/doc",
            "path_exact": True,
        }
    )
    adapter = inspector(page, lambda: (admitted,))
    result = asyncio.run(adapter.inspect(InspectRequest(url="https://source.example/doc"), "op1"))
    assert result.status == "OK"
    assert str(result.license_url) == "https://creativecommons.org/licenses/by/4.0/"
    assert str(result.source_mapping_url) == "https://source.example/license-map"
    assert result.acquisition_origin == "INDEPENDENT_ORIGINAL"
    with pytest.raises(SourceDenied):
        adapter.grant_for("https://source.example/doc/child")
    denied = admitted.model_copy(update={"attribution_notice": None})
    with pytest.raises(SourceDenied):
        inspector(page, lambda: (denied,)).grant_for("https://source.example/doc")


def test_original_navigation_is_bounded_admitted_provenance_not_evidence() -> None:
    def anchors(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        links = "".join(f'<a href="/next/{number}">Next {number}</a>' for number in range(30))
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text=(
                "<h1>Source</h1><p>Original factual passage.</p>"
                '<a href="https://unadmitted.example/doc">Denied host</a>'
                '<a href="/private?api_key=private">Private query</a>'
                '<a href="/private#access_token=private">Private fragment</a>'
                '<a href="http://source.example/doc">Unsafe scheme</a>' + links
            ),
        )

    result = asyncio.run(
        inspector(anchors).inspect(InspectRequest(url="https://source.example/doc"), "op1")
    )
    assert result.status == "OK"
    assert len(result.nav_candidates) == 20
    assert result.observation is not None
    for number, link in enumerate(result.nav_candidates):
        assert str(link.url) == f"https://source.example/next/{number}"
        assert str(link.discovered_from) == "https://source.example/doc"
        assert link.inspection_observation_ref == result.observation.observation_ref
        assert link.retrieved_at == result.observation.retrieved_at
        assert link.target_rights_ref == "rights_1"
        assert link.acquisition_origin == "CONTROLLED_FIXTURE"
        assert link.evidence_eligible is False
    assert "api_key" not in json.dumps(
        [item.model_dump(mode="json") for item in result.nav_candidates]
    )


@pytest.mark.parametrize(
    "field,value",
    [("target_rights_ref", "revoked"), ("inspection_observation_ref", "wrong-observation")],
)
def test_cached_original_navigation_requires_current_rights_and_exact_provenance(
    field, value
) -> None:
    def anchors(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text='<p>Passage.</p><a href="/next">Next</a>',
        )

    provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector(anchors))
    request = ToolRequest(
        operation_ref="op1",
        tool_name="research.inspect",
        tool_version="v0.1",
        arguments={"url": "https://source.example/doc"},
    )
    cached = asyncio.run(provider.execute(request))
    assert len(cached.content["nav_candidates"]) == 1
    asyncio.run(provider.revalidate(request, cached))
    cached.content["nav_candidates"][0][field] = value
    with pytest.raises(SourceDenied):
        asyncio.run(provider.revalidate(request, cached))
