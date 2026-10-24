"""Application-composed HTTPS paths with controlled transports; never real providers."""

import asyncio
from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.bootstrap import research
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.policy import fail
from pib.tools.models import ToolRequest
from pib.tools.provider_authority import ProviderDiscoveryAuthority
from pib.tools.research import SearchResult, SourceToolStatus, ToolDispatchAmbiguous
from tests.capability_support import StaticCapabilities
from tests.unit.test_research_configuration import configuration

PROVIDERS = ("exa", "tavily", "parallel", "brave", "perplexity", "firecrawl")
OPERATIONS = (
    "research.search",
    "research.search.tavily",
    "research.search.parallel",
    "research.search.brave.web",
    "research.search.brave.news",
    "research.search.perplexity",
    "research.search.firecrawl",
)


def fixture(tmp_path, monkeypatch):
    config = configuration()
    record = ProviderDiscoveryAuthority(
        rights=config.discovery_rights,
        tariff_ref="synthetic-tariff-only",
        max_cost_usd=0.02,
        cost_per_unit_usd=0.001,
        fast_tariff_ref="synthetic-fast",
        fast_cost_per_unit_usd=0.0005,
    ).model_dump(mode="json")
    authority = {p: {**record} for p in PROVIDERS if p != "exa"}
    for p in authority:
        if p != "perplexity":
            authority[p]["fast_tariff_ref"] = authority[p]["fast_cost_per_unit_usd"] = None
    config = config.model_copy(update={"provider_discovery_authority": authority})
    path = tmp_path / "authority.json"
    path.write_text(config.model_dump_json())
    monkeypatch.setenv("PIB_RESEARCH_CONFIGURATION", str(path))
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    for provider in PROVIDERS:
        monkeypatch.setenv(provider.upper() + "_API_KEY", "synthetic-" + provider)

    class Controls:
        enabled = set(PROVIDERS)

        async def eligible(self):
            return [{"provider": p} for p in self.enabled]

        async def require_enabled(self, provider):
            if provider not in self.enabled:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED")

    controls = Controls()
    monkeypatch.setattr(research, "PostgresOperatorProviderControls", lambda db: controls)
    # Synthetic Admin OFF state preserves the existing source grants; no database
    # is part of this unit-level composition or provider credential exercise.
    monkeypatch.setattr(research, "PostgresCapabilities", lambda db: StaticCapabilities())
    registered = {}
    app = SimpleNamespace(
        database=Database("unpaid-not-connected"),
        model=object(),
        telemetry=object(),
        repository=SimpleNamespace(
            deployed_versions=SimpleNamespace(
                model_provider=config.program.model_provider,
                model=config.program.model,
            )
        ),
        service=SimpleNamespace(authorization=object()),
        runtime=SimpleNamespace(
            register_execution_service=lambda name, value: registered.update({name: value})
        ),
    )
    service = research.compose_research(app)
    assert service is not None
    assert service.versions.capability_versions["provider-discovery-authority"]
    return service.rights, controls, config, path


def wire_payload(request):
    row = {"url": "https://source.example/original", "title": "Synthetic original"}
    host = request.url.host
    if host == "api.exa.ai":
        return {"results": [row], "costDollars": {"total": 0.001}, "requestId": "synthetic-exa"}
    if host == "api.tavily.com":
        return {"results": [row], "usage": {"credits": 1}, "request_id": "synthetic-tavily"}
    if host == "api.parallel.ai":
        return {
            "results": [row],
            "usage": [{"name": "sku_search", "count": 1}],
            "search_id": "synthetic-parallel",
        }
    if host == "api.search.brave.com":
        return {"web": {"results": [row]}} if "/web/" in request.url.path else {"results": [row]}
    if host == "api.perplexity.ai":
        return {"results": [row], "id": "synthetic-perplexity"}
    if host == "api.firecrawl.dev":
        return {
            "success": True,
            "creditsUsed": 1,
            "data": {"web": [row]},
            "id": "synthetic-firecrawl",
        }
    raise AssertionError("Unexpected external target")


