"""Optional persistent, content-free ceiling for an explicitly funded local run."""

import hashlib
import json
import math
import os
import re
import tempfile
import time
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_model_lock import LocalModelLock
from pib.core.errors import ErrorCategory, ModelFailureDiagnostics, PortError
from pib.core.types import Contract, PositiveInt, Text
from pib.model.binding import current_binding
from pib.model.capacity import OutputCapacityPolicy, check_capacity, input_bytes
from pib.model.execution import execution_failure
from pib.model.execution_trace import model_call_context, trace
from pib.model.guarded import has_model_dispatch_scope, revalidate_model_dispatch_scope
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.prospective import ProspectiveModelTail, current_model_tail
from pib.model.wire_schema import accounting_schema_bytes, wire_schema_evidence
from pib.runtime.policy import fail, fingerprint
from pib.tools.models import ToolRequest, ToolResponse


def _companion_admission(
    request: ModelRequest, quoted_input_bytes: int, input_price: float, output_price: float
) -> None:
    # GPT-6 Sol Standard global, below its 272K input-token tariff change.
    binding = current_binding()
    if (
        binding is None
        or (binding.provider, binding.model) != ("openai", "gpt-6-sol")
        or (binding.input_price_usd, binding.output_price_usd) != (0.000002, 0.000010)
        or (input_price, output_price) != (0.000002, 0.000010)
        or quoted_input_bytes > 240000
        or request.max_output_tokens > 128000
    ):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "E001_TARIFF_BOUND_NOT_ADMITTED")
    if re.search(
        r":(?:repair|reference-repair|audit-repair|compose|fidelity):[1-9]\d*(?::|$)",
        request.operation_ref,
    ):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "E001_PAID_REPAIR_NOT_ADMITTED")


