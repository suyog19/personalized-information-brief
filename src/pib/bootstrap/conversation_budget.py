"""One inclusive existing local model allowance, with bounded whole-activity admission.

The model ledger remains the sole charge owner. This is an admission/serialization
barrier, not another money ledger, refill mechanism or reserve-release authority.
"""

import importlib
import json
import os
from typing import Any, Literal

from pydantic import AwareDatetime, Field

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.model.local_model_lock import LocalModelLock
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


class ConversationFinancialBinding(Contract):
    operating_limits: ConversationOperatingLimits | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    version: Literal["conversation-financial-binding-v0.1"] = "conversation-financial-binding-v0.1"
    approval_ref: str = Field(min_length=1, max_length=256)
    owner: Principal
    programme_ref: str = Field(min_length=1, max_length=256)
    expires_at: AwareDatetime
    stage: Literal["DEVELOPMENT", "UAT"]
    tariff_ref: str = Field(min_length=1, max_length=256)
    provider: str = Field(min_length=1, max_length=128)
    model: str = Field(min_length=1, max_length=128)
    input_price_usd: float = Field(gt=0, allow_inf_nan=False)
    output_price_usd: float = Field(gt=0, allow_inf_nan=False)
    opening_calls: int = Field(ge=0)
    opening_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    total_ceiling_usd: float = Field(gt=0, allow_inf_nan=False)
    max_calls: int = Field(ge=1)
    max_turns: int = Field(ge=1, le=100)
    # Includes semantic, privacy, minimization, all reviews and terminal rendering.
    calls_per_question: int = Field(ge=3)
    calls_per_investigation: int = Field(ge=8)
    calls_per_feedback: int = Field(ge=6)
    max_input_bytes_per_call: int = Field(ge=1024, le=240000)
    max_output_tokens_per_call: int = Field(ge=800, le=16000)
    paid_non_model_tools: Literal[False] = False
    single_worker: Literal[True] = True


