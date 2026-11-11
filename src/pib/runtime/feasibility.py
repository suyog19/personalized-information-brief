"""Conditional prospective capacity at existing operation admission boundaries.

No balance, hold, settlement, future operation identity or domain decision lives here.
"""

from typing import Literal

from pydantic import Field, ValidationError

from pib.core.errors import ErrorCategory
from pib.core.types import Contract, NonNegativeInt, Text
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord, OperationKind, RuntimeOperationRecord


class RemainingSequence(Contract):
    version: Literal["remaining-sequence-v0.1"] = "remaining-sequence-v0.1"
    scope_fingerprint: Text
    plan_fingerprint: Text
    funding_fingerprint: Text
    operation_ref: Text
    tail_tokens: NonNegativeInt
    tail_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    tail_model_calls: NonNegativeInt
    tail_tool_calls: NonNegativeInt = 0
    tail_steps: NonNegativeInt = 0


def sequence_scope(
    principal: Principal, run_id: str, limits: ResourceLimits, versions: object
) -> str:
    return fingerprint(
        [principal.model_dump(mode="json"), run_id, limits.model_dump(mode="json"), versions]
    )


def operation_sequence(operation: RuntimeOperationRecord) -> RemainingSequence | None:
    value = operation.attribution.get("remaining_sequence")
    if value is None:
        return None
    try:
        result = RemainingSequence.model_validate(value)
    except ValidationError:
        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_PLAN_INVALID") from None
    if result.operation_ref != operation.operation_ref:
        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_OPERATION_MISMATCH")
    return result


def check_sequence_scope(
    plan: RemainingSequence,
    principal: Principal,
    run_id: str,
    limits: ResourceLimits,
    versions: object,
) -> None:
    if plan.scope_fingerprint != sequence_scope(principal, run_id, limits, versions):
        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_SCOPE_MISMATCH")


def check_run_sequence(record: AgentRunRecord, operation: RuntimeOperationRecord) -> None:
    plan = operation_sequence(operation)
    if plan is None:
        return
    check_sequence_scope(
        plan,
        record.principal,
        record.snapshot.agent_run_id,
        record.limits,
        record.snapshot.versions.model_dump(mode="json"),
    )
    tokens = operation.attribution.get("token_reservation", 0)
    cost = operation.attribution.get("cost_reservation", 0)
    if type(tokens) is not int or not isinstance(cost, (int, float)):
        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_QUOTE_INVALID")
    check_sequence_capacity(
        record,
        plan,
        tokens,
        float(cost),
        model_calls=int(operation.kind == OperationKind.MODEL),
        tool_calls=int(operation.kind == OperationKind.TOOL),
    )


def check_sequence_capacity(
    record: AgentRunRecord,
    plan: RemainingSequence,
    tokens: int,
    cost: float,
    *,
    model_calls: int = 1,
    tool_calls: int = 0,
) -> None:
    usage, limits = record.snapshot.usage, record.limits
    reason = None
    if usage.model_calls + model_calls + plan.tail_model_calls > limits.max_model_calls:
        reason = "MODEL_CALLS"
    elif (
        usage.tool_calls + usage.context_calls + tool_calls + plan.tail_tool_calls
        > limits.max_tool_calls
    ):
        reason = "TOOL_CALLS"
    elif usage.steps + plan.tail_steps > limits.max_steps:
        reason = "STEPS"
    elif (
        usage.input_tokens + usage.output_tokens + usage.reserved_tokens + tokens + plan.tail_tokens
        > limits.max_total_tokens
    ):
        reason = "TOKENS"
    elif usage.cost_usd + usage.reserved_cost_usd + cost + plan.tail_cost_usd > limits.max_cost_usd:
        reason = "COST"
    if reason:
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "SEQUENCE_CAPACITY_" + reason)
