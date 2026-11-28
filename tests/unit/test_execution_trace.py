"""Independent synthetic transport comparisons; no provider requests or private data."""

import ast
import asyncio
import json
from pathlib import Path

import httpx
import pytest

from pib.identity.models import Principal
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    flush_trace,
    install,
    invocation_context,
    prepare_trace,
    trace,
)
from tests.unit.test_anthropic_model import Output, adapter, payload, transport
from tests.unit.test_operator_model_dispatch import request


class Sink:
    def __init__(self):
        self.events = []
        self.on = True
        self.fail = False

    async def enabled(self):
        return self.on

    async def record(self, invocation, event):
        if self.fail:
            raise RuntimeError("sensitive exception must never escape")
        self.events.append((invocation.trace_id, dict(event)))


def context(*, deferred=False):
    return invocation_context(
        Invocation(
            Principal(user_id="synthetic-trace-owner"),
            "run:synthetic",
            "conversation:synthetic",
            "operation:synthetic",
            "prompt:v1",
            "schema:v1",
            defer_io=deferred,
        )
    )


@pytest.fixture(autouse=True)
def reset():
    install(None)
    yield
    install(None)


@pytest.mark.parametrize("deferred", [False, True])
def test_anthropic_capture_matches_independent_transport_after_projection(monkeypatch, deferred):
    sink = Sink()
    install(ExecutionTraceService(sink))
    response = httpx.Response(200, json=payload())
    calls = transport(monkeypatch, response)

    async def exercise():
        with context(deferred=deferred):
            await prepare_trace()
            await adapter().generate(request(), Output)
            await flush_trace()

    asyncio.run(exercise())
    outbound, inbound = [e for _, e in sink.events]
    assert outbound["artifact"] == calls[0].content
    assert inbound["artifact"] == response.content
    assert outbound["capture_status"] == inbound["capture_status"] == "COMPLETE"
    assert b"synthetic-credential" not in outbound["artifact"]


@pytest.mark.parametrize("block", ["thinking", "redacted_thinking"])
@pytest.mark.parametrize("deferred", [False, True])
def test_thinking_and_redacted_thinking_retained_exactly(monkeypatch, block, deferred):
    sink = Sink()
    install(ExecutionTraceService(sink))
    data = payload(
        content=[
            {"type": "text", "text": '{"answer":"ok"}'},
            {"type": block, "thinking": "prohibited"},
        ]
    )
    transport(monkeypatch, httpx.Response(200, json=data))

    async def exercise():
        with context(deferred=deferred):
            await prepare_trace()
            result = await adapter().generate(request(), Output)
            assert result.output == {"answer": "ok"}
            await flush_trace()

    asyncio.run(exercise())
    outbound, inbound = [e for _, e in sink.events]
    assert outbound["capture_status"] == "COMPLETE"
    assert inbound["capture_status"] == "COMPLETE"
    assert json.loads(inbound["artifact"]) == data


def test_disabled_policy_failure_and_no_response_are_distinct_and_nonblocking():
    sink = Sink()
    service = ExecutionTraceService(sink)
    install(service)

    async def exercise():
        with context():
            await trace("REQUEST", artifact={"input": "secret"}, credential="secret")
            sink.on = False
            await trace("RESPONSE", artifact={"output": "ok"})
            sink.on = True
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            sink.fail = True
            await trace("RESPONSE", artifact={"output": "private"})

    asyncio.run(exercise())
    assert [e.get("capture_status") for _, e in sink.events] == [
        "COMPLETE",
        "DISABLED",
        None,
    ]
    assert sink.events[-1][1]["financial_exposure"] == "UNKNOWN"
    assert service.capture_failures == 1


def test_large_payloads_and_concurrent_calls_are_complete_and_task_local():
    sink = Sink()
    install(ExecutionTraceService(sink, timeout_seconds=10))
    text = "long synthetic input ÃƒÆ’Ã…Â½Ãƒâ€šÃ‚Â»\n" * 100000

    async def one(index):
        with context():
            await trace("REQUEST", artifact={"input": text, "index": index})

    async def exercise():
        await asyncio.gather(*(one(i) for i in range(8)))

    asyncio.run(exercise())
    assert len({identity for identity, _ in sink.events}) == 8
    assert {json.loads(e["artifact"])["index"] for _, e in sink.events} == set(range(8))
    assert all(json.loads(e["artifact"])["input"] == text for _, e in sink.events)


def test_agents_and_provider_hooks_do_not_own_trace_policy_or_sinks():
    for path in Path("src/pib/agents").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "execution_trace" not in text and "llm_trace" not in text
    for path in [
        Path("src/pib/adapters/model/anthropic.py"),
        Path("src/pib/adapters/openai/model.py"),
    ]:
        text = path.read_text(encoding="utf-8")
        assert "PostgresExecutionTrace" not in text and "llm_trace_settings" not in text
        assert "ExecutionTraceService(" not in text


