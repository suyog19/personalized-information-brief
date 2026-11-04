"""Diagnostic payload CPU work must not participate in execution deadlines."""

import asyncio
import threading
import time
from unittest.mock import patch

import pytest

from pib.core.errors import PortError
from pib.model import execution_trace as tracing
from tests.unit.test_execution_trace import Sink
from tests.unit.test_guarded_model_accounting import Answer, build


@pytest.mark.parametrize("stage", ["serialize", "hash"])
def test_full_payload_work_is_after_execution_deadlines_and_preserves_receipts(stage):
    gateway, request, provider, operations, finance = build()
    gateway.timeout_seconds = 0.15
    original = provider.generate.return_value
    payload = {"synthetic_payload": "x" * 65536}
    raw = tracing.json.dumps(payload, separators=(",", ":")).encode()
    inside = False
    observed = []
    main_thread = threading.get_ident()
    sink = Sink()
    service = tracing.ExecutionTraceService(sink)
    root = tracing.Invocation(
        gateway.principal,
        gateway.agent_run_id,
        gateway.conversation_id,
        "outer",
        "prompt:v1",
        "schema:v1",
        recorder=service,
        defer_io=True,
    )

    async def generate(request, output_type):
        await tracing.trace("REQUEST", artifact=payload)
        await asyncio.sleep(0.002)
        await tracing.trace("RESPONSE", artifact=raw)
        await asyncio.sleep(0.002)
        return original

    provider.generate.side_effect = generate
    target = {
        "serialize": (tracing.json, "dumps"),
        "hash": (tracing.hashlib, "sha256"),
    }[stage]
    actual = getattr(*target)

    def slow(value, *args, **kwargs):
        if value is payload or (isinstance(value, bytes) and value == raw):
            observed.append((inside, threading.get_ident()))
            time.sleep(0.3)  # Greater than both real execution timeout scopes.
        return actual(value, *args, **kwargs)

    async def exercise():
        nonlocal inside
        with tracing.invocation_context(root):
            await tracing.prepare_trace()
            inside = True
            try:
                async with asyncio.timeout(0.2):
                    result = await gateway.generate(request, Answer)
                    replay = await gateway.generate(request, Answer)
            finally:
                inside = False
            assert result == replay == original
            assert not observed  # No diagnostic payload processing before receipt commit.
            await tracing.flush_trace()
        assert observed and all(not active and thread != main_thread for active, thread in observed)
        assert provider.generate.await_count == 1
        assert operations.record.status == "SUCCEEDED" and operations.record.attempt_count == 1
        assert list(finance.settlements.values()) == [original.usage.cost_usd]
        artifacts = [event for _, event in sink.events if event.get("artifact")]
        assert len(artifacts) == 2 and all(e["artifact"] == raw for e in artifacts)

    with patch.object(*target, side_effect=slow):
        asyncio.run(exercise())


def test_blocked_payload_worker_does_not_block_concurrent_execution_deadline(monkeypatch):
    started, release = threading.Event(), threading.Event()
    service = tracing.ExecutionTraceService(Sink())
    original = service._prepare_artifact

    def blocked(*args):
        started.set()
        assert release.wait(2)
        return original(*args)

    monkeypatch.setattr(service, "_prepare_artifact", blocked)

    async def exercise():
        root = tracing.Invocation(
            build()[0].principal,
            "synthetic:run",
            "synthetic:conversation",
            "synthetic:op",
            "v1",
            "v1",
            recorder=service,
            defer_io=True,
        )
        with tracing.invocation_context(root):
            await tracing.prepare_trace()
            await tracing.trace("REQUEST", artifact={"synthetic": "complete"})
            flushing = asyncio.create_task(tracing.flush_trace())
            try:
                assert await asyncio.to_thread(started.wait, 1)
                async with asyncio.timeout(0.15):
                    await asyncio.sleep(0.002)
                assert not flushing.done()
            finally:
                release.set()
                await flushing
        assert service.capture_failures == 0

    asyncio.run(exercise())


