from typing import Protocol

from pydantic import Field, JsonValue

from pib.core.types import AgentRunId, Contract, Reference, Text


class TelemetryEvent(Contract):
    """Bounded facts/references only; no hidden reasoning or raw protected content."""

    name: Text
    agent_run_id: AgentRunId
    trace_ref: Reference
    evidence_refs: tuple[Reference, ...] = ()
    attributes: dict[str, JsonValue] = Field(default_factory=dict)


class TelemetryPort(Protocol):
    def emit(self, event: TelemetryEvent) -> None: ...