def test_supported_production_model_transports_cannot_bypass_trace_hooks():
    transports = {
        "adapters/openai/model.py",
        "adapters/model/anthropic.py",
        "adapters/model/gemini.py",
        "adapters/model/openai_compatible.py",
    }
    vendor_roots = {"openai", "anthropic", "litellm", "cohere", "mistralai", "google.genai"}
    http_roots = {"httpx", "requests", "aiohttp", "urllib.request"}
    for path in Path("src/pib").rglob("*.py"):
        relative = path.relative_to("src/pib").as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                modules.add(node.module or "")
        if any(any(m == v or m.startswith(v + ".") for v in vendor_roots) for m in modules):
            assert relative in transports, f"Uninstrumented vendor entrypoint: {relative}"
        http_bindings = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                http_bindings.update(
                    alias.asname or alias.name.split(".")[0]
                    for alias in node.names
                    if alias.name in http_roots
                )
            elif isinstance(node, ast.ImportFrom) and node.module in http_roots:
                http_bindings.update(alias.asname or alias.name for alias in node.names)
        for node in ast.walk(tree):
            is_model = isinstance(node, ast.ClassDef) and any(
                isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                and child.name == "generate"
                for child in node.body
            )
            if is_model and any(
                isinstance(child, ast.Name) and child.id in http_bindings
                for child in ast.walk(node)
            ):
                assert relative in transports, f"Direct model HTTP bypass: {relative}"
        if relative in transports:
            events = {
                node.args[0].value
                for node in ast.walk(tree)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "trace"
                and node.args
                and isinstance(node.args[0], ast.Constant)
            }
            assert {"NO_RESPONSE_RECEIVED"} <= events
            assert any(
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "capture_request"
                for n in ast.walk(tree)
            )
            assert any(
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "capture_response"
                for n in ast.walk(tree)
            )
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "RuntimeService"
            ):
                assert any(k.arg == "trace_service" for k in node.keywords), relative


@pytest.mark.parametrize("deferred", [False, True])
def test_openai_capture_matches_submitted_sdk_arguments_and_envelope(monkeypatch, deferred):
    from tests.integration.test_openai_adapter import (
        FixtureOutput,
        make_adapter,
        response_body,
    )
    from tests.integration.test_openai_adapter import (
        request as openai_request,
    )

    sink = Sink()
    install(ExecutionTraceService(sink))
    body = response_body()
    model, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=body))

    async def exercise():
        try:
            with context(deferred=deferred):
                await prepare_trace()
                await model.generate(openai_request(), FixtureOutput)
                await flush_trace()
        finally:
            await model.aclose()

    asyncio.run(exercise())
    outbound, inbound = [e for _, e in sink.events]
    submitted = json.loads(calls[0].content)
    arguments = json.loads(outbound["artifact"])
    assert outbound["artifact"] == calls[0].content
    assert arguments == submitted
    received = json.loads(inbound["artifact"])
    assert all(received[k] == v for k, v in body.items())


def test_new_capability_call_through_common_gateway_needs_no_call_site_logging(monkeypatch):
    from tests.integration.test_openai_adapter import FixtureOutput, make_adapter, response_body
    from tests.unit.test_guarded_model_accounting import build

    sink = Sink()
    install(ExecutionTraceService(sink))
    gateway, req, _, _, _ = build()
    adapter_model, submitted = make_adapter(
        monkeypatch, lambda _: httpx.Response(200, json=response_body())
    )
    gateway.provider = adapter_model
    req = req.model_copy(
        update={"operation_ref": "new-capability:operation", "prompt_version": "new-capability:v1"}
    )

    async def new_capability():
        # A new semantic call site uses the existing ModelPort only.
        return await gateway.generate(req, FixtureOutput)

    async def exercise():
        try:
            assert (await new_capability()).output == {"value": "fixture"}
        finally:
            await adapter_model.aclose()

    asyncio.run(exercise())
    assert len(submitted) == 1
    assert len([event for _, event in sink.events if event["event"] == "REQUEST"]) == 1
    assert len([event for _, event in sink.events if event["event"] == "RESPONSE"]) == 1