class LocalBudgetContinuation(Contract):
    """Explicit owner amendment; retains frozen uncertain charges, never settles them."""

    version: str = "local-budget-continuation-v0.1"
    approval_ref: Text
    allowance_ref: Text
    opening_calls: PositiveInt
    opening_calls_fingerprint: Text
    retained_uncertain_hashes: tuple[Text, ...]
    max_usd: float
    max_calls: PositiveInt
    new_calls_bound: PositiveInt

    def retained_indices(self, ledger: dict[str, Any]) -> set[int]:
        prefix = ledger["calls"][: self.opening_calls]
        uncertain = {c["operation_hash"] for c in prefix if c["status"] == "AMBIGUOUS_OR_FAILED"}
        if (
            self.version != "local-budget-continuation-v0.1"
            or ledger.get("single_attempt_per_operation") is not True
            or ledger["approval_ref"] != self.allowance_ref
            or (ledger["max_usd"], ledger["max_calls"]) != (self.max_usd, self.max_calls)
            or not math.isfinite(self.max_usd)
            or self.max_usd <= 0
            or len(prefix) != self.opening_calls
            or fingerprint(prefix) != self.opening_calls_fingerprint
            or not uncertain
            or uncertain != set(self.retained_uncertain_hashes)
            or len(uncertain) != len(self.retained_uncertain_hashes)
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_CONTINUATION_INVALID")
        if len(ledger["calls"]) >= self.opening_calls + self.new_calls_bound:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_CONTINUATION_EXHAUSTED")
        return {i for i, c in enumerate(prefix) if c["operation_hash"] in uncertain}


def conversation_spend(ledger: dict[str, Any]) -> float:
    """Retained gross is inclusive of its frozen prefix, never double-counted."""
    if any(
        not isinstance(c.get("charged_usd"), (int, float))
        or isinstance(c["charged_usd"], bool)
        or not math.isfinite(c["charged_usd"])
        or c["charged_usd"] < 0
        for c in ledger["calls"]
    ):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_COST_INVALID")
    event = ledger.get("conversation_continuation")
    if event is None:
        return float(sum(c["charged_usd"] for c in ledger["calls"]))
    if ledger.get("conversation_capacity_policy"):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "PROFILE_CONTINUATION_UNSUPPORTED")
    frozen_text = event["frozen_ledger_json"]
    frozen = json.loads(frozen_text)
    count = len(frozen["calls"])
    admitted = {
        ref: a for ref, a in frozen["conversation_activities"].items() if a["status"] == "ADMITTED"
    }
    held_gross = sum(a["amount_bound"] for a in admitted.values())
    terminal = event["version"] == "conversation-continuation-v0.3"
    if terminal:
        per_call = (
            frozen["conversation_max_input_bytes"]
            * frozen["calls"][0]["input_token_price_ceiling_usd"]
            + frozen["conversation_max_output_tokens"]
            * frozen["calls"][0]["output_token_price_ceiling_usd"]
        )
        if (
            event.get("original_admitted_gross_usd") != held_gross
            or event.get("held_gross_usd") != count * per_call
            or not event.get("terminal_evidence_fingerprint")
            or not event.get("task_policy_fingerprint")
            or ledger["max_calls"] != event.get("new_max_calls")
            or ledger["max_calls"] != count + event["max_new_calls"]
            or frozen.get("conversation_campaign_stopped") != "PRIVACY_VETO"
            or frozen.get("conversation_continuation", {}).get("version")
            != "conversation-continuation-v0.2"
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_DISPOSITION_INVALID")
        held_gross = count * per_call
    if (
        event["version"]
        not in {
            "conversation-continuation-v0.1",
            "conversation-continuation-v0.2",
            "conversation-continuation-v0.3",
        }
        or hashlib.sha256(frozen_text.encode()).hexdigest() != event["opening_sha256"]
        or not count
        or ledger["calls"][:count] != frozen["calls"]
        or any(ledger["conversation_activities"].get(ref) != a for ref, a in admitted.items())
        or event["held_gross_usd"] != held_gross
        or ledger["max_usd"] != frozen["max_usd"]
        or (not terminal and ledger["max_calls"] != frozen["max_calls"])
        or ledger["approval_ref"] != frozen["approval_ref"]
        or len(ledger["calls"]) - count > event["max_new_calls"]
        or event["max_new_calls"] > ledger["max_calls"] - count
        or any(
            c["status"] != "COMPLETED"
            or c.get("input_tokens") is None
            or c.get("output_tokens") is None
            for c in frozen["calls"]
        )
    ):
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_CONTINUATION_INVALID")
    held = max(event["held_gross_usd"], sum(c["charged_usd"] for c in frozen["calls"]))
    return float(held + sum(c["charged_usd"] for c in ledger["calls"][count:]))


class LocalAcceptanceBudget:
    def __init__(
        self,
        provider: ModelPort,
        path: Path,
        input_price: float,
        output_price: float,
        *,
        continuation: LocalBudgetContinuation | None = None,
        output_capacity_policy: OutputCapacityPolicy | None = None,
        lock_timeout_seconds: float = 300,
    ):
        self.provider, self.path = provider, path
        self.require_single_attempt = False
        self.input_price, self.output_price = input_price, output_price
        self.continuation = continuation
        self.output_capacity_policy = output_capacity_policy
        self._lock = LocalModelLock(
            path.with_suffix(".dispatch.lock"), acquisition_timeout_seconds=lock_timeout_seconds
        )
        self._conversation_pre_dispatch: Callable[[str], Awaitable[None]] | None = None
        self._conversation_output_check: Callable[[ModelResponse, type[BaseModel]], None] | None = (
            None
        )
        self._conversation_binding_fingerprint: str | None = None
        self._conversation_activity: ContextVar[str | None] = ContextVar(
            "conversation_activity", default=None
        )

    def _save(self, ledger: dict[str, Any]) -> None:
        # Reservation must be protected and durable before dispatch. A unique
        # exclusive file avoids following a stale or attacker-created .pending.
        # On failure retain any private temporary state; never adopt it as a
        # ledger or silently retry an external operation.
        descriptor, temporary = tempfile.mkstemp(
            prefix="." + self.path.name + "-", suffix=".pending", dir=self.path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            if os.name == "posix":
                os.fchmod(stream.fileno(), 0o600)
            stream.write(json.dumps(ledger, indent=2) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, self.path)
        if os.name == "posix":
            directory = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)

    def preflight_bounds(self, request: ModelRequest, output_type: type[BaseModel]) -> None:
        """No reservation or permission; dispatch rechecks the authoritative ledger."""
        ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
        if self.output_capacity_policy and request.capacity_policy_ref:
            if request.capacity_policy_ref != self.output_capacity_policy.digest:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_POLICY_CHANGED")
            request = self.output_capacity_policy.prepare(request, output_type)
            check_capacity(request, output_type)
        if ledger.get("conversation_capacity_policy"):
            return  # Profiles are checked again under the authoritative dispatch lock.
        if ledger.get("conversation_binding_fingerprint"):
            size = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + accounting_schema_bytes(output_type)
                + 1024
            )
            if (
                size > ledger["conversation_max_input_bytes"]
                or request.max_output_tokens > ledger["conversation_max_output_tokens"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_CALL_BOUND")

    def _check_sequence_tail(
        self,
        ledger: dict[str, Any],
        tail: ProspectiveModelTail,
        *,
        current_role: str | None = None,
        current_reservation: float = 0,
    ) -> None:
        """Conditional lookahead against this existing sole funded ledger."""
        try:
            self._check_sequence_ledger(ledger, tail, current_role, current_reservation)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN"
            ) from None

    def _check_sequence_ledger(
        self,
        ledger: dict[str, Any],
        tail: ProspectiveModelTail,
        current_role: str | None,
        current_reservation: float,
    ) -> None:
        calls = ledger.get("calls")
        if not isinstance(calls, list) or any(
            not isinstance(c, dict)
            or c.get("status") != "COMPLETED"
            or c.get("input_tokens") is None
            or c.get("output_tokens") is None
            or not isinstance(c.get("charged_usd"), (int, float))
            or isinstance(c["charged_usd"], bool)
            or not math.isfinite(c["charged_usd"])
            or c["charged_usd"] < 0
            for c in calls
        ):
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNRESOLVED"
            )
        incoming = ledger.get("input_token_price_ceiling_usd", self.input_price)
        outgoing = ledger.get("output_token_price_ceiling_usd", self.output_price)
        ceiling, maximum = ledger.get("max_usd"), ledger.get("max_calls")
        if (
            self.continuation is not None
            or ledger.get("conversation_continuation")
            or not ledger.get("approval_ref")
            or type(maximum) is not int
            or not isinstance(ceiling, (int, float))
            or isinstance(ceiling, bool)
            or not math.isfinite(ceiling)
            or ceiling <= 0
            or incoming != self.input_price
            or outgoing != self.output_price
            or incoming != tail.input_price_usd
            or outgoing != tail.output_price_usd
            or (
                self.output_capacity_policy is not None
                and self.output_capacity_policy != tail.policy
            )
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN")
        additional = tail.calls + int(current_role is not None)
        if len(calls) + additional > maximum:
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_MODEL_CALLS"
            )
        if conversation_spend(ledger) + current_reservation + tail.cost_usd > ceiling:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_COST")
        if ledger.get("conversation_binding_fingerprint"):
            activity = self._conversation_activity.get()
            admitted = ledger.get("conversation_activities", {}).get(activity)
            if (
                not activity
                or ledger.get("conversation_active") != activity
                or not admitted
                or admitted.get("status") != "ADMITTED"
                or not ledger.get("conversation_capacity_policy")
                or datetime.fromisoformat(ledger["conversation_expires_at"]) <= datetime.now(UTC)
            ):
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN"
                )
            from pib.model.capacity import ActivityCapacityPlan

            policy = OutputCapacityPolicy.model_validate(ledger["conversation_capacity_policy"])
            plan = ActivityCapacityPlan.model_validate(
                ledger["conversation_capacity_plans"][admitted["mode"]]
            )
            if policy != tail.policy:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN"
                )
            used = calls[admitted["opening_calls"] :]
            if len(used) + additional > admitted["calls_bound"]:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_MODEL_CALLS"
                )
            if (
                sum(c["charged_usd"] for c in used) + current_reservation + tail.cost_usd
                > admitted["amount_bound"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_COST")
            roles = dict(tail.role_calls)
            if current_role is not None:
                roles[current_role] = roles.get(current_role, 0) + 1
            for role in roles:
                try:
                    plan.group(role)
                except ValueError:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_ROLES"
                    ) from None
            for group in plan.groups:
                if (
                    sum(c.get("capacity_role") in group.roles for c in used)
                    + sum(n for role, n in roles.items() if role in group.roles)
                    > group.calls
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_ROLES"
                    )

    async def preflight_sequence(self, tail: ProspectiveModelTail) -> None:
        """No reservation, release, external call or authority amendment."""
        async with self._lock:
            try:
                ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN"
                ) from None
            self._check_sequence_tail(ledger, tail)

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        with model_call_context(request):
            return await self._generate(request, output_type)

    async def execute_discovery(
        self,
        request: ToolRequest,
        maximum_usd: float,
        dispatch: Callable[[], Awaitable[ToolResponse]],
    ) -> ToolResponse:
        """Charge paid discovery to the same finite allowance as model/privacy work.

        Runtime still owns tool authority, immutable receipts and replay. The local
        dispatch lock serializes this reservation with every model reservation.
        Tool calls consume one allowance slot and zero language-model tokens.
        """
        if isinstance(maximum_usd, bool) or not math.isfinite(maximum_usd) or maximum_usd <= 0:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "DISCOVERY_COST_BOUND_REQUIRED")
        async with self._lock:
            ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if ledger.get("reservation_bound_exceeded"):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_BOUND_EXCEEDED")
            if ledger.get("conversation_binding_fingerprint") or self._conversation_pre_dispatch:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "DISCOVERY_SHARED_FUNDING_REQUIRED"
                )
            if ledger.get("single_attempt_per_operation") is not True:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_SINGLE_ATTEMPT_REQUIRED")
            retained = self.continuation.retained_indices(ledger) if self.continuation else set()
            if any(
                (
                    c["status"] != "COMPLETED"
                    or c.get("input_tokens") is None
                    or c.get("output_tokens") is None
                )
                and i not in retained
                for i, c in enumerate(ledger["calls"])
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_UNSETTLED")
            operation_hash = fingerprint(request.operation_ref)
            if any(c["operation_hash"] == operation_hash for c in ledger["calls"]):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_RETRY_DENIED")
            if (
                not ledger.get("approval_ref")
                or len(ledger["calls"]) >= ledger["max_calls"]
                or conversation_spend(ledger) + maximum_usd > ledger["max_usd"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_CEILING")
            call: dict[str, Any] = {
                "kind": "DISCOVERY",
                "accounting_version": "shared-discovery-accounting-v0.1",
                "operation_hash": operation_hash,
                "tool_name": request.tool_name,
                "prompt_version": "discovery:" + request.tool_name + ":" + request.tool_version,
                "status": "STARTED",
                "charged_usd": maximum_usd,
                "reservation_ceiling_usd": maximum_usd,
            }
            ledger["calls"].append(call)
            self._save(ledger)
            try:
                response = ToolResponse.model_validate_json((await dispatch()).model_dump_json())
            except BaseException as error:
                call["status"] = "AMBIGUOUS_OR_FAILED"
                call["failure_code"] = (
                    error.error.code
                    if isinstance(error, PortError)
                    else "DISCOVERY_DISPATCH_FAILED"
                )
                self._save(ledger)
                raise
            call.update(
                status="COMPLETED",
                charged_usd=response.cost_usd,
                input_tokens=0,
                output_tokens=0,
            )
            # The amount is retained even for an overrun. Future dispatch must stop;
            # no unknown fee is released and no provider response is stored here.
            if response.cost_usd > maximum_usd:
                call["status"] = "AMBIGUOUS_OR_FAILED"
            self._save(ledger)
            return response

    async def _generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if self._conversation_pre_dispatch is not None and not has_model_dispatch_scope():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_ACTIVITY_REQUIRED")
        await revalidate_model_dispatch_scope()
        activity = self._conversation_activity.get()
        if self._conversation_pre_dispatch is not None and activity:
            await self._conversation_pre_dispatch(activity)
        if self.output_capacity_policy and request.capacity_policy_ref:
            if request.capacity_policy_ref != self.output_capacity_policy.digest:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_POLICY_CHANGED")
            request = self.output_capacity_policy.prepare(request, output_type)
        check_capacity(request, output_type)
        # A local runtime has one worker process. Serialize its reservations and
        # persist before provider dispatch; restart retains used/ambiguous slots.
        academic_demo = os.environ.get("PIB_ACADEMIC_DEMO") == "1"
        async with self._lock:
            ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if ledger.get("reservation_bound_exceeded"):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_BOUND_EXCEEDED")
            if (
                self.require_single_attempt
                and ledger.get("single_attempt_per_operation") is not True
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_SINGLE_ATTEMPT_REQUIRED")
            if ledger.get("conversation_binding_fingerprint"):
                activity = self._conversation_activity.get()
                admitted = ledger.get("conversation_activities", {}).get(activity)
                if (
                    not activity
                    or (
                        ledger.get("conversation_continuation", {}).get("version")
                        == "conversation-continuation-v0.3"
                        and ledger["conversation_binding_fingerprint"]
                        != self._conversation_binding_fingerprint
                    )
                    or (
                        ledger.get("conversation_output_limits_required")
                        and self._conversation_output_check is None
                    )
                    or self._conversation_pre_dispatch is None
                    or datetime.fromisoformat(ledger["conversation_expires_at"])
                    <= datetime.now(UTC)
                    or ledger.get("conversation_active") != activity
                    or not admitted
                    or admitted["status"] != "ADMITTED"
                    or len(ledger["calls"]) - admitted["opening_calls"] >= admitted["calls_bound"]
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_ACTIVITY_REQUIRED"
                    )
                size = (
                    len(request.instructions.encode())
                    + len(request.input_json.encode())
                    + accounting_schema_bytes(output_type)
                    + 1024
                )
                profile_body = ledger.get("conversation_capacity_policy")
                if profile_body:
                    from pib.model.capacity import ActivityCapacityPlan

                    policy = OutputCapacityPolicy.model_validate(profile_body)
                    if (
                        self.continuation is not None
                        or ledger.get("conversation_continuation")
                        or self.output_capacity_policy != policy
                        or request.capacity_policy_ref != policy.digest
                    ):
                        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_POLICY_CHANGED")
                    plan = ActivityCapacityPlan.model_validate(
                        ledger["conversation_capacity_plans"][admitted["mode"]]
                    )
                    try:
                        group = plan.group(request.capacity_role or "")
                    except ValueError:
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_ROLE_NOT_ADMITTED"
                        ) from None
                    used_group = sum(
                        c.get("capacity_role") in group.roles
                        for c in ledger["calls"][admitted["opening_calls"] :]
                    )
                    if used_group >= group.calls:
                        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPACITY_ROLE_EXHAUSTED")
                elif (
                    size > ledger["conversation_max_input_bytes"]
                    or request.max_output_tokens > ledger["conversation_max_output_tokens"]
                ):
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_CALL_BOUND")
            retained = self.continuation.retained_indices(ledger) if self.continuation else set()
            if ledger.get("single_attempt_per_operation"):
                if any(
                    (
                        call["status"] != "COMPLETED"
                        or call.get("input_tokens") is None
                        or call.get("output_tokens") is None
                    )
                    and i not in retained
                    for i, call in enumerate(ledger["calls"])
                ):
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_UNSETTLED")
                if any(
                    call["operation_hash"] == fingerprint(request.operation_ref)
                    for call in ledger["calls"]
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_RETRY_DENIED"
                    )
            # A fresh approved allowance may cover an unchanged provider path
            # with conservative tariff ceilings (e.g. cache writes / auto tier).
            # Legacy allowances keep their configured rates and call behavior.
            input_price = ledger.get("input_token_price_ceiling_usd", self.input_price)
            output_price = ledger.get("output_token_price_ceiling_usd", self.output_price)
            if any(
                not isinstance(rate, (int, float))
                or isinstance(rate, bool)
                or not math.isfinite(rate)
                or rate < baseline
                for rate, baseline in (
                    (input_price, self.input_price),
                    (output_price, self.output_price),
                )
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_TARIFF_INVALID")
            quoted_input_bytes = input_bytes(request, output_type)
            if os.environ.get("PIB_COMPANION_E001_SNAPSHOT_ONLY") == "1":
                if not academic_demo or ledger["max_usd"] != 5:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "E001_ALLOWANCE_NOT_ADMITTED")
                _companion_admission(request, quoted_input_bytes, input_price, output_price)
            reservation = (
                quoted_input_bytes * input_price + request.max_output_tokens * output_price
            )
            prospective = current_model_tail()
            if prospective is not None:
                try:
                    if (
                        request.capacity_role is None
                        or request.capacity_policy_ref != prospective.policy.digest
                    ):
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED,
                            "CORRECTION_SEQUENCE_FUNDED_UNKNOWN",
                        )
                    self._check_sequence_tail(
                        ledger,
                        prospective,
                        current_role=request.capacity_role,
                        current_reservation=reservation,
                    )
                except PortError as error:
                    raise execution_failure(error, request, "BEFORE_DISPATCH") from None
            event = ledger.get("conversation_continuation")
            if event and (
                ledger.get("conversation_campaign_stopped")
                or activity in json.loads(event["frozen_ledger_json"])["conversation_activities"]
                or len(ledger["calls"])
                >= len(json.loads(event["frozen_ledger_json"])["calls"]) + event["max_new_calls"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_CAMPAIGN_STOPPED")
            used = conversation_spend(ledger)
            if (
                not ledger.get("approval_ref")
                or len(ledger["calls"]) >= ledger["max_calls"]
                or used + reservation > ledger["max_usd"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_CEILING")
            call = {
                "operation_hash": fingerprint(request.operation_ref),
                "prompt_version": request.prompt_version,
                "status": "STARTED",
                "charged_usd": reservation,
                "input_token_price_ceiling_usd": input_price,
                "output_token_price_ceiling_usd": output_price,
            }
            if request.capacity_policy_ref:
                call.update(
                    capacity_policy_ref=request.capacity_policy_ref,
                    capacity_role=request.capacity_role,
                    reserved_input_bytes=input_bytes(request, output_type),
                    reserved_output_tokens=request.max_output_tokens,
                )
            if ledger.get("conversation_binding_fingerprint"):
                call["reserved_input_bytes"] = size
                call["reserved_output_tokens"] = request.max_output_tokens
            ledger["calls"].append(call)
            binding = current_binding()
            if binding is not None:
                call.update(provider=binding.provider, model=binding.model)
                evidence = wire_schema_evidence(output_type, binding.provider)
                if evidence is not None:
                    call["provider_schema"] = evidence
            self._save(ledger)
            started = time.monotonic()
            await trace(
                "LOCAL_LEDGER_RESERVED",
                reservation_ceiling_usd=reservation,
                operation_hash=call["operation_hash"],
                accounting_source="LOCAL_LEDGER",
            )
            try:
                response = await self.provider.generate(request, output_type)
            except BaseException as error:
                call["status"] = "AMBIGUOUS_OR_FAILED"
                settled_cost: float | None = None
                if (
                    isinstance(error, PortError)
                    and error.error.model_execution is not None
                    and error.error.model_execution.operation_ref == request.operation_ref
                ):
                    # Preserve known fees/usage independently of the held amount.
                    # This neither settles a failed call nor releases its reserve;
                    # omit the raw operation ref to keep this ledger content-free.
                    evidence = error.error.model_execution.model_dump(mode="json")
                    call["execution_evidence"] = {
                        key: evidence[key]
                        for key in (
                            "version",
                            "phase",
                            "provider",
                            "model",
                            "provider_response_ref",
                            "input_tokens",
                            "output_tokens",
                            "cost_usd",
                            "cache_read_input_tokens",
                            "cache_write_input_tokens",
                            "provider_effort",
                        )
                        if key in evidence
                    }
                if isinstance(error, PortError) and error.error.diagnostics is not None:
                    call["diagnostics"] = error.error.diagnostics.model_dump(mode="json")
                    call["failure_code"] = error.error.code
                else:
                    call["diagnostics"] = ModelFailureDiagnostics(
                        operation_fingerprint=hashlib.sha256(
                            request.operation_ref.encode()
                        ).hexdigest(),
                        model_fingerprint=hashlib.sha256(b"unknown").hexdigest(),
                        completion_status="unknown",
                        financial_exposure="UNCONFIRMED",
                        max_output_tokens=request.max_output_tokens,
                        latency_ms=round((time.monotonic() - started) * 1000),
                    ).model_dump(mode="json")
                    call["failure_code"] = (
                        error.error.code
                        if isinstance(error, PortError)
                        else (
                            "LOCAL_TIMEOUT"
                            if isinstance(error, TimeoutError)
                            else "LOCAL_DISPATCH_FAILURE"
                        )
                    )
                # Even reported usage is not automatic permission to settle a
                # failed operation or release its conservative reservation.
                if ledger.get("conversation_continuation"):
                    ledger["conversation_campaign_stopped"] = "PROVIDER_AMBIGUOUS_OR_FAILED"
                if academic_demo:
                    ev = call.get("execution_evidence", {})
                    if (
                        ev.get("phase") == "AFTER_RESPONSE"
                        and ev.get("input_tokens") is not None
                        and ev.get("output_tokens") is not None
                        and isinstance(ev.get("cost_usd"), (int, float))
                    ):
                        # Settle the evidenced usage even though the operation failed.
                        call["status"] = "COMPLETED"
                        call["input_tokens"] = ev["input_tokens"]
                        call["output_tokens"] = ev["output_tokens"]
                        settled_cost = ev["cost_usd"]
                        call["charged_usd"] = settled_cost
                        if settled_cost > reservation:
                            ledger["reservation_bound_exceeded"] = True
                    elif (
                        ev.get("phase") == "BEFORE_DISPATCH"
                        and ev.get("provider_response_ref") is None
                        and ev.get("input_tokens") is None
                        and ev.get("output_tokens") is None
                        and ev.get("cost_usd") is None
                    ):
                        # A trusted dispatch guard refused the operation before transport.
                        ledger["calls"].pop()
                        settled_cost = 0.0
                self._save(ledger)
                await trace(
                    "LOCAL_LEDGER_OUTCOME",
                    accounting_source="LOCAL_LEDGER",
                    financial_outcome="UNRESOLVED" if settled_cost is None else "SETTLED",
                    settled_accounting_usd=settled_cost,
                    held_reservation_ceiling_usd=reservation if settled_cost is None else 0.0,
                    operation_hash=call["operation_hash"],
                )
                if academic_demo and settled_cost is None and isinstance(error, PortError):
                    raise execution_failure(error, request, "DISPATCH") from None
                raise
            counted = (
                response.usage.input_tokens is not None and response.usage.output_tokens is not None
            )
            priced = counted and (
                not academic_demo
                or response.provider != "openai"
                or response.usage.cost_usd is not None
            )
            if priced:
                call.update(
                    input_tokens=response.usage.input_tokens,
                    output_tokens=response.usage.output_tokens,
                )
                call["charged_usd"] = (
                    response.usage.cost_usd
                    if response.usage.cost_usd is not None
                    else (
                        response.usage.input_tokens * input_price
                        + response.usage.output_tokens * output_price
                    )
                )
            if response.usage.reasoning_tokens is not None:
                call["reasoning_tokens"] = response.usage.reasoning_tokens
            settled = priced or not academic_demo
            call["status"] = "COMPLETED" if settled else "AMBIGUOUS_OR_FAILED"
            over_bound = academic_demo and call["charged_usd"] > reservation
            if over_bound:
                ledger["reservation_bound_exceeded"] = True
            call.update(provider=response.provider, model=response.model)
            if response.schema_evidence is not None:
                call["provider_schema"] = response.schema_evidence.model_dump(mode="json")
            for key in ("cache_read_input_tokens", "cache_write_input_tokens", "provider_effort"):
                value = getattr(response.usage, key)
                if value is not None:
                    call[key] = value
            self._save(ledger)
            await trace(
                "LOCAL_LEDGER_OUTCOME",
                accounting_source="LOCAL_LEDGER",
                financial_outcome="SETTLED" if settled else "UNRESOLVED",
                settled_accounting_usd=call["charged_usd"] if settled else None,
                held_reservation_ceiling_usd=0.0 if settled else reservation,
                operation_hash=call["operation_hash"],
                cost_basis="USAGE_TARIFF" if priced else "CONSERVATIVE_CEILING",
            )
            if over_bound:
                raise execution_failure(
                    fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_BOUND_EXCEEDED"),
                    request,
                    "AFTER_RESPONSE",
                    response.model_copy(
                        update={
                            "usage": response.usage.model_copy(
                                update={"cost_usd": call["charged_usd"]}
                            )
                        }
                    ),
                )
            if not settled:
                raise execution_failure(
                    fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_UNSETTLED"),
                    request,
                    "AFTER_RESPONSE",
                )
            if self._conversation_output_check:
                # Charge/usage is already durably recorded. Reject oversize
                # semantics before privacy loops, critic calls or owner effects.
                try:
                    self._conversation_output_check(response, output_type)
                except BaseException:
                    if ledger.get("conversation_continuation"):
                        ledger["conversation_campaign_stopped"] = "OUTPUT_BOUND_FAILED"
                        self._save(ledger)
                    raise
            return response

    async def stop_campaign(self, reason: str) -> bool:
        """Deny future dispatch; never release any held/reserved exposure."""
        if reason not in {"PRIVACY_VETO", "EXECUTION_FAILED", "SEMANTIC_VETO", "OWNER_STOP"}:
            raise ValueError("unknown campaign stop code")
        async with self._lock:
            ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if ledger.get("conversation_continuation") and not ledger.get(
                "conversation_campaign_stopped"
            ):
                ledger["conversation_campaign_stopped"] = reason
                self._save(ledger)
            return bool(ledger.get("conversation_continuation"))
