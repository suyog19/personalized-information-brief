"""Unpaid operation admission tests, separate from the pending display contract."""

import asyncio
import itertools
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
    SourceDenied,
)
from pib.application.capabilities import CapabilitySettings
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.policy import fail
from pib.tools.models import ToolRequest
from pib.tools.research import InspectRequest
from tests.unit.test_research_source_tools import NOW, page, public_dns, source_grant


def reader(**flags):
    return SimpleNamespace(current=AsyncMock(return_value=CapabilitySettings(**flags)))


@pytest.mark.parametrize("topic", ["agentic-ai", "marine-ecology"])
@pytest.mark.parametrize("values", tuple(itertools.product((False, True), repeat=3)))
def test_all_eight_independent_operation_combinations_without_host_grants(topic, values):
    async def scenario():
        capabilities = reader(
            **dict(
                zip(
                    (
                        "allow_fetch_all_public",
                        "allow_inspect_all_public",
                        "allow_store_all_public",
                    ),
                    values,
                    strict=True,
                )
            )
        )
        inspector = PublicSourceInspector(lambda: (), clock=lambda: NOW, capabilities=capabilities)
        for operation, allowed in zip(("fetch", "inspect", "store"), values, strict=True):
            url = f"https://unlisted.example/{topic}"
            if allowed:
                permit = await inspector.operation_permission(url, operation)
                assert permit.basis == "ADMIN_PUBLIC"
                assert str(permit.source_url) == url and permit.operation == operation
                assert permit.admin_settings_version == 0
                assert "license" not in permit.model_dump_json()
                assert "*" not in str(permit.source_url)
            else:
                with pytest.raises(SourceDenied):
                    await inspector.operation_permission(url, operation)

    asyncio.run(scenario())


def test_default_off_falls_back_to_original_documented_source_authority():
    async def scenario():
        grant = source_grant()
        inspector = PublicSourceInspector(lambda: (grant,), clock=lambda: NOW)
        for operation in ("fetch", "inspect", "store"):
            permit = await inspector.operation_permission("https://source.example/doc", operation)
            assert permit.basis == "SOURCE_RIGHTS" and permit.authorization_ref == grant.rights_ref
            assert permit.admin_settings_version is None
        with pytest.raises(SourceDenied):
            await inspector.operation_permission("https://unlisted.example/doc", "fetch")

    asyncio.run(scenario())


@pytest.mark.parametrize("field", ["expires_at", "retention_until"])
def test_expired_authority_is_not_upgraded_by_admin_but_valid_replacement_still_works(field):
    async def scenario():
        expired = source_grant().model_copy(update={field: NOW})
        grants = [expired]
        inspector = PublicSourceInspector(
            lambda: tuple(grants),
            clock=lambda: NOW,
            capabilities=reader(
                allow_fetch_all_public=True,
                allow_inspect_all_public=True,
                allow_store_all_public=True,
            ),
        )
        for operation in ("fetch", "inspect", "store"):
            with pytest.raises(SourceDenied, match="expired"):
                await inspector.operation_permission("https://source.example/doc", operation)
        grants.append(source_grant().model_copy(update={"attribution_notice": None}))
        for operation in ("fetch", "inspect", "store"):
            with pytest.raises(SourceDenied, match="expired"):
                await inspector.operation_permission("https://source.example/doc", operation)
        replacement = source_grant().model_copy(update={"rights_ref": "rights:replacement"})
        grants.append(replacement)
        inspector.capabilities = reader()
        for operation in ("fetch", "inspect", "store"):
            permission = await inspector.operation_permission(
                "https://source.example/doc", operation
            )
            assert permission.basis == "SOURCE_RIGHTS"
            assert permission.authorization_ref == replacement.rights_ref
        assert inspector.grant_for("https://source.example/doc") == replacement
        assert grants[0] == expired

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "field,denied",
    [
        ("allow_fetch", ("fetch", "inspect")),
        ("allow_retain", ("store",)),
    ],
)
def test_explicit_restrictions_and_expiry_win_over_global_permission(field, denied):
    async def scenario():
        grant = source_grant().model_copy(
            update={field: False if field.startswith("allow") else NOW}
        )
        capabilities = reader(
            allow_fetch_all_public=True, allow_inspect_all_public=True, allow_store_all_public=True
        )
        # A broader positive entry must not override a matching explicit restriction.
        grant = grant.model_copy(update={"path_prefix": "/restricted"})
        inspector = PublicSourceInspector(
            lambda: (source_grant(), grant), clock=lambda: NOW, capabilities=capabilities
        )
        for operation in denied:
            with pytest.raises(SourceDenied, match="Explicit source restriction"):
                await inspector.operation_permission(
                    "https://source.example/restricted/doc", operation
                )
        permit = await inspector.operation_permission("https://source.example/other", "fetch")
        assert permit.basis == "SOURCE_RIGHTS"

    asyncio.run(scenario())


