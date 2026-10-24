"""Global admission drives actual adapter acquisition through controlled transports."""

import asyncio
import itertools
from datetime import UTC, datetime, timedelta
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
from pib.tools.models import ToolRequest
from pib.tools.research import InspectRequest
from tests.unit.test_research_source_tools import public_dns, source_grant

NOW = datetime.now(UTC)


def page(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(
        200,
        headers={"content-type": "text/plain"},
        text=(
            "Controlled original public source material "
            "for bounded independent evidence evaluation."
        ),
    )


def prepared(values=(True, True, True), handler=page):
    settings = CapabilitySettings(
        **dict(
            zip(
                ("allow_fetch_all_public", "allow_inspect_all_public", "allow_store_all_public"),
                values,
                strict=True,
            )
        )
    )
    reader = SimpleNamespace(current=AsyncMock(return_value=settings))
    grants = []
    calls = []

    def transport(request):
        calls.append(str(request.url))
        return handler(request)

    inspector = PublicSourceInspector(
        lambda: tuple(grants),
        clock=lambda: NOW,
        capabilities=reader,
        retention_until=lambda: NOW + timedelta(hours=2),
        resolver=public_dns,
        transport=httpx.MockTransport(transport),
    )
    return inspector, reader, grants, calls


@pytest.mark.parametrize("topic", ["agentic-ai", "marine-ecology"])
@pytest.mark.parametrize("values", tuple(itertools.product((False, True), repeat=3)))
def test_unlisted_acquisition_all_eight_combinations_and_topics(values, topic):
    async def scenario():
        inspector, reader, _, calls = prepared(values)
        result = await inspector.inspect(
            InspectRequest(url=f"https://unlisted.example/{topic}"), "source:matrix"
        )
        if all(values):
            assert result.status == "OK" and result.observation.excerpt
            assert result.display_excerpt is False and result.license_url is None
            assert result.retention_until == NOW + timedelta(hours=2)
            assert len(result.operation_permissions) == 3
            assert {p.operation for p in result.operation_permissions} == {
                "fetch",
                "inspect",
                "store",
            }
            assert all(p.basis == "ADMIN_PUBLIC" for p in result.operation_permissions)
            assert result.observation.source_origin_ref == result.rights_ref
            assert "*" not in result.model_dump_json()
            reader.current.return_value = CapabilitySettings(version=1)
            # Historical evidence remains retained under its original bounded permit.
            provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector)
            await provider.revalidate_observation(
                result.observation, display=False, permissions=result.operation_permissions
            )
            with pytest.raises(SourceDenied):
                await provider.revalidate(
                    ToolRequest(
                        operation_ref="source:matrix",
                        tool_name="research.inspect",
                        tool_version="v0.1",
                        arguments={"url": f"https://unlisted.example/{topic}"},
                    ),
                    SimpleNamespace(content=result.model_dump(mode="json")),
                )
        else:
            assert result.status == "DENIED" and result.observation is None
            assert (
                calls == []
            )  # No source text can enter any durable tool path without store authority.

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "failure", ["robots", "redirect-private", "paywall", "dns-private", "expiry", "explicit-denial"]
)
def test_global_switches_preserve_actual_source_protections(failure):
    async def scenario():
        def handler(request):
            if failure == "robots" and request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nDisallow: /")
            if failure == "redirect-private" and request.url.path != "/robots.txt":
                return httpx.Response(302, headers={"Location": "https://127.0.0.1/private"})
            if failure == "paywall" and request.url.path != "/robots.txt":
                return httpx.Response(401)
            return page(request)

        inspector, _, grants, calls = prepared(handler=handler)
        if failure == "dns-private":
            inspector.resolver = AsyncMock(return_value=("127.0.0.1",))
        elif failure == "expiry":
            inspector.retention_until = lambda: NOW
        elif failure == "explicit-denial":
            grants.append(
                source_grant("unlisted.example").model_copy(
                    update={
                        "expires_at": NOW + timedelta(days=1),
                        "retention_until": NOW + timedelta(days=1),
                        "allow_retain": False,
                    }
                )
            )
        result = await inspector.inspect(
            InspectRequest(url="https://unlisted.example/doc"), "source:safety"
        )
        assert result.status != "OK" and result.observation is None
        if failure in {"expiry", "explicit-denial", "dns-private"}:
            assert calls == []

    asyncio.run(scenario())


def test_source_configuration_can_be_empty_without_fabricated_scope_or_positive_gate():
    from pib.runtime.policy import fingerprint
    from tests.unit.test_research_configuration import configuration

    value = configuration()
    value = value.model_copy(
        update={
            "source_rights": (),
            "program": value.program.model_copy(update={"source_policy_ref": fingerprint([])}),
        }
    )
    assert value.valid()


def test_global_internal_privacy_boundary_is_not_a_licence_or_display_grant():
    from pib.adapters.postgres.research_content import inspection_permit
    from pib.memory.task_privacy import public_research_boundary

    async def scenario():
        inspector, _, _, _ = prepared()
        result = await inspector.inspect(
            InspectRequest(url="https://unlisted.example/doc"), "source:privacy"
        )
        permit = inspection_permit(result)
        assert permit.license_url is None and permit.display_excerpt is False
        boundary = public_research_boundary(result.observation, permit, internal=True)
        assert boundary.classification == "PUBLIC_RESEARCH"
        with pytest.raises(ValueError):
            public_research_boundary(result.observation, permit)

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "code", ["RESEARCH_CONTENT_STORAGE_DENIED", "RESEARCH_CAPABILITY_DISABLED"]
)
def test_storage_veto_propagates_after_known_cost_settlement(monkeypatch, code):
    from pib.bootstrap.research_execution import ResearchBudgetOperations
    from pib.core.errors import ErrorCategory, PortError
    from pib.runtime.policy import fail
    from pib.runtime.records import RuntimeOperationRecord
    from tests.unit.test_research_dialogue_execution import fixture

    async def scenario():
        _, launch, *_ = fixture(monkeypatch)
        denied = fail(ErrorCategory.AUTHORIZATION_DENIED, code)
        repository = SimpleNamespace(finish_operation=AsyncMock(side_effect=[denied, None]))
        sessions = SimpleNamespace(settle=AsyncMock(), event=AsyncMock())
        wrapper = ResearchBudgetOperations(repository, sessions, launch, SimpleNamespace())
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="tool:storage-race",
            kind="TOOL",
            status="SUCCEEDED",
            attempt_count=1,
            request_fingerprint="original-identity",
            result={"content": "controlled source text"},
            attribution={"provider": "controlled", "financial_outcome": "KNOWN"},
        )
        with pytest.raises(PortError, match=code):
            await wrapper.finish_operation(launch.start.principal, operation, {"cost_usd": 0.006})
        persisted = repository.finish_operation.call_args.args[1]
        assert persisted.status == "FAILED" and persisted.result is None
        assert persisted.request_fingerprint == operation.request_fingerprint
        assert persisted.attribution == operation.attribution
        sessions.settle.assert_awaited_once_with(
            launch.start.principal, launch, operation.operation_ref, 0.006
        )
        assert sessions.event.call_args.args[2].data["status"] == "FAILED"

    asyncio.run(scenario())
