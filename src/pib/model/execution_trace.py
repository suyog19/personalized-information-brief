"""DEV diagnostics only. No provider, database, financial or telemetry authority.

The service is installed at composition root. Context is task-local; payloads are
never carried in ModelRequest or durable operation fingerprints.
"""

import asyncio
import hashlib
import json
import time
from collections.abc import Callable, Coroutine, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import wraps
from typing import Any, ParamSpec, Protocol, TypeVar, cast
from uuid import uuid4

from pib.identity.models import Principal
from pib.model.models import ModelRequest

TRACE_VERSION = "llm-execution-trace:v0.2"
USAGE_COUNTS = frozenset(
    {
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "cache_read_input_tokens",
        "cache_creation_input_tokens",
        "cache_write_input_tokens",
        "cached_tokens",
        "reasoning_tokens",
    }
)


@dataclass
class Invocation:
    principal: Principal
    run_id: str
    conversation_id: str
    operation_ref: str
    prompt_version: str
    schema_version: str
    recorder: "ExecutionTraceService | None" = None
    execution_kind: str = "RUNTIME"
    tracking_ref: str | None = None
    retention_epoch: int | None = None
    owner_erasure_generation: int | None = None
    consent_erasure_epoch: int | None = None
    expected_generations: tuple[int, ...] = ()
    versions: dict[str, Any] = field(default_factory=dict)
    capture_enabled: bool | None = None
    capture_unavailable: bool = False
    response_received: bool = False
    defer_io: bool = False
    pending: list[tuple["Invocation", dict[str, Any]]] = field(default_factory=list, repr=False)
    fingerprint: str | None = None
    provider: str | None = None
    model: str | None = None
    attempt: int = 0
    trace_id: str = field(default_factory=lambda: uuid4().hex)
    started: float = field(default_factory=time.monotonic)


class TraceSink(Protocol):
    async def enabled(self) -> bool: ...
    async def record(self, invocation: Invocation, event: dict[str, Any]) -> None: ...


_invocation: ContextVar[Invocation | None] = ContextVar("llm_trace_invocation", default=None)
_service: ContextVar["ExecutionTraceService | None"] = ContextVar(
    "llm_trace_test_service", default=None
)

T = TypeVar("T")
P = ParamSpec("P")


def owner_trace(
    function: Callable[P, Coroutine[Any, Any, T]],
) -> Callable[P, Coroutine[Any, Any, T]]:
    """Root a trusted owner capability when it is called outside Runtime/HTTP.

    Flush after the capability has released its own locks and execution deadlines.
    Nested capabilities reuse the prepared root instead of adding sinks or policy.
    """

    target: Callable[..., Coroutine[Any, Any, T]] = function

    @wraps(function)
    async def call(capability: Any, principal: Principal, *args: Any, **kwargs: Any) -> T:
        recorder = getattr(capability, "trace_service", None)
        if recorder is None or current_invocation() is not None:
            return await target(capability, principal, *args, **kwargs)
        conversation = next(
            (
                arg.conversation_id
                for arg in (*args, *kwargs.values())
                if hasattr(arg, "conversation_id")
            ),
            "",
        )
        with invocation_context(
            Invocation(
                principal,
                "application:" + uuid4().hex,
                conversation,
                function.__qualname__,
                "application",
                "application",
                recorder=recorder,
                execution_kind="APPLICATION",
                defer_io=True,
            )
        ):
            await prepare_trace()
            try:
                return await target(capability, principal, *args, **kwargs)
            finally:
                await flush_trace()

    return cast(Callable[P, Coroutine[Any, Any, T]], call)


def install(service: "ExecutionTraceService | None") -> None:
    """Task-scoped test override; production composition supplies Invocation.recorder."""
    _service.set(service)


@contextmanager
def invocation_context(value: Invocation) -> Iterator[None]:
    parent = _invocation.get()
    if value.recorder is None:
        value.recorder = parent.recorder if parent is not None else _service.get()
    if parent is not None:
        value.capture_enabled = parent.capture_enabled
        value.capture_unavailable = parent.capture_unavailable
        value.retention_epoch = parent.retention_epoch
        value.owner_erasure_generation = parent.owner_erasure_generation
        value.consent_erasure_epoch = parent.consent_erasure_epoch
        value.expected_generations = tuple(
            sorted(set(value.expected_generations + parent.expected_generations))
        )
    token = _invocation.set(value)
    try:
        yield
    finally:
        _invocation.reset(token)


def current_invocation() -> Invocation | None:
    return _invocation.get()


def generations(value: Any) -> tuple[int, ...]:
    """Bind explicit checkpoint/request generations without interpreting prose."""
    found: set[int] = set()
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            for key, child in item.items():
                if (
                    key in {"generation", "reserved_generation", "expected_generation"}
                    and type(child) is int
                ):
                    found.add(child)
                elif isinstance(child, (dict, list, tuple)):
                    pending.append(child)
        elif isinstance(item, (list, tuple)):
            pending.extend(item)
    return tuple(sorted(found))


