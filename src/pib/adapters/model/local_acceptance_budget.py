"""Optional persistent, content-free ceiling for an explicitly funded local run."""

import json
import math
import os
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_model_lock import LocalModelLock
from pib.core.errors import ErrorCategory
from pib.core.types import Contract, PositiveInt, Text
from pib.model.guarded import has_model_dispatch_scope, revalidate_model_dispatch_scope
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema
from pib.runtime.policy import fail, fingerprint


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


class LocalAcceptanceBudget:
    def __init__(
        self,
        provider: ModelPort,
        path: Path,
        input_price: float,
        output_price: float,
        *,
        continuation: LocalBudgetContinuation | None = None,
    ):
        self.provider, self.path = provider, path
        self.input_price, self.output_price = input_price, output_price
        self.continuation = continuation
        self._lock = LocalModelLock()
        self._conversation_pre_dispatch: Callable[[str], Awaitable[None]] | None = None
        self._conversation_output_check: Callable[[ModelResponse, type[BaseModel]], None] | None = (
            None
        )
        self._conversation_activity: ContextVar[str | None] = ContextVar(
            "conversation_activity", default=None
        )

    def _save(self, ledger: dict[str, Any]) -> None:
        temporary = self.path.with_suffix(".pending")
        temporary.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, self.path)

    def preflight_bounds(self, request: ModelRequest, output_type: type[BaseModel]) -> None:
        """No reservation or permission; dispatch rechecks the authoritative ledger."""
        ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
        if ledger.get("conversation_binding_fingerprint"):
            size = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + len(json.dumps(structured_schema(output_type)).encode())
                + 1024
            )
            if (
                size > ledger["conversation_max_input_bytes"]
                or request.max_output_tokens > ledger["conversation_max_output_tokens"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_CALL_BOUND")

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if self._conversation_pre_dispatch is not None and not has_model_dispatch_scope():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_ACTIVITY_REQUIRED")
        await revalidate_model_dispatch_scope()
        activity = self._conversation_activity.get()
        if self._conversation_pre_dispatch is not None and activity:
            await self._conversation_pre_dispatch(activity)
        # A local runtime has one worker process. Serialize its reservations and
        # persist before provider dispatch; restart retains used/ambiguous slots.
        async with self._lock:
            ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if ledger.get("conversation_binding_fingerprint"):
                activity = self._conversation_activity.get()
                admitted = ledger.get("conversation_activities", {}).get(activity)
                if (
                    not activity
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
                    + len(json.dumps(structured_schema(output_type)).encode())
                    + 1024
                )
                if (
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
            reservation = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + len(json.dumps(structured_schema(output_type)).encode())
                + 1024
            ) * input_price + request.max_output_tokens * output_price
            used = sum(call["charged_usd"] for call in ledger["calls"])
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
            if ledger.get("conversation_binding_fingerprint"):
                call["reserved_input_bytes"] = size
                call["reserved_output_tokens"] = request.max_output_tokens
            ledger["calls"].append(call)
            self._save(ledger)
            try:
                response = await self.provider.generate(request, output_type)
            except BaseException:
                call["status"] = "AMBIGUOUS_OR_FAILED"
                self._save(ledger)
                raise
            if response.usage.input_tokens is not None and response.usage.output_tokens is not None:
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
            call["status"] = "COMPLETED"
            self._save(ledger)
            if self._conversation_output_check:
                # Charge/usage is already durably recorded. Reject oversize
                # semantics before privacy loops, critic calls or owner effects.
                self._conversation_output_check(response, output_type)
            return response