class ConversationAllowance:
    def __init__(
        self,
        model: LocalAcceptanceBudget,
        privacy: LocalKnowledgePrivacy,
        binding: ConversationFinancialBinding,
    ) -> None:
        if privacy.model is not model or os.environ.get("WEB_CONCURRENCY", "1") != "1":
            raise ValueError("conversation requires one shared model/privacy allowance and worker")
        if (
            model.input_price != binding.input_price_usd
            or model.output_price != binding.output_price_usd
            or model.continuation is not None
        ):
            raise ValueError("conversation tariff/continuation composition incompatible")
        self.model, self.privacy, self.binding = model, privacy, binding
        # One process owns this optional composition for its lifetime. Other model
        # instances cannot dispatch using the bound ledger without its task context.
        self._writer_lease = model.path.with_suffix(".conversation.lock").open("a+b")
        try:
            self._writer_lease.seek(0)
            if os.name == "nt":
                import msvcrt

                if self._writer_lease.read(1) == b"":
                    self._writer_lease.write(b"0")
                    self._writer_lease.flush()
                self._writer_lease.seek(0)
                msvcrt.locking(self._writer_lease.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl = importlib.import_module("fcntl")
                fcntl.flock(self._writer_lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._writer_lease.close()
            raise ValueError("conversation ledger already has a writer") from None
        self._lock = LocalModelLock()
        ledger = self._ledger()
        self._validate(ledger)
        digest = fingerprint(binding.model_dump(mode="json"))
        if ledger.get("conversation_binding_fingerprint", digest) != digest:
            raise ValueError("existing conversation financial binding differs")
        ledger["conversation_expires_at"] = binding.expires_at.isoformat()
        ledger["conversation_binding_fingerprint"] = digest
        ledger["conversation_max_input_bytes"] = binding.max_input_bytes_per_call
        ledger["conversation_max_output_tokens"] = binding.max_output_tokens_per_call
        if binding.operating_limits:
            model._conversation_output_check = binding.operating_limits.check_output
            ledger["conversation_output_limits_required"] = True
        self.model._save(ledger)

    def _ledger(self) -> dict[str, Any]:
        value: dict[str, Any] = json.loads(self.model.path.read_text(encoding="utf-8-sig"))
        return value

    def _validate(self, ledger: dict[str, Any]) -> None:
        b = self.binding
        prefix = ledger["calls"][: b.opening_calls]
        if (
            ledger.get("approval_ref") != b.approval_ref
            or ledger.get("single_attempt_per_operation") is not True
            or ledger.get("max_usd") != b.total_ceiling_usd
            or ledger.get("max_calls") != b.max_calls
            or ledger.get("input_token_price_ceiling_usd", b.input_price_usd) != b.input_price_usd
            or ledger.get("output_token_price_ceiling_usd", b.output_price_usd)
            != b.output_price_usd
            or sum(c["charged_usd"] for c in ledger["calls"]) > b.total_ceiling_usd
            or len(prefix) != b.opening_calls
            or fingerprint(prefix) != b.opening_fingerprint
            or b.expires_at <= utc_now()
            or any(
                c["status"] != "COMPLETED"
                or c.get("input_tokens") is None
                or c.get("output_tokens") is None
                for c in ledger["calls"]
            )
        ):
            raise ValueError("conversation allowance unavailable or unresolved")

    async def admit(self, principal: Principal, turn_ref: str, mode: str) -> None:
        async with self._lock:
            if principal != self.binding.owner:
                raise ValueError("conversation programme owner differs")
            async with self.model._lock:
                ledger = self._ledger()
                self._validate(ledger)
                activities = ledger.setdefault("conversation_activities", {})
                active = ledger.get("conversation_active")
                if turn_ref in activities:
                    if activities[turn_ref]["status"] == "DENIED_UNDISPATCHED":
                        raise ValueError("rejected admission identity cannot be reactivated")
                    if activities[turn_ref]["mode"] != mode:
                        raise ValueError("conversation activity reuse differs")
                    return
                if active is not None or len(activities) >= self.binding.max_turns:
                    raise ValueError("conversation allowance busy or exhausted")
                calls = {
                    "QUESTION": self.binding.calls_per_question,
                    "INVESTIGATE": self.binding.calls_per_investigation,
                    "FEEDBACK": self.binding.calls_per_feedback,
                }[mode]
                amount = calls * (
                    self.binding.max_input_bytes_per_call * self.binding.input_price_usd
                    + self.binding.max_output_tokens_per_call * self.binding.output_price_usd
                )
                if (
                    len(ledger["calls"]) + calls > self.binding.max_calls
                    or sum(c["charged_usd"] for c in ledger["calls"]) + amount
                    > self.binding.total_ceiling_usd
                ):
                    raise ValueError(
                        "insufficient whole-activity capacity including terminal assurance"
                    )
                activities[turn_ref] = {
                    "mode": mode,
                    "opening_calls": len(ledger["calls"]),
                    "calls_bound": calls,
                    "amount_bound": amount,
                    "binding_fingerprint": fingerprint(self.binding.model_dump(mode="json")),
                    "status": "ADMITTED",
                }
                ledger["conversation_active"] = turn_ref
                self.model._save(ledger)

    async def check(self, principal: Principal, turn_ref: str) -> None:
        async with self.model._lock:
            ledger = self._ledger()
            self._validate(ledger)
            entry = ledger.get("conversation_activities", {}).get(turn_ref)
            if (
                principal != self.binding.owner
                or not entry
                or entry["binding_fingerprint"] != fingerprint(self.binding.model_dump(mode="json"))
                or ledger.get("conversation_active") != turn_ref
                or len(ledger["calls"]) - entry["opening_calls"] > entry["calls_bound"]
            ):
                raise ValueError("conversation activity admission unavailable")
            self.model._conversation_activity.set(turn_ref)

    async def abandon_unstarted(self, principal: Principal, turn_ref: str) -> None:
        """Close a rejected admission only with proof no provider reservation exists.

        Caller also proves no database execution was admitted. The content-free
        receipt remains; this never deletes or releases a charge/reservation.
        """
        async with self.model._lock:
            ledger = self._ledger()
            entry = ledger.get("conversation_activities", {}).get(turn_ref)
            if (
                principal == self.binding.owner
                and entry
                and entry["status"] == "ADMITTED"
                and ledger.get("conversation_active") == turn_ref
                and len(ledger["calls"]) == entry["opening_calls"]
            ):
                entry["status"] = "DENIED_UNDISPATCHED"
                ledger["conversation_active"] = None
                self.model._save(ledger)

    async def settled(self, principal: Principal, turn_ref: str) -> bool:
        async with self.model._lock:
            entry = self._ledger().get("conversation_activities", {}).get(turn_ref)
            return bool(
                principal == self.binding.owner and entry and entry["status"] == "COMPLETED"
            )

    async def complete(self, principal: Principal, turn_ref: str) -> None:
        async with self.model._lock:
            ledger = self._ledger()
            entry = ledger.get("conversation_activities", {}).get(turn_ref)
            if principal == self.binding.owner and entry and entry["status"] == "COMPLETED":
                return
        await self.check(principal, turn_ref)
        # Only bounded settled work may close its admission barrier. Unknown monetary
        # reservations are never released, and the existing charge ledger is preserved.
        async with self.model._lock:
            ledger = self._ledger()
            self._validate(ledger)
            ledger["conversation_activities"][turn_ref]["status"] = "COMPLETED"
            ledger["conversation_active"] = None
            self.model._save(ledger)
