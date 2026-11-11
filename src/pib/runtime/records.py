"""PII-owned durable state, independent of workflow history and domain state."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field, JsonValue

from pib.core.errors import ControlError
from pib.core.types import Contract, NonNegativeInt, Reference, Text
from pib.identity.models import Principal
from pib.runtime.models import HumanInputRequest, ResourceLimits, RunSnapshot


class CommandKind(StrEnum):
    START = "START"
    RESUME = "RESUME"
    CANCEL = "CANCEL"


class OperationKind(StrEnum):
    MODEL = "MODEL"
    CONTEXT = "CONTEXT"
    TOOL = "TOOL"
    CANONICALIZE = "CANONICALIZE"


class OperationStatus(StrEnum):
    STARTED = "STARTED"
    DEFERRED = "DEFERRED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class InteractionStatus(StrEnum):
    OPEN = "OPEN"
    ANSWERED = "ANSWERED"
    CANCELLED = "CANCELLED"


class AgentRunRecord(Contract):
    snapshot: RunSnapshot
    principal: Principal
    conversation_id: Reference
    agent_definition: Text
    limits: ResourceLimits
    working_state: dict[str, JsonValue]
    created_at: datetime
    updated_at: datetime


class RuntimeCommandRecord(Contract):
    agent_run_id: Reference
    kind: CommandKind
    idempotency_key: Reference
    request_fingerprint: Text
    outcome: RunSnapshot


class RuntimeOperationRecord(Contract):
    agent_run_id: Reference
    operation_ref: Reference
    kind: OperationKind
    request_fingerprint: Text
    status: OperationStatus
    attempt_count: NonNegativeInt = 0
    request_snapshot: dict[str, JsonValue] | None = None
    result: dict[str, JsonValue] | None = None
    attribution: dict[str, JsonValue] = Field(default_factory=dict)
    usage: dict[str, int | float] = Field(default_factory=dict)
    error_code: Text | None = None
    error: ControlError | None = None


class PendingInteractionRecord(Contract):
    agent_run_id: Reference
    revision: NonNegativeInt
    request: HumanInputRequest
    status: InteractionStatus
    response_evidence_ref: Reference | None = None
    resume_idempotency_key: Reference | None = None
