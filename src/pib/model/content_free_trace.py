"""Trace sink wrapper that records model-call facts but never request/response bodies.

Used for calls whose prompts contain owner material that must disappear when the
owner deletes it (Library documents). The trace explorer still shows each call,
its prompt and schema versions, provider, model, latency and usage counts.
"""

from typing import Any

from pib.model.execution_trace import Invocation, TraceSink

WITHHELD = {"artifact", "sha256", "byte_length"}


class ContentFreeTraceSink:
    def __init__(self, inner: TraceSink, reason: str) -> None:
        self.inner = inner
        self.reason = reason

    async def enabled(self) -> bool:
        return await self.inner.enabled()

    async def record(self, invocation: Invocation, event: dict[str, Any]) -> None:
        cleaned = {k: v for k, v in event.items() if k not in WITHHELD and not k.startswith("_")}
        if any(k in event for k in WITHHELD) or event.get("capture_status") in {
            "COMPLETE",
            "PENDING",
        }:
            cleaned["capture_status"] = "WITHHELD_BY_POLICY"
            cleaned["capture_reason"] = self.reason
        await self.inner.record(invocation, cleaned)
