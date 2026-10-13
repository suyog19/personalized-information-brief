"""Registered execution routing through the existing domain-neutral Runtime port."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.models import HumanInputResponse, ResourceLimits, ResumeRequest, StartRequest
from pib.runtime.policy import fail


def adapter():
    # No Dapr client instantiated: only routing is under unit test.
    value = object.__new__(DaprAgentRuntimeAdapter)
    default = SimpleNamespace(
        start=AsyncMock(return_value="intent-start"),
        resume=AsyncMock(return_value="intent-resume"),
        advance=AsyncMock(return_value={"status": "INTENT"}),
        _authorize=AsyncMock(),
        repository=SimpleNamespace(get=AsyncMock(), load_for_worker=AsyncMock()),
    )
    research = SimpleNamespace(
        start=AsyncMock(return_value="research-start"),
        resume=AsyncMock(return_value="research-resume"),
        advance=AsyncMock(return_value={"status": "RESEARCH"}),
    )
    value.service = default
    value.execution_services = {}
    value._try_reconcile = AsyncMock()
    value.register_execution_service("research-agent-v0.1", research)
    return value, default, research


def start_request(definition="research-agent-v0.1"):
    return StartRequest(
        agent_run_id="run1",
        principal=Principal(user_id="owner"),
        agent_definition=definition,
        idempotency_key="start1",
        input={},
        versions=deployed_versions("test", "test"),
        limits=ResourceLimits(),
    )


def resume_request():
    return ResumeRequest(
        agent_run_id="run1",
        principal=Principal(user_id="owner"),
        idempotency_key="resume1",
        expected_revision=1,
        expected_versions=deployed_versions("test", "test"),
        response=HumanInputResponse(
            interaction_ref="interaction1",
            evidence_ref="evidence1",
            input_schema_version="v0.1",
            payload={},
        ),
    )


def test_registered_start_routes_to_research_and_keeps_default_agent_start():
    value, default, research = adapter()
    request = start_request()
    assert asyncio.run(value.start(request)) == "research-start"
    research.start.assert_awaited_once_with(request)
    default.start.assert_not_awaited()
    intent = start_request("intent-formation-v0.1")
    assert asyncio.run(value.start(intent)) == "intent-start"
    default.start.assert_awaited_once_with(intent)
    assert value._try_reconcile.await_count == 2


def test_registered_resume_authorizes_before_persisted_dispatch():
    value, default, research = adapter()
    authorized = []

    async def authorize(*args):
        authorized.append(True)

    async def owned_get(*args):
        assert authorized
        return SimpleNamespace(agent_definition="research-agent-v0.1")

    default._authorize.side_effect = authorize
    default.repository.get.side_effect = owned_get
    request = resume_request()
    assert asyncio.run(value.resume(request)) == "research-resume"
    research.resume.assert_awaited_once_with(request)
    default.resume.assert_not_awaited()


def test_denied_resume_cannot_read_dispatch_metadata_or_call_registered_service():
    value, default, research = adapter()
    default._authorize.side_effect = fail(ErrorCategory.AUTHORIZATION_DENIED, "DENIED")
    with pytest.raises(PortError):
        asyncio.run(value.resume(resume_request()))
    default.repository.get.assert_not_awaited()
    research.resume.assert_not_awaited()
    value._try_reconcile.assert_not_awaited()


def test_worker_advance_uses_persisted_definition_and_registration_is_not_replaceable():
    value, default, research = adapter()
    default.repository.load_for_worker.return_value = SimpleNamespace(
        agent_definition="research-agent-v0.1"
    )
    assert asyncio.run(value.advance("run1")) == {"status": "RESEARCH"}
    research.advance.assert_awaited_once_with("run1")
    default.advance.assert_not_awaited()
    with pytest.raises(ValueError, match="already registered"):
        value.register_execution_service("research-agent-v0.1", default)
