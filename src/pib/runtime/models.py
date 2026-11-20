from enum import StrEnum
from typing import Self

from pydantic import AwareDatetime, Field, JsonValue, model_validator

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
from pib.model.capacity import OutputCapacityPolicy


class RunStatus(StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ResourceLimits(Contract):
    output_capacity_policy: OutputCapacityPolicy | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    max_steps: PositiveInt = 20
    max_model_calls: PositiveInt = 10
    max_tool_calls: NonNegativeInt = 5
    max_clarifications: NonNegativeInt = Field(default=3, le=3)
    max_output_tokens: PositiveInt = 4096
    operation_timeout_seconds: PositiveInt = 120
    max_attempts: PositiveInt = 3
    max_total_tokens: PositiveInt = 100000
    max_cost_usd: float = Field(default=2.0, gt=0, allow_inf_nan=False)


class ResourceUsage(Contract):
    authority_waits: NonNegativeInt = 0
    steps: NonNegativeInt = 0
    model_calls: NonNegativeInt = 0
    tool_calls: NonNegativeInt = 0
    clarifications: NonNegativeInt = 0
    attempts: NonNegativeInt = 0
    retries: NonNegativeInt = 0
    context_calls: NonNegativeInt = 0
    input_tokens: NonNegativeInt = 0
    output_tokens: NonNegativeInt = 0
    cost_usd: float = Field(default=0, ge=0, allow_inf_nan=False)
    latency_ms: NonNegativeInt = 0
    reserved_tokens: NonNegativeInt = 0
    reserved_cost_usd: float = Field(default=0, ge=0, allow_inf_nan=False)


class StartRequest(Contract):
    agent_run_id: AgentRunId
    principal: Principal
    agent_definition: Text
    idempotency_key: Text
    input: dict[str, JsonValue]
    versions: VersionEnvelope
    limits: ResourceLimits

    @model_validator(mode="after")
    def bounded_request(self) -> Self:
        if (
            len(self.agent_run_id.encode("utf-8")) > 512
            or len(self.idempotency_key.encode("utf-8")) > 512
            or len(self.principal.model_dump_json()) > 2048
            or len(self.versions.model_dump_json()) > 8192
            or len(self.model_dump_json().encode("utf-8")) > 262144
        ):
            raise ValueError("bounded runtime request exceeded")
        return self


class RunRequest(Contract):
    agent_run_id: AgentRunId
    principal: Principal

    @model_validator(mode="after")
    def bounded_request(self) -> Self:
        if (
            len(self.agent_run_id.encode("utf-8")) > 512
            or len(self.principal.model_dump_json()) > 2048
        ):
            raise ValueError("bounded runtime identity exceeded")
        key = getattr(self, "idempotency_key", "")
        if len(key.encode("utf-8")) > 512:
            raise ValueError("bounded idempotency key exceeded")
        if len(self.model_dump_json().encode("utf-8")) > 262144:
            raise ValueError("bounded runtime request exceeded")
        return self


class HumanInputRequest(Contract):
    interaction_ref: Reference
    input_schema_version: Text
    payload: dict[str, JsonValue]


class HumanInputResponse(Contract):
    interaction_ref: Reference
    evidence_ref: Reference
    input_schema_version: Text
    payload: dict[str, JsonValue]

    @model_validator(mode="after")
    def bounded_response(self) -> Self:
        if any(
            len(ref.encode("utf-8")) > 512
            for ref in (
                self.interaction_ref,
                self.evidence_ref,
                self.input_schema_version,
            )
        ):
            raise ValueError("bounded interaction identity exceeded")
        return self


class ResumeRequest(RunRequest):
    idempotency_key: Text
    expected_revision: NonNegativeInt
    expected_versions: VersionEnvelope
    response: HumanInputResponse


class CancelRequest(RunRequest):
    idempotency_key: Text
    expected_revision: NonNegativeInt


class DependencyWait(Contract):
    reason: ControlError
    not_before: AwareDatetime
    resume_condition: str = "Fresh authorization must succeed before execution continues."


class RunSnapshot(Contract):
    authority_wait_deadline: AwareDatetime | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    dependency_wait: DependencyWait | None = Field(default=None, exclude_if=lambda v: v is None)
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
        if self.dependency_wait is not None and self.status not in {
            RunStatus.CREATED,
            RunStatus.RUNNING,
        }:
            raise ValueError("dependency wait belongs to an active run")
        if (self.status == RunStatus.WAITING_FOR_USER) != (self.pending_input is not None):
            raise ValueError("pending input must exist only while waiting")
        if self.error is not None and self.status != RunStatus.FAILED:
            raise ValueError("control error belongs to failed status")
        if self.status == RunStatus.FAILED and self.error is None:
            raise ValueError("failed status requires control error")
        if self.result_ref is not None and self.status != RunStatus.COMPLETED:
            raise ValueError("result reference belongs to completed status")
        return self
