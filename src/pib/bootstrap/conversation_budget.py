"""One inclusive existing local model allowance, with bounded whole-activity admission.

The model ledger remains the sole charge owner. This is an admission/serialization
barrier, not another money ledger, refill mechanism or reserve-release authority.
"""

import hashlib
import importlib
import json
import os
from datetime import datetime
from typing import Any, Literal

from pydantic import AwareDatetime, Field, JsonValue

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget, conversation_spend
from pib.adapters.model.local_knowledge_privacy import (
    TASK_INSTRUCTIONS,
    TASK_POLICY_VERSION,
    LocalKnowledgePrivacy,
    TaskPrivacyDecision,
)
from pib.adapters.model.local_model_lock import LocalModelLock
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.bootstrap.conversation_terminal import TerminalStudyProof
from pib.core.errors import PortError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.memory.task_privacy import TASK_PRIVACY_VERSION
from pib.model.capacity import ActivityCapacityPlan, OutputCapacityPolicy
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


def task_policy_fingerprint() -> str:
    return fingerprint(
        [
            TASK_PRIVACY_VERSION,
            TASK_POLICY_VERSION,
            TASK_INSTRUCTIONS,
            TaskPrivacyDecision.model_json_schema(),
        ]
    )


class ConversationContinuationAmendment(Contract):
    version: Literal[
        "conversation-continuation-v0.1",
        "conversation-continuation-v0.2",
        "conversation-continuation-v0.3",
    ] = "conversation-continuation-v0.1"
    amendment_ref: str = Field(min_length=1, max_length=256)
    attempt_ref: str = Field(min_length=1, max_length=128)
    opening_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    prior_binding: dict[str, JsonValue]
    max_new_calls: int = Field(ge=1)
    task_policy_fingerprint: str | None = Field(default=None, exclude_if=lambda v: v is None)
    successor_programme_ref: str | None = Field(default=None, exclude_if=lambda v: v is None)
    successor_programme_fingerprint: str | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class ConversationFinancialBinding(Contract):
    output_capacity_policy: OutputCapacityPolicy | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    continuation: ConversationContinuationAmendment | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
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


def conversation_preflight(
    binding: ConversationFinancialBinding,
    ledger: dict[str, Any],
    mode: str,
    capacity_plans: dict[str, ActivityCapacityPlan] | None = None,
) -> dict[str, Any]:
    """Read-only cold-start explanation, including ledgers admission must reject.

    Never grants authority or releases a reservation. Admission and dispatch
    independently revalidate configuration and the authoritative ledger.
    """
    policy = binding.output_capacity_policy
    calls = {
        "QUESTION": binding.calls_per_question,
        "INVESTIGATE": binding.calls_per_investigation,
        "FEEDBACK": binding.calls_per_feedback,
    }[mode]
    amount = calls * (
        binding.max_input_bytes_per_call * binding.input_price_usd
        + binding.max_output_tokens_per_call * binding.output_price_usd
    )
    groups = []
    if policy is not None:
        if capacity_plans is None or mode not in capacity_plans:
            return {"feasible": False, "reasons": ["ACTIVITY_PLAN_REQUIRED"], "advisory_only": True}
        plan = capacity_plans[mode]
        amount = plan.reserve(policy, binding.input_price_usd, binding.output_price_usd)
        groups = [
            {
                "calls": g.calls,
                "operations": {
                    role: {
                        **policy.profile(role).model_dump(mode="json"),
                        "input_bound_usd": policy.profile(role).max_input_bytes
                        * binding.input_price_usd,
                        "output_bound_usd": policy.profile(role).max_output_tokens
                        * binding.output_price_usd,
                    }
                    for role in g.roles
                },
            }
            for g in plan.groups
        ]
    reasons = []
    unsettled = sum(c["status"] != "COMPLETED" for c in ledger["calls"])
    if unsettled:
        reasons.append("UNSETTLED_OPERATIONS")
    if binding.continuation is not None and policy is not None:
        reasons.append("PROFILE_CONTINUATION_UNSUPPORTED")
    if (ledger.get("max_usd"), ledger.get("max_calls")) != (
        binding.total_ceiling_usd,
        binding.max_calls,
    ):
        reasons.append("ALLOWANCE_INCOMPATIBLE")
    if ledger.get(
        "conversation_binding_fingerprint", fingerprint(binding.model_dump(mode="json"))
    ) != fingerprint(binding.model_dump(mode="json")):
        reasons.append("BINDING_CHANGED")
    if (
        policy is not None
        and ledger.get("conversation_binding_fingerprint")
        and (
            ledger.get("conversation_capacity_policy") != policy.model_dump(mode="json")
            or ledger.get("conversation_capacity_plans")
            != {k: v.model_dump(mode="json") for k, v in (capacity_plans or {}).items()}
        )
    ):
        reasons.append("CAPACITY_CONFIGURATION_CHANGED")
    if ledger.get("conversation_campaign_stopped"):
        reasons.append("CAMPAIGN_STOPPED")
    if binding.expires_at <= utc_now():
        reasons.append("ALLOWANCE_EXPIRED")
    if ledger.get("conversation_active") is not None:
        reasons.append("ACTIVITY_BUSY")
    if policy is not None and plan.calls != calls:
        reasons.append("ACTIVITY_PLAN_CALLS_DIFFER")
    if len(ledger["calls"]) + calls > binding.max_calls:
        reasons.append("WHOLE_ACTIVITY_CALL_CAPACITY")
    try:
        if conversation_spend(ledger) + amount > binding.total_ceiling_usd:
            reasons.append("WHOLE_ACTIVITY_EXPENDITURE")
    except PortError:
        reasons.append("ALLOWANCE_UNRESOLVED_OR_INCOMPATIBLE")
    return {
        "feasible": not reasons,
        "reasons": reasons,
        "calls_bound": calls,
        "reserve_usd": amount,
        "groups": groups,
        "unsettled_operations": sum(c["status"] != "COMPLETED" for c in ledger["calls"]),
        "advisory_only": True,
    }