def test_processing_timeout_never_persists_pending_content_or_credentials(monkeypatch):
    release, finished = threading.Event(), threading.Event()
    sink = Sink()
    service = tracing.ExecutionTraceService(sink, timeout_seconds=0.02)
    original = service._prepare_artifact

    def delayed(*args):
        assert release.wait(2)
        try:
            return original(*args)
        finally:
            finished.set()

    monkeypatch.setattr(service, "_prepare_artifact", delayed)

    async def exercise():
        root = tracing.Invocation(
            build()[0].principal,
            "synthetic:run",
            "synthetic:conversation",
            "synthetic:op",
            "v1",
            "v1",
            recorder=service,
            defer_io=True,
        )
        try:
            with tracing.invocation_context(root):
                await tracing.prepare_trace()
                await tracing.trace(
                    "REQUEST",
                    artifact={"synthetic": "never-written"},
                    credential="synthetic-active-credential",
                )
                await tracing.flush_trace()
            assert service.capture_failures == 1
            assert len(sink.events) == 1
            event = sink.events[0][1]
            assert event["capture_status"] == "CAPTURE_FAILED"
            assert "artifact" not in event and not any(k.startswith("_") for k in event)
            assert "synthetic-active-credential" not in str(event)
        finally:
            release.set()
            assert await asyncio.to_thread(finished.wait, 1)
        assert len(sink.events) == 1  # Late worker completion has no persistence capability.

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "fault",
    ["settings", "settings_with_override", "prepare", "record", "process", "persist", "flush"],
)
def test_diagnostic_faults_cannot_change_result_replay_attempts_or_finance(monkeypatch, fault):
    async def broken(*args, **kwargs):
        raise RuntimeError("synthetic sensitive diagnostic failure")

    def broken_cpu(*args, **kwargs):
        raise RuntimeError("synthetic sensitive diagnostic failure")

    async def exercise():
        baseline, req, _, baseline_ops, baseline_finance = build()
        expected = await baseline.generate(req, Answer)
        gateway, req, provider, operations, finance = build()
        response = provider.generate.return_value

        async def generate(request, output_type):
            await tracing.trace("REQUEST", artifact={"synthetic": "request"})
            await tracing.trace("RESPONSE", artifact=b'{"synthetic":"response"}')
            return response

        provider.generate.side_effect = generate
        sink = Sink()
        service = tracing.ExecutionTraceService(sink)
        if fault in {"settings", "settings_with_override"}:
            monkeypatch.setattr(sink, "enabled", broken)
            if fault == "settings_with_override":
                service.setting_changed(True)
        elif fault == "persist":
            monkeypatch.setattr(sink, "record", broken)
        elif fault == "process":
            monkeypatch.setattr(service, "_prepare_artifact", broken_cpu)
        else:
            monkeypatch.setattr(service, fault, broken)
        root = tracing.Invocation(
            gateway.principal,
            gateway.agent_run_id,
            gateway.conversation_id,
            "outer",
            "v1",
            "v1",
            recorder=service,
            defer_io=True,
        )
        with tracing.invocation_context(root):
            await tracing.prepare_trace()
            actual = await gateway.generate(req, Answer)
            replay = await gateway.generate(req, Answer)
            await tracing.flush_trace()
        assert actual == replay == expected
        assert provider.generate.await_count == 1 and operations.record.attempt_count == 1
        assert operations.record.model_dump(exclude={"usage"}) == baseline_ops.record.model_dump(
            exclude={"usage"}
        )
        assert finance.reservations == baseline_finance.reservations
        assert finance.settlements == baseline_finance.settlements
        assert service.capture_failures > 0
        assert all(not any(k.startswith("_") for k in event) for _, event in sink.events)

    asyncio.run(exercise())


def test_privacy_failure_keeps_raw_response_and_preserves_existing_error_and_fee():
    async def exercise():
        gateway, request, provider, operations, finance = build(privacy=True)
        response = provider.generate.return_value
        sink = Sink()
        service = tracing.ExecutionTraceService(sink)

        async def generate(request, output_type):
            await tracing.trace("REQUEST", artifact={"synthetic": "request"})
            await tracing.trace("RESPONSE", artifact=b'{"synthetic":"policy-rejected"}')
            return response

        provider.generate.side_effect = generate
        root = tracing.Invocation(
            gateway.principal,
            gateway.agent_run_id,
            gateway.conversation_id,
            "outer",
            "v1",
            "v1",
            recorder=service,
            defer_io=True,
        )
        with tracing.invocation_context(root):
            await tracing.prepare_trace()
            with pytest.raises(PortError, match="PRIVATE_OUTPUT_DENIED") as rejected:
                await gateway.generate(request, Answer)
            await tracing.flush_trace()
        assert rejected.value.error.model_execution.cost_usd == response.usage.cost_usd
        assert operations.record.status == "FAILED" and provider.generate.await_count == 1
        assert list(finance.settlements.values()) == [response.usage.cost_usd]
        raw = [e["artifact"] for _, e in sink.events if "artifact" in e]
        assert raw == [b'{"synthetic":"request"}', b'{"synthetic":"policy-rejected"}']
        assert service.capture_failures == 0

    asyncio.run(exercise())
