from enum import StrEnum
from typing import Self

from pydantic import Field, JsonValue, model_validator

from pib.core.errors import ControlError
from pib.core.types import (
    AgentRunId,
    Contract,
    NonNegativeInt,
    PositiveInt,
    Reference,
    Text,
    VersionEnvelope,
)
from pib.identity.models import Principal


class RunStatus(StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ResourceLimits(Contract):
    max_steps: PositiveInt = 20
    max_model_calls: PositiveInt = 10
    max_tool_calls: NonNegativeInt = 5
    max_clarifications: NonNegativeInt = Field(default=3, le=3)
    max_output_tokens: PositiveInt = 4096
    operation_timeout_seconds: PositiveInt = 120


class ResourceUsage(Contract):
    steps: NonNegativeInt = 0
    model_calls: NonNegativeInt = 0
    tool_calls: NonNegativeInt = 0
    clarifications: NonNegativeInt = 0


class StartRequest(Contract):
    agent_run_id: AgentRunId
    principal: Principal
    agent_definition: Text
    idempotency_key: Text
    input: dict[str, JsonValue]
    versions: VersionEnvelope
    limits: ResourceLimits


class RunRequest(Contract):
    agent_run_id: AgentRunId
    principal: Principal


class HumanInputRequest(Contract):
    interaction_ref: Reference
    input_schema_version: Text
    payload: dict[str, JsonValue]


class HumanInputResponse(Contract):
    interaction_ref: Reference
    evidence_ref: Reference
    input_schema_version: Text
    payload: dict[str, JsonValue]


class ResumeRequest(RunRequest):
    idempotency_key: Text
    expected_revision: NonNegativeInt
    expected_versions: VersionEnvelope
    response: HumanInputResponse


class CancelRequest(RunRequest):
    idempotency_key: Text
    expected_revision: NonNegativeInt


class RunSnapshot(Contract):
    agent_run_id: AgentRunId
    status: RunStatus
    revision: NonNegativeInt
    versions: VersionEnvelope
    usage: ResourceUsage
    pending_input: HumanInputRequest | None = None
    result_ref: Reference | None = None
    error: ControlError | None = None

    @model_validator(mode="after")
    def coherent_status(self) -> Self:
        if (self.status == RunStatus.WAITING_FOR_USER) != (self.pending_input is not None):
            raise ValueError("pending input must exist only while waiting")
        if self.error is not None and self.status != RunStatus.FAILED:
            raise ValueError("control error belongs to failed status")
        if self.status == RunStatus.FAILED and self.error is None:
            raise ValueError("failed status requires control error")
        if self.result_ref is not None and self.status != RunStatus.COMPLETED:
            raise ValueError("result reference belongs to completed status")
        return self