def request(tool):
    args = {"query": "public fixture", "max_results": 1}
    if tool != "research.search":
        args["options"] = {}
    return ToolRequest(
        operation_ref="synthetic-" + tool, tool_name=tool, tool_version="v0.1", arguments=args
    )


def test_all_six_families_and_seven_operations_use_current_db_enablement(tmp_path, monkeypatch):
    tools, controls, _, _ = fixture(tmp_path, monkeypatch)
    calls = []
    original = httpx.AsyncClient

    def handle(req):
        calls.append(req)
        return httpx.Response(200, json=wire_payload(req))

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)

    async def scenario():
        await tools.refresh()
        assert {c.tool_name for c in tools.discovery_catalog()} == set(OPERATIONS)
        for operation in OPERATIONS:
            response = await tools.execute(request(operation))
            result = SearchResult.model_validate(response.content)
            assert result.status == SourceToolStatus.OK
            assert response.cost_usd > 0 and not result.candidates[0].evidence_eligible
        assert len(calls) == 7
        assert calls[1].headers["authorization"] == "Bearer synthetic-tavily"
        assert calls[2].headers["x-api-key"] == "synthetic-parallel"
        assert calls[3].headers["x-subscription-token"] == "synthetic-brave"
        controls.enabled.remove("brave")
        await tools.refresh()
        assert not any(c.provider_ref == "brave" for c in tools.discovery_catalog())
        with pytest.raises(PortError):
            await tools.execute(request("research.search.brave.news"))
        assert len(calls) == 7

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "failure",
    [
        "missing",
        "expired",
        "revoked",
        "invalid-tariff",
        "changed-version",
        "invalid-exa",
        "malformed-exa",
    ],
)
def test_provider_authority_failures_are_isolated_and_never_silently_upgraded(
    tmp_path, monkeypatch, failure
):
    tools, _, config, path = fixture(tmp_path, monkeypatch)
    data = config.model_dump(mode="json")
    if failure == "missing":
        del data["provider_discovery_authority"]["brave"]
    elif failure == "expired":
        data["provider_discovery_authority"]["brave"]["rights"]["expires_at"] = (
            config.program.expires_at - timedelta(days=2)
        ).isoformat()
    elif failure == "revoked":
        data["provider_discovery_authority"]["brave"]["rights"]["allow_metadata_retention"] = False
    elif failure == "invalid-tariff":
        data["provider_discovery_authority"]["brave"]["cost_per_unit_usd"] = -1
    elif failure == "changed-version":
        data["provider_discovery_authority"]["brave"]["tariff_ref"] = "unreviewed-successor"
    elif failure == "malformed-exa":
        data["discovery_rights"] = {"expires_at": "invalid-date"}
    else:
        data["discovery_rights"] = None
    changed = research.ResearchConfiguration.model_validate(data)
    path.write_text(changed.model_dump_json())

    async def scenario():
        await tools.refresh()
        assert tools.ready()
        offered = {c.provider_ref for c in tools.discovery_catalog()}
        affected = "exa" if failure in {"invalid-exa", "malformed-exa"} else "brave"
        assert affected not in offered
        assert "tavily" in offered and "firecrawl" in offered
        assert tools.catalog()[1]  # Unrelated licensed original inspection remains available.

    asyncio.run(scenario())


def test_old_authority_serialization_and_legacy_financial_scope_remain_unchanged():
    old = configuration()
    assert "provider_discovery_authority" not in old.model_dump(mode="json")
    assert research.ResearchConfiguration.model_validate_json(old.model_dump_json()) == old


@pytest.mark.parametrize("operation", OPERATIONS)
def test_timeout_of_each_composed_provider_retains_ambiguous_attempt(
    tmp_path, monkeypatch, operation
):
    tools, _, _, _ = fixture(tmp_path, monkeypatch)
    original = httpx.AsyncClient
    calls = []

    def handle(req):
        calls.append(req)
        raise httpx.ReadTimeout("synthetic timeout")

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(tools.execute(request(operation)))
    assert len(calls) == 1
