"""DEV originals survive every downstream rejection; no live provider calls."""

import asyncio
import hashlib

import httpx
import pytest

from pib.core.errors import PortError
from pib.model.execution_trace import ExecutionTraceService, flush_trace, install, prepare_trace
from tests.unit.test_execution_trace import Sink, context


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
@pytest.mark.parametrize(
    "status,raw",
    [
        (200, b'{ "usage": {"input_tokens":3}, "unrecognized":true }\n'),
        (200, b"not-json\xff\x00\n"),
        (400, b'{ "error": {"message":"synthetic rejected provider request"} }\n'),
    ],
)
def test_exact_requests_and_unvalidated_error_response_bytes(monkeypatch, provider, status, raw):
    if provider == "openai":
        from tests.integration.test_openai_adapter import FixtureOutput, make_adapter, request

        model, calls = make_adapter(monkeypatch, lambda _: httpx.Response(status, content=raw))
        output_type = FixtureOutput
    else:
        from tests.unit.test_anthropic_model import Output, adapter, transport
        from tests.unit.test_operator_model_dispatch import request

        calls = transport(monkeypatch, httpx.Response(status, content=raw))
        model, output_type = adapter(), Output
    sink = Sink()
    install(ExecutionTraceService(sink))

    async def exercise():
        try:
            with context(deferred=True):
                await prepare_trace()
                with pytest.raises((PortError, ValueError, AttributeError, TypeError)):
                    await model.generate(request(), output_type)
                await flush_trace()
        finally:
            if hasattr(model, "aclose"):
                await model.aclose()

    try:
        asyncio.run(exercise())
    finally:
        install(None)
    outbound, inbound = [e for _, e in sink.events]
    assert len(calls) == 1 and outbound["artifact"] == calls[0].content
    assert outbound["representation"] == "http-request-body"
    assert inbound["artifact"] == raw and inbound["sha256"] == hashlib.sha256(raw).hexdigest()
    assert outbound["capture_status"] == inbound["capture_status"] == "COMPLETE"
    assert b"test-secret" not in outbound["artifact"]
    assert b"synthetic-credential" not in outbound["artifact"]


@pytest.mark.parametrize("by_keyword", [False, True])
def test_background_privacy_admission_without_runtime_or_http_context_is_captured(by_keyword):
    from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
    from pib.identity.models import Principal
    from pib.model.execution_trace import model_call_context, trace
    from pib.model.models import ModelResponse, ModelUsage
    from pib.persistence.models import ConversationEvidence

    class RecordingSink(Sink):
        async def record(self, invocation, event):
            assert invocation.principal.user_id == "synthetic-background-owner"
            assert invocation.execution_kind == "APPLICATION"
            assert invocation.conversation_id == "synthetic:conversation"
            await super().record(invocation, event)

    class Model:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            with model_call_context(request):
                await trace("REQUEST", artifact=request.input_json.encode())
                await trace("RESPONSE", artifact=b'{"decision":"DENY","minimized_excerpt":""}')
            return ModelResponse(
                output={"decision": "DENY", "minimized_excerpt": ""},
                provider="synthetic",
                model="synthetic",
                usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0),
            )

    async def exercise():
        sink, model = RecordingSink(), Model()
        policy = LocalKnowledgePrivacy(model)
        policy.trace_service = ExecutionTraceService(sink)
        owner = Principal(user_id="synthetic-background-owner")
        evidence = ConversationEvidence(
            evidence_ref="synthetic:evidence",
            role="user",
            conversation_id="synthetic:conversation",
            original_expression="I follow astronomy.",
        )
        first = (
            await policy.sanitize(principal=owner, evidence=evidence)
            if by_keyword
            else await policy.sanitize(owner, evidence)
        )
        assert first is None
        assert model.calls == 1 and len(sink.events) == 2
        assert all(event["capture_status"] == "COMPLETE" for _, event in sink.events)
        assert sink.events[-1][1]["artifact"] == b'{"decision":"DENY","minimized_excerpt":""}'
        assert await policy.sanitize(owner, evidence) is None
        assert model.calls == 1  # Diagnostics cannot turn a cache hit into another paid call.

    asyncio.run(exercise())


def test_separate_legacy_privacy_and_sanitizer_receive_the_same_trace_service(monkeypatch):
    from types import SimpleNamespace

    from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
    from pib.adapters.postgres.database import Database
    from pib.bootstrap import local_knowledge_configuration as composition

    privacy, sanitizer = LocalKnowledgePrivacy(None), LocalKnowledgePrivacy(None)
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "synthetic-policy")
    for key in (
        "PIB_NARRATIVE_PRIVACY_DIAGNOSTICS",
        "PIB_LOCAL_KNOWLEDGE_AUTHORITY",
        "PIB_KNOWLEDGE_RESTORE_EPOCH",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(
        composition,
        "import_module",
        lambda _: SimpleNamespace(privacy=privacy, sanitizer=sanitizer),
    )
    configured = composition.load_local_knowledge_configuration(Database("unused-synthetic"))
    assert configured.privacy is privacy and configured.sanitizer is sanitizer
    assert privacy.trace_service is not None and privacy.trace_service is sanitizer.trace_service


def test_response_observation_failure_cannot_replace_a_successful_provider_result(monkeypatch):
    from unittest.mock import AsyncMock

    from openai.types.responses import Response

    from tests.integration.test_openai_adapter import (
        FixtureOutput,
        make_adapter,
        request,
        response_body,
    )

    model, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=response_body()))

    class Unobservable:
        @property
        def content(self):
            raise RuntimeError("synthetic observation fault")

        def parse(self):
            body = response_body()
            body.update(parallel_tool_calls=False, tool_choice="auto", tools=[])
            body["usage"]["input_tokens_details"]["cache_write_tokens"] = 0
            return Response.model_validate(body)

    monkeypatch.setattr(
        model._client.responses.with_raw_response, "create", AsyncMock(return_value=Unobservable())
    )
    sink = Sink()
    install(ExecutionTraceService(sink))

    async def exercise():
        try:
            with context(deferred=True):
                await prepare_trace()
                result = await model.generate(request(), FixtureOutput)
                await flush_trace()
                assert result.output == {"value": "fixture"}
        finally:
            await model.aclose()

    try:
        asyncio.run(exercise())
    finally:
        install(None)
    assert sink.events[0][1]["capture_status"] == "CAPTURE_FAILED"
    assert calls == []  # SDK transport is replaced; no network/provider operation was made.