@pytest.mark.parametrize("preserve_receipt", [False, True])
def test_existing_semantic_policy_veto_retains_diagnostic_originals(preserve_receipt):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.core.errors import PortError
    from pib.memory.user_knowledge import KnowledgeDenied
    from pib.model.guarded import RevalidatingModel
    from pib.model.models import ModelResponse, ModelUsage

    sink = Sink()
    service = ExecutionTraceService(sink)
    req = request()
    response = ModelResponse(
        output={"answer": "Unapproved sensitive narrative"},
        provider="synthetic",
        model="synthetic",
        usage=ModelUsage(input_tokens=2, output_tokens=3, cost_usd=0.01),
    )

    async def provider(*args):
        await trace("REQUEST", artifact={"input": "Previously admitted context"})
        await trace("RESPONSE", artifact={"output": "Unapproved sensitive narrative"})
        return response

    async def deny(result):
        raise KnowledgeDenied("Synthetic independent privacy veto")

    guarded = RevalidatingModel(
        SimpleNamespace(generate=provider),
        AsyncMock(),
        screen=deny,
        preserve_receipt=preserve_receipt,
    )

    async def exercise():
        outer = Invocation(
            Principal(user_id="synthetic"),
            "run:synthetic",
            "conversation:synthetic",
            req.operation_ref,
            "prompt:v1",
            "schema:v1",
            recorder=service,
            attempt=1,
            defer_io=True,
        )
        with invocation_context(outer):
            await prepare_trace()
            with pytest.raises((KnowledgeDenied, PortError)) as caught:
                await guarded.generate(req, Output)
            if preserve_receipt:
                assert caught.value.error.model_execution.cost_usd == 0.01
                assert caught.value.error.model_execution.phase == "AFTER_RESPONSE"
            await flush_trace()

    asyncio.run(exercise())
    outbound, inbound = [event for _, event in sink.events]
    assert outbound["capture_status"] == "COMPLETE" and "artifact" in outbound
    assert inbound["capture_status"] == "COMPLETE"
    assert json.loads(inbound["artifact"]) == {"output": "Unapproved sensitive narrative"}


@pytest.mark.parametrize(
    "value",
    [
        {"payment": 4111111111111111},
        {"output": '{"api_key":"synthetic-other-secret"}'},
        {"output": '{"password":"synthetic-other-secret"}'},
        {"extra": [{"type": "redacted_thinking", "data": "protected"}]},
    ],
)
def test_complete_unvalidated_payload_is_retained_even_if_business_privacy_rejects(value):
    sink = Sink()
    install(ExecutionTraceService(sink))

    async def exercise():
        with context():
            await trace("RESPONSE", artifact=value)

    asyncio.run(exercise())
    assert sink.events[0][1]["capture_status"] == "COMPLETE"
    assert json.loads(sink.events[0][1]["artifact"]) == value


def test_outer_capability_deadline_sink_failure_replay_and_accounting_are_unchanged():
    from tests.unit.test_guarded_model_accounting import Answer, build

    class SlowSink(Sink):
        async def record(self, invocation, event):
            await asyncio.sleep(0.1)
            raise RuntimeError("synthetic outage")

    async def exercise():
        baseline, req, _, baseline_operations, baseline_finance = build()
        expected = await baseline.generate(req, Answer)
        gateway, req, provider, operations, finance = build()
        response = provider.generate.return_value

        async def generate(request, output_type):
            await trace("REQUEST", artifact={"synthetic": "request"})
            await trace("RESPONSE", artifact={"synthetic": "response"})
            return response

        provider.generate.side_effect = generate
        service = ExecutionTraceService(SlowSink(), timeout_seconds=0.002)
        outer = Invocation(
            gateway.principal,
            gateway.agent_run_id,
            gateway.conversation_id,
            "outer-capability",
            "outer:v1",
            "outer:v1",
            recorder=service,
            defer_io=True,
        )
        with invocation_context(outer):
            await prepare_trace()
            async with asyncio.timeout(0.05):
                result = await gateway.generate(req, Answer)
                replay = await gateway.generate(req, Answer)
            assert service.capture_failures == 0  # No sink I/O inside either deadline.
            await flush_trace()
        assert service.capture_failures > 0
        assert result == replay == expected
        assert provider.generate.await_count == 1
        assert operations.record.model_dump(
            exclude={"usage"}
        ) == baseline_operations.record.model_dump(exclude={"usage"})
        assert {k: v for k, v in operations.record.usage.items() if k != "latency_ms"} == {
            k: v for k, v in baseline_operations.record.usage.items() if k != "latency_ms"
        }
        assert finance.reservations == baseline_finance.reservations
        assert finance.settlements == baseline_finance.settlements

    asyncio.run(exercise())


def test_cancelled_api_flush_still_closes_existing_request_scope(monkeypatch):
    from contextlib import asynccontextmanager

    from pib.api.product_api import ProductAPI
    from pib.identity.models import Principal
    from pib.model.execution_trace import current_invocation

    closed = []

    @asynccontextmanager
    async def request_scope():
        try:
            yield
        finally:
            closed.append(True)

    class Authentication:
        async def authenticate(self, token):
            return Principal(user_id="synthetic-cancellation-owner")

    async def cancelled():
        raise asyncio.CancelledError

    async def exercise():
        monkeypatch.setattr("pib.api.product_api.flush_trace", cancelled)
        api = ProductAPI(
            None,
            Authentication(),
            request_scope=request_scope,
            trace_service=ExecutionTraceService(Sink()),
        )

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(message):
            pass

        with pytest.raises(asyncio.CancelledError):
            await api(
                {
                    "type": "http",
                    "method": "GET",
                    "path": "/api/v1/missing",
                    "headers": [(b"authorization", b"Bearer synthetic-test")],
                },
                receive,
                send,
            )
        assert closed == [True]
        assert current_invocation() is None

    asyncio.run(exercise())