@contextmanager
def model_call_context(request: ModelRequest) -> Iterator[None]:
    """Bind nested non-durable calls before shared funding/dispatch wrappers."""
    parent = current_invocation()
    if parent is None or parent.operation_ref == request.operation_ref:
        yield
        return
    with invocation_context(
        replace(
            parent,
            operation_ref=request.operation_ref,
            trace_id=uuid4().hex,
            prompt_version=request.prompt_version,
            schema_version=request.output_schema_version,
            fingerprint=None,
            started=time.monotonic(),
            attempt=1,
            response_received=False,
        )
    ):
        yield


class ExecutionTraceService:
    """Sole owner of enablement, policy, sink selection and safe gap handling."""

    def __init__(self, sink: TraceSink, *, timeout_seconds: float = 1.0) -> None:
        self.sink = sink
        self.timeout_seconds = timeout_seconds
        # Content-free health only. DB reconciliation supplies durable missing rows.
        self.capture_failures = 0
        self.enabled_override: bool | None = None

    def setting_changed(self, enabled: bool) -> None:
        """Committed Admin changes reach active attempts in this DEV application."""
        self.enabled_override = enabled

    async def record(
        self, kind: str, *, artifact: Any = None, credential: str = "", **metadata: Any
    ) -> None:
        invocation = current_invocation()
        if invocation is None:
            self.capture_failures += 1
            return
        if kind == "REQUEST":
            invocation.provider = metadata.get("provider")
            invocation.model = metadata.get("model")
        if kind == "RESPONSE":
            invocation.response_received = True
        event: dict[str, Any] = {
            "version": TRACE_VERSION,
            "event": kind,
            "at": datetime.now(UTC).isoformat(),
            "latency_ms": round((time.monotonic() - invocation.started) * 1000),
            "provider": invocation.provider,
            "model": invocation.model,
            **metadata,
        }
        try:
            async with asyncio.timeout(self.timeout_seconds):
                enabled = (
                    False
                    if invocation.defer_io and invocation.capture_unavailable
                    else self.enabled_override
                    if self.enabled_override is not None
                    else invocation.capture_enabled
                    if invocation.defer_io
                    else None
                )
                if enabled is None:
                    if invocation.defer_io:
                        invocation.capture_unavailable = True
                        enabled = False
                    else:
                        enabled = await self.sink.enabled()
                        invocation.capture_enabled = enabled
                if artifact is not None:
                    if not enabled:
                        event["capture_status"] = (
                            "CAPTURE_FAILED" if invocation.capture_unavailable else "DISABLED"
                        )
                    else:
                        # Borrow final adapter arguments (never mutated after capture)
                        # and immutable response bytes. No full-payload work here.
                        event.update(
                            _unprocessed_artifact=artifact,
                            _capture_enabled=True,
                            capture_status="PENDING",
                        )
                if not invocation.defer_io and "_unprocessed_artifact" in event:
                    event = await asyncio.to_thread(self._prepare_artifact, invocation, event)
                if invocation.defer_io:
                    invocation.pending.append((replace(invocation, pending=[]), event))
                else:
                    await self.sink.record(invocation, event)
        except Exception:
            # Never stringify exceptions: they may include sensitive content.
            self.capture_failures += 1
            if invocation.defer_io:
                invocation.pending.append(
                    (
                        replace(invocation, pending=[]),
                        {
                            **{
                                k: v
                                for k, v in event.items()
                                if k != "artifact" and not k.startswith("_")
                            },
                            "capture_status": "CAPTURE_FAILED",
                        },
                    )
                )
                return
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    await self.sink.record(
                        invocation,
                        {
                            **{
                                k: v
                                for k, v in event.items()
                                if k != "artifact" and not k.startswith("_")
                            },
                            "capture_status": "CAPTURE_FAILED",
                        },
                    )
            except Exception:
                pass

    def _prepare_artifact(self, invocation: Invocation, event: dict[str, Any]) -> dict[str, Any]:
        event = dict(event)
        artifact = event.pop("_unprocessed_artifact", None)
        enabled = event.pop("_capture_enabled", False)
        kind = event["event"]
        if artifact is not None:
            if enabled and hasattr(artifact, "model_dump"):
                artifact = artifact.model_dump(mode="json")
            if kind == "RESPONSE":
                try:
                    envelope = json.loads(artifact) if isinstance(artifact, bytes) else artifact
                    usage = envelope.get("usage", {}) if isinstance(envelope, dict) else {}
                    event["provider_usage"] = (
                        {
                            k: v
                            for k, v in usage.items()
                            if k in USAGE_COUNTS and type(v) is int and 0 <= v < 2**31
                        }
                        if isinstance(usage, dict)
                        else {}
                    )
                    if isinstance(usage, dict):
                        if (
                            "prompt_tokens" in usage
                            and "input_tokens" not in event["provider_usage"]
                        ):
                            pt = usage.get("prompt_tokens")
                            if type(pt) is int and 0 <= pt < 2**31:
                                event["provider_usage"]["input_tokens"] = pt
                        if (
                            "completion_tokens" in usage
                            and "output_tokens" not in event["provider_usage"]
                        ):
                            ct = usage.get("completion_tokens")
                            if type(ct) is int and 0 <= ct < 2**31:
                                event["provider_usage"]["output_tokens"] = ct
                        for container in ("input_tokens_details", "output_tokens_details"):
                            details = usage.get(container)
                            if isinstance(details, dict):
                                event["provider_usage"].update(
                                    {
                                        k: v
                                        for k, v in details.items()
                                        if k in USAGE_COUNTS and type(v) is int and 0 <= v < 2**31
                                    }
                                )
                    gemini_usage = (
                        envelope.get("usageMetadata", {}) if isinstance(envelope, dict) else {}
                    )
                    if isinstance(gemini_usage, dict) and gemini_usage:
                        mapped = {
                            "input_tokens": gemini_usage.get("promptTokenCount"),
                            "output_tokens": (gemini_usage.get("candidatesTokenCount") or 0)
                            + (gemini_usage.get("thoughtsTokenCount") or 0)
                            if type(gemini_usage.get("candidatesTokenCount")) is int
                            else None,
                            "total_tokens": gemini_usage.get("totalTokenCount"),
                            "cached_tokens": gemini_usage.get("cachedContentTokenCount"),
                            "reasoning_tokens": gemini_usage.get("thoughtsTokenCount"),
                        }
                        event["provider_usage"].update(
                            {
                                k: v
                                for k, v in mapped.items()
                                if k in USAGE_COUNTS and type(v) is int and 0 <= v < 2**31
                            }
                        )
                except (ValueError, TypeError, UnicodeError, RecursionError):
                    pass
            if not enabled:
                event["capture_status"] = (
                    "CAPTURE_FAILED" if invocation.capture_unavailable else "DISABLED"
                )
            else:
                raw = (
                    artifact
                    if isinstance(artifact, bytes)
                    else json.dumps(
                        artifact, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                    ).encode("utf-8")
                )
                event.update(
                    capture_status="COMPLETE",
                    artifact=raw,
                    sha256=hashlib.sha256(raw).hexdigest(),
                    byte_length=len(raw),
                )
        return event

    async def prepare(self, invocation: Invocation) -> None:
        try:
            async with asyncio.timeout(self.timeout_seconds):
                prepare_context = getattr(self.sink, "prepare_context", None)
                invocation.capture_enabled = (
                    await prepare_context(invocation)
                    if prepare_context
                    else await self.sink.enabled()
                )
                invocation.capture_unavailable = False
        except Exception:
            invocation.capture_enabled = False
            invocation.capture_unavailable = True
            self.capture_failures += 1

    async def flush(self, invocation: Invocation) -> None:
        pending, invocation.pending = invocation.pending, []
        for position, (attribution, event) in enumerate(pending):
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    if "_unprocessed_artifact" in event:
                        event = await asyncio.to_thread(self._prepare_artifact, attribution, event)
                    await self.sink.record(attribution, event)
            except asyncio.CancelledError:
                self.capture_failures += len(pending) - position
                raise
            except Exception:
                self.capture_failures += 1
                try:
                    async with asyncio.timeout(self.timeout_seconds):
                        await self.sink.record(
                            attribution,
                            {
                                **{
                                    k: v
                                    for k, v in event.items()
                                    if k != "artifact" and not k.startswith("_")
                                },
                                "capture_status": "CAPTURE_FAILED",
                            },
                        )
                except Exception:
                    self.capture_failures += len(pending) - position - 1
                    return


async def prepare_trace() -> None:
    context = current_invocation()
    if context is not None and context.recorder is not None:
        try:
            await context.recorder.prepare(context)
        except Exception:
            context.capture_enabled = False
            context.capture_unavailable = True
            context.recorder.capture_failures += 1


async def flush_trace() -> None:
    context = current_invocation()
    if context is not None and context.recorder is not None:
        try:
            await context.recorder.flush(context)
        except Exception:
            context.recorder.capture_failures += 1
            context.pending.clear()


async def trace(kind: str, *, artifact: Any = None, credential: str = "", **metadata: Any) -> None:
    context = current_invocation()
    recorder = context.recorder if context is not None else _service.get()
    if recorder is not None:
        try:
            await recorder.record(kind, artifact=artifact, credential=credential, **metadata)
        except Exception:
            if context is not None:
                context.pending.clear()
            recorder.capture_failures += 1