def test_permissions_do_not_fabricate_passage_display_or_licensed_evidence():
    async def scenario():
        grant = source_grant().model_copy(update={"allow_display": False})
        inspector = PublicSourceInspector(
            lambda: (grant,),
            clock=lambda: NOW,
            capabilities=reader(
                allow_fetch_all_public=True,
                allow_inspect_all_public=True,
                allow_store_all_public=True,
            ),
            transport=httpx.MockTransport(page),
            resolver=public_dns,
        )
        for operation in ("fetch", "inspect", "store"):
            await inspector.operation_permission("https://source.example/doc", operation)
        result = await inspector.inspect(
            InspectRequest(url="https://source.example/doc"), "test:op"
        )
        assert result.status == "OK" and result.observation is not None
        assert result.display_excerpt is False
        assert result.license_url == grant.license_url and result.rights_ref == grant.rights_ref

    asyncio.run(scenario())


def test_database_failure_and_effective_disable_prevent_network_dispatch():
    async def scenario():
        calls = []
        capabilities = reader(allow_fetch_all_public=True)
        inspector = PublicSourceInspector(
            lambda: (),
            capabilities=capabilities,
            transport=httpx.MockTransport(lambda request: calls.append(request)),
            resolver=public_dns,
            clock=lambda: NOW,
        )
        async with httpx.AsyncClient(transport=inspector.transport) as client:
            capabilities.current.side_effect = fail(
                ErrorCategory.PERSISTENCE_UNAVAILABLE, "test_db_down"
            )
            with pytest.raises(PortError, match="test_db_down"):
                await inspector._get(client, "https://unlisted.example/doc")
            capabilities.current.side_effect = None
            capabilities.current.return_value = CapabilitySettings()
            with pytest.raises(SourceDenied):
                await inspector._get(client, "https://unlisted.example/doc")
        assert calls == []

    asyncio.run(scenario())


@pytest.mark.parametrize("boundary", ["dns", "response"])
def test_disable_during_fetch_rechecks_before_dispatch_and_before_releasing_bytes(boundary):
    async def scenario():
        capabilities = reader(allow_fetch_all_public=True)
        calls = []

        async def dns(host):
            if boundary == "dns":
                capabilities.current.return_value = CapabilitySettings()
            return await public_dns(host)

        def handler(request):
            calls.append(str(request.url))
            capabilities.current.return_value = CapabilitySettings()
            return httpx.Response(200, text="Unretained source text")

        inspector = PublicSourceInspector(
            lambda: (),
            capabilities=capabilities,
            transport=httpx.MockTransport(handler),
            resolver=dns,
            clock=lambda: NOW,
        )
        async with httpx.AsyncClient(transport=inspector.transport) as client:
            with pytest.raises(SourceDenied):
                await inspector._get(client, "https://unlisted.example/doc")
        assert len(calls) == (1 if boundary == "response" else 0)

    asyncio.run(scenario())


@pytest.mark.parametrize("field", ["allow_fetch", "allow_retain", "allow_display", "expires_at"])
def test_new_explicit_restriction_fences_cached_replay_and_retained_content(field):
    async def scenario():
        grants = [source_grant()]
        inspector = PublicSourceInspector(
            lambda: tuple(grants),
            clock=lambda: NOW,
            capabilities=reader(
                allow_fetch_all_public=True,
                allow_inspect_all_public=True,
                allow_store_all_public=True,
            ),
            transport=httpx.MockTransport(page),
            resolver=public_dns,
        )
        provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector)
        request = ToolRequest(
            operation_ref="source:cached",
            tool_name="research.inspect",
            tool_version="v0.1",
            arguments={"url": "https://source.example/restricted/doc"},
        )
        cached = await provider.execute(request)
        assert cached.content["status"] == "OK"
        from pib.tools.research import InspectionResult

        observation = InspectionResult.model_validate(cached.content).observation
        assert observation is not None
        if field == "expires_at":
            grants[0] = grants[0].model_copy(update={"expires_at": NOW})
        else:
            grants.append(
                source_grant().model_copy(
                    update={
                        "rights_ref": "restriction:current",
                        "path_prefix": "/restricted",
                        field: False,
                    }
                )
            )
        with pytest.raises(SourceDenied):
            await provider.revalidate(request, cached)
        with pytest.raises(SourceDenied):
            await provider.revalidate_observation(observation)
        with pytest.raises(SourceDenied):
            provider.check_source_lineage(
                (str(observation.source_url),), (observation.source_origin_ref,)
            )
        fresh = await provider.execute(request.model_copy(update={"operation_ref": "source:new"}))
        if field == "allow_display":
            assert fresh.content["status"] == "OK" and fresh.content["display_excerpt"] is False
        else:
            assert fresh.content["status"] == "DENIED" and fresh.content["observation"] is None

    asyncio.run(scenario())