class ConversationAllowance:
    def __init__(
        self,
        model: LocalAcceptanceBudget,
        privacy: LocalKnowledgePrivacy,
        binding: ConversationFinancialBinding,
        *,
        terminal_proof: TerminalStudyProof | None = None,
        capacity_plans: dict[str, ActivityCapacityPlan] | None = None,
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
        self.capacity_plans = capacity_plans
        if binding.output_capacity_policy is not None:
            if (
                binding.continuation is not None
                or capacity_plans is None
                or binding.operating_limits is None
            ):
                raise ValueError(
                    "Profile accounting requires fresh bounded admission; no continuation"
                )
            if model.output_capacity_policy != binding.output_capacity_policy:
                raise ValueError("Shared model/profile policy differs")
            if any(
                capacity_plans[mode].calls != count
                for mode, count in {
                    "QUESTION": binding.calls_per_question,
                    "INVESTIGATE": binding.calls_per_investigation,
                    "FEEDBACK": binding.calls_per_feedback,
                }.items()
            ):
                raise ValueError("Profile plan does not cover full activity call bound")
        elif capacity_plans is not None:
            raise ValueError("Profile plan requires explicit capacity policy")
        # One process owns this optional composition for its lifetime. Other model
        # instances cannot dispatch using the bound ledger without its task context.
        self._writer_lease = model.path.with_suffix(".conversation.lock").open("a+b")
        try:
            self._writer_lease.seek(0)
            if os.name == "nt":
                msvcrt = importlib.import_module("msvcrt")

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
        try:
            if ledger.get("conversation_capacity_policy") and (
                binding.continuation is not None or binding.output_capacity_policy is None
            ):
                raise ValueError("Profile ledger cannot use legacy binding/continuation proofs")
            self._apply_amendment(ledger, terminal_proof)
            self._validate(ledger)
        except BaseException:
            self._writer_lease.close()
            raise
        digest = fingerprint(binding.model_dump(mode="json"))
        if ledger.get("conversation_binding_fingerprint", digest) != digest:
            self._writer_lease.close()
            raise ValueError("existing conversation financial binding differs")
        ledger["conversation_expires_at"] = binding.expires_at.isoformat()
        ledger["conversation_binding_fingerprint"] = digest
        ledger["conversation_max_input_bytes"] = binding.max_input_bytes_per_call
        ledger["conversation_max_output_tokens"] = binding.max_output_tokens_per_call
        if binding.output_capacity_policy:
            ledger["conversation_capacity_policy"] = binding.output_capacity_policy.model_dump(
                mode="json"
            )
            ledger["conversation_capacity_plans"] = {
                key: value.model_dump(mode="json") for key, value in (capacity_plans or {}).items()
            }
        if binding.operating_limits:
            model._conversation_output_check = binding.operating_limits.check_output
            ledger["conversation_output_limits_required"] = True
        self.model._save(ledger)
        self.model._conversation_binding_fingerprint = digest

    def _apply_amendment(
        self, ledger: dict[str, Any], proof: TerminalStudyProof | None = None
    ) -> None:
        amendment = self.binding.continuation
        if amendment is None:
            if ledger.get("conversation_continuation"):
                raise ValueError("continuation requires its exact amendment")
            return
        digest = fingerprint(amendment.model_dump(mode="json"))
        existing = ledger.get("conversation_continuation")
        if existing and existing["amendment_fingerprint"] == digest:
            return
        if amendment.version == "conversation-continuation-v0.3":
            self._terminal_disposition(ledger, proof)
            return
        old = ConversationFinancialBinding.model_validate(amendment.prior_binding)
        original = self.model.path.read_bytes()
        active = ledger.get("conversation_active")
        activity = ledger.get("conversation_activities", {}).get(active)
        recovering = amendment.version == "conversation-continuation-v0.2"
        if recovering:
            if (
                not existing
                or old.continuation is None
                or old.continuation.version != "conversation-continuation-v0.1"
                or existing["amendment_fingerprint"]
                != fingerprint(old.continuation.model_dump(mode="json"))
                or any(
                    existing[key] != expected
                    for key, expected in {
                        "version": old.continuation.version,
                        "opening_sha256": old.continuation.opening_sha256,
                        "amendment_ref": old.continuation.amendment_ref,
                        "max_new_calls": old.continuation.max_new_calls,
                        "attempt_ref": old.continuation.attempt_ref,
                    }.items()
                )
                or ledger.get("conversation_campaign_stopped") != "EXECUTION_FAILED"
                or ledger["calls"] != json.loads(existing["frozen_ledger_json"])["calls"]
                or len(ledger["conversation_activities"])
                != len(json.loads(existing["frozen_ledger_json"])["conversation_activities"]) + 1
                or not activity
                or activity["opening_calls"] != len(ledger["calls"])
                or active in json.loads(existing["frozen_ledger_json"])["conversation_activities"]
                or amendment.max_new_calls > old.continuation.max_new_calls
            ):
                raise ValueError("only one exact zero-dispatch execution recovery is permitted")
            conversation_spend(ledger)  # Validate the entire preceding frozen admission.
        elif existing or old.continuation is not None:
            raise ValueError("continuation amendment differs")
        held = sum(
            a["amount_bound"]
            for a in ledger.get("conversation_activities", {}).values()
            if a["status"] == "ADMITTED"
        )
        if (
            hashlib.sha256(original).hexdigest() != amendment.opening_sha256
            or fingerprint(old.model_dump(mode="json"))
            != ledger.get("conversation_binding_fingerprint")
            or ledger["conversation_expires_at"] != old.expires_at.isoformat()
            or any(
                getattr(old, f) != getattr(self.binding, f)
                for f in (
                    "approval_ref",
                    "owner",
                    "programme_ref",
                    "stage",
                    "tariff_ref",
                    "provider",
                    "model",
                    "input_price_usd",
                    "output_price_usd",
                    "total_ceiling_usd",
                    "max_calls",
                    "max_input_bytes_per_call",
                    "max_output_tokens_per_call",
                )
            )
            or not activity
            or (not recovering and len(ledger["conversation_activities"]) != 1)
            or activity["status"] != "ADMITTED"
            or activity["mode"] != "QUESTION"
            or (not recovering and activity["opening_calls"] != 0)
            or not ledger["calls"]
            or activity["calls_bound"] != old.calls_per_question
            or activity["amount_bound"]
            != old.calls_per_question
            * (
                old.max_input_bytes_per_call * old.input_price_usd
                + old.max_output_tokens_per_call * old.output_price_usd
            )
            or self.binding.opening_calls != len(ledger["calls"])
            or self.binding.opening_fingerprint != fingerprint(ledger["calls"])
            or amendment.max_new_calls > old.max_calls - len(ledger["calls"])
            or any(
                c["status"] != "COMPLETED"
                or c.get("input_tokens") is None
                or c.get("output_tokens") is None
                for c in ledger["calls"]
            )
            or sum(c["charged_usd"] for c in ledger["calls"]) > activity["amount_bound"]
        ):
            raise ValueError("continuation opening authority differs or unresolved")
        # Append the exact original bytes and admission. Old activity remains
        # unchanged ADMITTED in its immutable frozen history; no funds released.
        ledger["conversation_continuation"] = {
            "version": amendment.version,
            "amendment_ref": amendment.amendment_ref,
            "attempt_ref": amendment.attempt_ref,
            "amendment_fingerprint": digest,
            "opening_sha256": amendment.opening_sha256,
            "frozen_ledger_json": original.decode("utf-8"),
            "held_gross_usd": held,
            "max_new_calls": amendment.max_new_calls,
        }
        if recovering:
            # The previous STOP and both admissions remain in the exact archived
            # ledger. This amendment admits a new activity, never revives the failed one.
            del ledger["conversation_campaign_stopped"]
        ledger["conversation_active"] = None
        ledger["conversation_binding_fingerprint"] = fingerprint(
            self.binding.model_dump(mode="json")
        )
        ledger["conversation_expires_at"] = self.binding.expires_at.isoformat()

    def _terminal_disposition(
        self, ledger: dict[str, Any], proof: TerminalStudyProof | None
    ) -> None:
        """Explicit owner disposition, preserving all original records and raw ceilings."""
        a = self.binding.continuation
        assert a is not None
        old = ConversationFinancialBinding.model_validate(a.prior_binding)
        original = self.model.path.read_bytes()
        calls = ledger["calls"]
        if (
            not isinstance(proof, TerminalStudyProof)
            or not proof.authentic_for(old.owner, old.programme_ref)
            or proof.opening_sha256 != hashlib.sha256(original).hexdigest()
            or proof.opening_sha256 != a.opening_sha256
            or proof.activities != tuple(sorted(ledger["conversation_activities"]))
            or not 0 <= (utc_now() - datetime.fromisoformat(proof.checked_at)).total_seconds() <= 60
            or old.continuation is None
            or old.continuation.version != "conversation-continuation-v0.2"
            or ledger["conversation_continuation"]["amendment_fingerprint"]
            != fingerprint(old.continuation.model_dump(mode="json"))
            or any(
                ledger["conversation_continuation"][key] != expected
                for key, expected in {
                    "version": old.continuation.version,
                    "opening_sha256": old.continuation.opening_sha256,
                    "amendment_ref": old.continuation.amendment_ref,
                    "max_new_calls": old.continuation.max_new_calls,
                    "attempt_ref": old.continuation.attempt_ref,
                }.items()
            )
            or ledger.get("conversation_campaign_stopped") != "PRIVACY_VETO"
            or ledger["conversation_binding_fingerprint"]
            != fingerprint(old.model_dump(mode="json"))
            or ledger["conversation_expires_at"] != old.expires_at.isoformat()
            or a.task_policy_fingerprint != task_policy_fingerprint()
            or self.binding.programme_ref != (a.successor_programme_ref or old.programme_ref)
            or (
                a.successor_programme_ref is not None
                and (
                    proof.successor_programme_ref != a.successor_programme_ref
                    or proof.successor_programme_fingerprint != a.successor_programme_fingerprint
                    or proof.successor_expires_at is None
                    or self.binding.expires_at > datetime.fromisoformat(proof.successor_expires_at)
                )
            )
            or self.binding.opening_calls != len(calls)
            or self.binding.opening_fingerprint != fingerprint(calls)
            or self.binding.max_calls != len(calls) + a.max_new_calls
            or self.binding.max_turns != len(ledger["conversation_activities"]) + 2
            or any(
                getattr(old, k) != getattr(self.binding, k)
                for k in (
                    "approval_ref",
                    "owner",
                    "stage",
                    "tariff_ref",
                    "provider",
                    "model",
                    "input_price_usd",
                    "output_price_usd",
                    "total_ceiling_usd",
                    "max_input_bytes_per_call",
                    "max_output_tokens_per_call",
                    "calls_per_question",
                    "calls_per_investigation",
                    "calls_per_feedback",
                    "operating_limits",
                )
            )
            or not calls
        ):
            raise ValueError("terminal disposition authority differs")
        conversation_spend(ledger)  # Validate all preceding immutable history.
        cap = (
            old.max_input_bytes_per_call * old.input_price_usd
            + old.max_output_tokens_per_call * old.output_price_usd
        )
        for c in calls:
            if (
                c["status"] != "COMPLETED"
                or any(
                    type(c.get(k)) is not int or c[k] < 0
                    for k in (
                        "input_tokens",
                        "output_tokens",
                        "reserved_input_bytes",
                        "reserved_output_tokens",
                    )
                )
                or c["input_tokens"] > c["reserved_input_bytes"]
                or c["output_tokens"] > c["reserved_output_tokens"]
                or c["reserved_input_bytes"] > old.max_input_bytes_per_call
                or c["reserved_output_tokens"] > old.max_output_tokens_per_call
                or c["input_token_price_ceiling_usd"] != old.input_price_usd
                or c["output_token_price_ceiling_usd"] != old.output_price_usd
                or not 0
                <= c["charged_usd"]
                <= c["reserved_input_bytes"] * old.input_price_usd
                + c["reserved_output_tokens"] * old.output_price_usd
            ):
                raise ValueError("terminal disposition has unresolved or overrun charge")
        floor = len(calls) * cap
        if floor + a.max_new_calls * cap > self.binding.total_ceiling_usd:
            raise ValueError("terminal disposition insufficient aggregate capacity")
        ledger["conversation_continuation"] = {
            "version": a.version,
            "amendment_ref": a.amendment_ref,
            "attempt_ref": a.attempt_ref,
            "amendment_fingerprint": fingerprint(a.model_dump(mode="json")),
            "opening_sha256": a.opening_sha256,
            "frozen_ledger_json": original.decode("utf-8"),
            "held_gross_usd": floor,
            "max_new_calls": a.max_new_calls,
            "original_admitted_gross_usd": sum(
                x["amount_bound"]
                for x in ledger["conversation_activities"].values()
                if x["status"] == "ADMITTED"
            ),
            "terminal_evidence_fingerprint": proof.evidence_fingerprint,
            "new_max_calls": self.binding.max_calls,
            "task_policy_fingerprint": a.task_policy_fingerprint,
            "prior_programme_ref": old.programme_ref,
            "successor_programme_ref": self.binding.programme_ref,
            "successor_programme_fingerprint": a.successor_programme_fingerprint,
        }
        ledger["max_calls"] = self.binding.max_calls
        ledger["conversation_active"] = None
        ledger.pop("conversation_campaign_stopped")
        ledger["conversation_binding_fingerprint"] = fingerprint(
            self.binding.model_dump(mode="json")
        )
        ledger["conversation_expires_at"] = self.binding.expires_at.isoformat()

    def _frozen(self, ledger: dict[str, Any], turn_ref: str) -> bool:
        event = ledger.get("conversation_continuation")
        return bool(
            event and turn_ref in json.loads(event["frozen_ledger_json"])["conversation_activities"]
        )

    def _ledger(self) -> dict[str, Any]:
        value: dict[str, Any] = json.loads(self.model.path.read_text(encoding="utf-8-sig"))
        return value

    def _validate(self, ledger: dict[str, Any]) -> None:
        b = self.binding
        if (
            b.output_capacity_policy
            and ledger.get("conversation_binding_fingerprint")
            and (
                "conversation_capacity_policy" not in ledger
                or "conversation_capacity_plans" not in ledger
            )
        ):
            raise ValueError("Profile accounting proof is missing")
        if b.output_capacity_policy is not None and (
            ledger.get("conversation_continuation")
            or self.model.output_capacity_policy != b.output_capacity_policy
            or ledger.get(
                "conversation_capacity_policy", b.output_capacity_policy.model_dump(mode="json")
            )
            != b.output_capacity_policy.model_dump(mode="json")
            or ledger.get(
                "conversation_capacity_plans",
                {k: v.model_dump(mode="json") for k, v in (self.capacity_plans or {}).items()},
            )
            != {k: v.model_dump(mode="json") for k, v in (self.capacity_plans or {}).items()}
        ):
            raise ValueError("Profile accounting changed or continuation unsupported")
        if b.continuation and b.continuation.version == "conversation-continuation-v0.3":
            event = ledger["conversation_continuation"]
            prior = ConversationFinancialBinding.model_validate(b.continuation.prior_binding)
            if any(
                event.get(key) != expected
                for key, expected in {
                    "prior_programme_ref": prior.programme_ref,
                    "successor_programme_ref": b.programme_ref,
                    "successor_programme_fingerprint": (
                        b.continuation.successor_programme_fingerprint
                    ),
                    "task_policy_fingerprint": b.continuation.task_policy_fingerprint,
                }.items()
            ):
                raise ValueError("terminal disposition lineage differs")
        prefix = ledger["calls"][: b.opening_calls]
        if (
            ledger.get("approval_ref") != b.approval_ref
            or ledger.get(
                "conversation_binding_fingerprint", fingerprint(b.model_dump(mode="json"))
            )
            != fingerprint(b.model_dump(mode="json"))
            or (
                b.continuation is not None
                and b.continuation.version == "conversation-continuation-v0.3"
                and b.continuation.task_policy_fingerprint != task_policy_fingerprint()
            )
            or ledger.get("single_attempt_per_operation") is not True
            or ledger.get("max_usd") != b.total_ceiling_usd
            or ledger.get("max_calls") != b.max_calls
            or ledger.get("input_token_price_ceiling_usd", b.input_price_usd) != b.input_price_usd
            or ledger.get("output_token_price_ceiling_usd", b.output_price_usd)
            != b.output_price_usd
            or conversation_spend(ledger) > b.total_ceiling_usd
            or bool(ledger.get("conversation_campaign_stopped"))
            or (b.continuation is None) != (ledger.get("conversation_continuation") is None)
            or (
                b.continuation is not None
                and any(
                    ledger["conversation_continuation"][key] != expected
                    for key, expected in {
                        "version": b.continuation.version,
                        "opening_sha256": b.continuation.opening_sha256,
                        "amendment_ref": b.continuation.amendment_ref,
                        "max_new_calls": b.continuation.max_new_calls,
                        "attempt_ref": b.continuation.attempt_ref,
                    }.items()
                )
            )
            or (
                b.continuation is not None
                and fingerprint(b.continuation.model_dump(mode="json"))
                != ledger["conversation_continuation"]["amendment_fingerprint"]
            )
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

    def preflight(self, mode: str) -> dict[str, Any]:
        """Unpaid explanation only. Admission rechecks under the ledger lock."""
        ledger = self._ledger()
        report = conversation_preflight(self.binding, ledger, mode, self.capacity_plans)
        try:
            self._validate(ledger)
        except (ValueError, PortError):
            report["feasible"] = False
            report["reasons"].append("ALLOWANCE_UNRESOLVED_OR_INCOMPATIBLE")
        return report

    async def admit(self, principal: Principal, turn_ref: str, mode: str) -> None:
        async with self._lock:
            if principal != self.binding.owner:
                raise ValueError("conversation programme owner differs")
            async with self.model._lock:
                ledger = self._ledger()
                self._validate(ledger)
                activities = ledger.setdefault("conversation_activities", {})
                active = ledger.get("conversation_active")
                if self._frozen(ledger, turn_ref):
                    raise ValueError("frozen activity cannot resume")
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
                if self.binding.output_capacity_policy:
                    assert self.capacity_plans is not None
                    amount = self.capacity_plans[mode].reserve(
                        self.binding.output_capacity_policy,
                        self.binding.input_price_usd,
                        self.binding.output_price_usd,
                    )
                if (
                    len(ledger["calls"]) + calls > self.binding.max_calls
                    or (
                        self.binding.continuation is not None
                        and len(ledger["calls"]) - self.binding.opening_calls + calls
                        > self.binding.continuation.max_new_calls
                    )
                    or conversation_spend(ledger) + amount > self.binding.total_ceiling_usd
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
                or self._frozen(ledger, turn_ref)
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
                and not self._frozen(ledger, turn_ref)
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
            if ledger.get("conversation_campaign_stopped"):
                return  # Stop retains the active gross barrier, never refunds it.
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
