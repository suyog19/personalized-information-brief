"""DEV diagnostics only. No provider, database, financial or telemetry authority.

The service is installed at composition root. Context is task-local; payloads are
never carried in ModelRequest or durable operation fingerprints.
"""

import asyncio
import hashlib
import json
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from pib.identity.models import Principal
from pib.memory.technical_privacy import (
    contains_obvious_credential_data,
    contains_obvious_secret_or_payment_data,
)
from pib.model.models import ModelRequest

TRACE_VERSION = "llm-execution-trace:v0.1"
# These admission contracts inspect material that has no positive retention
# decision yet. Their adapter explicitly forbids a raw-text disk cache.
UNREVIEWED_PRIVACY_SCHEMAS = frozenset(
    {
        "local-knowledge-privacy-decision-v0.1",
        "narrative-privacy-decision-v0.1",
        "typed-task-privacy-decision-v0.2",
    }
)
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
    request_input: str | None = field(default=None, repr=False)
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
            request_input=request.input_json,
        )
    ):
        yield


def prohibited(value: Any, credential: str = "") -> bool:
    """Reject whole artifacts, before persistence, including unvalidated bodies."""
    if isinstance(value, bytes):
        try:
            text = value.decode("utf-8")
        except UnicodeError:
            return True
        if credential and credential in text:
            return True
        try:
            return prohibited(json.loads(text), credential)
        except RecursionError:
            return True
        except ValueError:
            return prohibited(text, credential)
    if isinstance(value, str):
        if (credential and credential in value) or contains_obvious_secret_or_payment_data(value):
            return True
        if re.search(r'"type"\s*:\s*"(?:redacted_)?thinking"', value):
            return True
        if value.lstrip().startswith(("{", "[")):
            try:
                return prohibited(json.loads(value), credential)
            except RecursionError:
                return True
            except ValueError:
                pass
        return False
    if isinstance(value, dict):
        if value.get("type") == "thinking" or value.get("type") == "redacted_thinking":
            return True
        return any(
            prohibited(k, credential)
            or prohibited(v, credential)
            or (
                isinstance(k, str)
                and isinstance(v, (str, int))
                and bool(v)
                and contains_obvious_credential_data(f"{k}=x")
            )
            for k, v in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(prohibited(v, credential) for v in value)
    if type(value) is int:
        return contains_obvious_secret_or_payment_data(str(value))
    return False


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
                    self.enabled_override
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
                            _credential=credential,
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
        credential = event.pop("_credential", "")
        enabled = event.pop("_capture_enabled", False)
        kind = event["event"]
        if artifact is not None and invocation.request_input is not None:
            try:
                expected = generations(json.loads(invocation.request_input))
            except (ValueError, RecursionError):
                expected = ()
            invocation.expected_generations = tuple(
                sorted(set(invocation.expected_generations + expected))
            )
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
                except (ValueError, TypeError):
                    pass
            if not enabled:
                event["capture_status"] = (
                    "CAPTURE_FAILED" if invocation.capture_unavailable else "DISABLED"
                )
            elif prohibited(artifact, credential):
                event["capture_status"] = "WITHHELD_BY_POLICY"
                event["capture_reason"] = "PROTECTED_CONTENT"
            elif invocation.schema_version in UNREVIEWED_PRIVACY_SCHEMAS:
                event["capture_status"] = "WITHHELD_BY_POLICY"
                event["capture_reason"] = "UNREVIEWED_PRIVACY_ARTIFACT"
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

    def withhold_response(
        self, context: Invocation, operation_ref: str, reason: str, since: int
    ) -> None:
        for position in range(len(context.pending) - 1, since - 1, -1):
            attribution, event = context.pending[position]
            if (
                attribution.run_id == context.run_id
                and attribution.operation_ref == operation_ref
                and event["event"] == "RESPONSE"
            ):
                if event.get("capture_status") in {"COMPLETE", "PENDING"}:
                    for key in (
                        "artifact",
                        "sha256",
                        "byte_length",
                        "_unprocessed_artifact",
                        "_credential",
                        "_capture_enabled",
                    ):
                        event.pop(key, None)
                    event["capture_status"] = "WITHHELD_BY_POLICY"
                    event["capture_reason"] = reason
                return

    async def prepare(self, invocation: Invocation) -> None:
        try:
            async with asyncio.timeout(self.timeout_seconds):
                invocation.capture_enabled = await self.sink.enabled()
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


def trace_buffer_position() -> int:
    context = current_invocation()
    return len(context.pending) if context is not None else 0


def veto_trace_response(
    operation_ref: str, *, reason: str = "POST_RESPONSE_POLICY_VETO", since: int = 0
) -> None:
    """Forward an existing policy decision; never change its exception/receipt."""
    context = current_invocation()
    if context is not None and context.recorder is not None:
        try:
            context.recorder.withhold_response(context, operation_ref, reason, since)
        except Exception:
            # A diagnostic fault must neither replace the existing policy error
            # nor allow pending private bytes to be persisted.
            context.pending.clear()
            context.recorder.capture_failures += 1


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
