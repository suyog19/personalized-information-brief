"""Deterministic control policy. No semantic interpretation."""

import hashlib
import json
import math
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pib.runtime.models import ResourceLimits
    from pib.runtime.records import RuntimeOperationRecord

from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.types import VersionEnvelope


def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def fail(category: ErrorCategory, code: str, operation_ref: str | None = None) -> PortError:
    return PortError(ControlError(category=category, code=code, operation_ref=operation_ref))


def compatible(recorded: VersionEnvelope, deployed: VersionEnvelope) -> None:
    # v0.1: exact equality of the complete envelope. No implicit migrations.
    if recorded != deployed:
        raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "VERSION_INCOMPATIBLE")


def retryable(error: ControlError) -> bool:
    if error.model_execution is not None:
        return False  # A guarded paid attempt is never silently repeated.
    # Connection/timeouts are ambiguous: never blindly repeat a paid call.
    return error.category == ErrorCategory.MODEL_UNAVAILABLE and (
        error.code == "provider_http_429"
        or error.code
        in {"provider_http_500", "provider_http_502", "provider_http_503", "provider_http_504"}
    )


def model_output_ceiling(limits: "ResourceLimits", operation: "RuntimeOperationRecord") -> int:
    """Per-operation authorization, not an increase in the run's money ceiling."""
    from pib.runtime.records import OperationKind

    policy = limits.output_capacity_policy
    if policy is None or operation.kind != OperationKind.MODEL:
        return int(limits.max_output_tokens)
    if operation.attribution.get("capacity_policy_ref") != policy.digest:
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_POLICY_CHANGED")
    try:
        role = operation.attribution.get("capacity_role", "")
        if not isinstance(role, str):
            raise ValueError("Invalid role")
        return int(policy.profile(role).max_output_tokens)
    except (TypeError, ValueError):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_ROLE_NOT_ADMITTED") from None


def model_capacity_preflight(
    limits: "ResourceLimits", input_price_usd: float, output_price_usd: float
) -> dict[str, Any]:
    """Unpaid worst-case envelope; no reservation, provider call or authority.

    Opt-in profiles explicitly bound input too. Legacy input is not bounded by
    ResourceLimits, so a legacy envelope cannot be declared feasible here.
    """
    from pib.model.capacity import ActivityCapacityPlan, CapacityGroup

    if any(not math.isfinite(rate) or rate <= 0 for rate in (input_price_usd, output_price_usd)):
        return {"maximum_envelope_fits": False, "reasons": ["CONSERVATIVE_TARIFF_REQUIRED"]}
    policy = limits.output_capacity_policy
    if policy is None:
        return {"maximum_envelope_fits": False, "reasons": ["LEGACY_INPUT_BOUND_REQUIRED"]}
    roles = tuple(sorted(type(policy).model_fields.keys() - {"version"}))
    plan = ActivityCapacityPlan(groups=(CapacityGroup(roles=roles, calls=limits.max_model_calls),))
    cost = plan.reserve(policy, input_price_usd, output_price_usd)
    tokens = limits.max_model_calls * max(
        policy.profile(role).max_input_bytes + policy.profile(role).max_output_tokens
        for role in roles
    )
    reasons = []
    if cost > limits.max_cost_usd:
        reasons.append("RUNTIME_MAXIMUM_EXPENDITURE")
    if tokens > limits.max_total_tokens:
        reasons.append("RUNTIME_MAXIMUM_TOKENS")
    return {
        "maximum_envelope_fits": not reasons,
        "reasons": reasons,
        "calls_bound": limits.max_model_calls,
        "tokens_bound": tokens,
        "cost_bound_usd": cost,
        "policy_ref": policy.digest,
        "operations": {role: policy.profile(role).model_dump(mode="json") for role in roles},
        "advisory_only": True,
    }
