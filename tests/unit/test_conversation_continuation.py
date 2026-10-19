"""Synthetic copies only: retained gross, immutable prefix, no paid retries."""

import asyncio
import hashlib
import json
from datetime import UTC, datetime, timedelta

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget, conversation_spend
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.bootstrap.conversation_budget import (
    ConversationAllowance,
    ConversationContinuationAmendment,
    ConversationFinancialBinding,
)
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.guarded import model_dispatch_scope
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint
from tests.unit.test_conversation_budget import Output, request


class Provider:
    def __init__(self):
        self.calls = 0
        self.failure = False
        self.missing = False

    async def generate(self, command, output_type):
        self.calls += 1
        if self.failure:
            raise TimeoutError("synthetic uncertain charge")
        return ModelResponse(
            output={"ok": True},
            provider="fixture",
            model="fixture",
            usage=ModelUsage() if self.missing else ModelUsage(input_tokens=10, output_tokens=10),
        )


async def opening(tmp_path, owner=None):
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture-c6",
                "max_usd": 5,
                "max_calls": 38,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        ),
        encoding="utf-8",
    )
    provider = Provider()
    budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)
    privacy = LocalKnowledgePrivacy(budget)
    owner = owner or Principal(user_id="fixture-owner")
    old = ConversationFinancialBinding(
        approval_ref="fixture-c6",
        owner=owner,
        programme_ref="same-study",
        expires_at=datetime.now(UTC) + timedelta(hours=1),
        stage="DEVELOPMENT",
        tariff_ref="same-tariff",
        provider="fixture",
        model="fixture",
        input_price_usd=budget.input_price,
        output_price_usd=budget.output_price,
        opening_calls=0,
        opening_fingerprint=fingerprint([]),
        total_ceiling_usd=5,
        max_calls=38,
        max_turns=3,
        calls_per_question=6,
        calls_per_investigation=26,
        calls_per_feedback=6,
        max_input_bytes_per_call=48000,
        max_output_tokens_per_call=2048,
        operating_limits=ConversationOperatingLimits(max_outcomes=1),
    )
    finance = ConversationAllowance(budget, privacy, old)
    await finance.admit(owner, "old-turn", "QUESTION")
    budget._conversation_pre_dispatch = lambda ref: finance.check(owner, ref)
    async with model_dispatch_scope(lambda: finance.check(owner, "old-turn")):
        await finance.check(owner, "old-turn")
        await budget.generate(request("old-a"), Output)
        await budget.generate(request("old-b"), Output)
    original = path.read_bytes()
    finance._writer_lease.close()
    amend = ConversationContinuationAmendment(
        amendment_ref="explicit-owner-fixture",
        attempt_ref="one-campaign",
        opening_sha256=hashlib.sha256(original).hexdigest(),
        prior_binding=old.model_dump(mode="json"),
        max_new_calls=36,
    )
    binding = old.model_copy(
        update={
            "continuation": amend,
            "opening_calls": 2,
            "opening_fingerprint": fingerprint(json.loads(original)["calls"]),
            "max_turns": 4,
            "calls_per_question": 8,
            "calls_per_investigation": 28,
            "calls_per_feedback": 8,
            "operating_limits": ConversationOperatingLimits(max_outcomes=2),
            "expires_at": datetime.now(UTC) + timedelta(hours=2),
        }
    )
    return budget, privacy, provider, owner, binding, original


def test_same_ledger_amendment_restart_freezes_old_identity_without_releasing_gross(tmp_path):
    async def exercise():
        budget, privacy, provider, owner, binding, original = await opening(tmp_path)
        finance = ConversationAllowance(budget, privacy, binding)
        try:
            ledger = json.loads(budget.path.read_text())
            assert ledger["conversation_continuation"]["frozen_ledger_json"].encode() == original
            assert ledger["calls"] == json.loads(original)["calls"]
            assert (
                ledger["conversation_activities"]["old-turn"]
                == json.loads(original)["conversation_activities"]["old-turn"]
            )
            assert conversation_spend(ledger) == pytest.approx(0.69888)
            for action in (
                finance.check(owner, "old-turn"),
                finance.admit(owner, "old-turn", "QUESTION"),
            ):
                with pytest.raises(ValueError):
                    await action
        finally:
            finance._writer_lease.close()
        before = budget.path.read_bytes()
        restarted = ConversationAllowance(budget, privacy, binding)
        assert budget.path.read_bytes() == before
        restarted._writer_lease.close()
        assert provider.calls == 2

    asyncio.run(exercise())


@pytest.mark.parametrize("defect", ["sha", "owner", "tariff", "expiry", "prefix", "calls_bound"])
def test_invalid_amendment_never_mutates_original_or_dispatches(tmp_path, defect):
    async def exercise():
        budget, privacy, provider, owner, binding, original = await opening(tmp_path)
        if defect == "sha":
            binding = binding.model_copy(
                update={
                    "continuation": binding.continuation.model_copy(
                        update={"opening_sha256": "f" * 64}
                    )
                }
            )
        elif defect == "owner":
            binding = binding.model_copy(update={"owner": Principal(user_id="other")})
        elif defect == "tariff":
            binding = binding.model_copy(update={"input_price_usd": 0.000003})
        elif defect == "expiry":
            binding = binding.model_copy(
                update={"expires_at": datetime.now(UTC) - timedelta(seconds=1)}
            )
        elif defect == "prefix":
            binding = binding.model_copy(update={"opening_fingerprint": "f" * 64})
        else:
            binding = binding.model_copy(
                update={
                    "continuation": binding.continuation.model_copy(update={"max_new_calls": 37})
                }
            )
        with pytest.raises(ValueError):
            ConversationAllowance(budget, privacy, binding)
        assert budget.path.read_bytes() == original and provider.calls == 2

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "prefix",
        "old_activity",
        "amendment",
        "held_ceiling",
        "raw_ceiling",
        "ambiguous",
        "missing",
        "stop",
    ],
)
def test_continuation_guards_every_admission_and_raw_dispatch(tmp_path, defect):
    async def exercise():
        budget, privacy, provider, owner, binding, original = await opening(tmp_path)
        finance = ConversationAllowance(budget, privacy, binding)
        budget._conversation_pre_dispatch = lambda ref: finance.check(owner, ref)
        try:
            if defect in {"prefix", "old_activity", "held_ceiling"}:
                ledger = json.loads(budget.path.read_text())
                if defect == "prefix":
                    ledger["calls"][0]["charged_usd"] += 0.01
                elif defect == "old_activity":
                    ledger["conversation_activities"]["old-turn"]["amount_bound"] = 0
                else:
                    ledger["calls"].append(
                        {
                            "status": "COMPLETED",
                            "input_tokens": 10,
                            "output_tokens": 10,
                            "charged_usd": 3.5,
                            "operation_hash": "different",
                        }
                    )
                budget._save(ledger)
                with pytest.raises((ValueError, PortError, TimeoutError)):
                    await finance.admit(owner, "new", "QUESTION")
                assert provider.calls == 2
                return
            if defect == "amendment":
                finance._writer_lease.close()
                different = binding.model_copy(
                    update={
                        "continuation": binding.continuation.model_copy(
                            update={"attempt_ref": "second-attempt"}
                        )
                    }
                )
                before = budget.path.read_bytes()
                with pytest.raises(ValueError):
                    ConversationAllowance(budget, privacy, different)
                assert budget.path.read_bytes() == before
                return
            await finance.admit(owner, "new", "QUESTION")
            if defect == "stop":
                await budget.stop_campaign("OWNER_STOP")
            provider.failure = defect == "ambiguous"
            provider.missing = defect == "missing"
            async with model_dispatch_scope(lambda: finance.check(owner, "new")):
                if defect in {"stop", "ambiguous"}:
                    with pytest.raises((ValueError, PortError, TimeoutError)):
                        await finance.check(owner, "new")
                        await budget.generate(request("new-a"), Output)
                elif defect == "raw_ceiling":
                    for i in range(8):
                        await finance.check(owner, "new")
                        await budget.generate(request("new-" + str(i)), Output)
                    with pytest.raises((ValueError, PortError, TimeoutError)):
                        await budget.generate(request("ninth"), Output)
                else:
                    await finance.check(owner, "new")
                    await budget.generate(request("new-a"), Output)
            before = provider.calls
            if defect == "raw_ceiling":
                await finance.complete(owner, "new")
            else:
                with pytest.raises((ValueError, PortError, TimeoutError)):
                    await finance.admit(owner, "later", "QUESTION")
                with pytest.raises((ValueError, PortError, TimeoutError)):
                    await finance.check(owner, "new")
            assert provider.calls == before
            assert (
                json.loads(budget.path.read_text())["conversation_continuation"][
                    "frozen_ledger_json"
                ].encode()
                == original
            )
        finally:
            finance._writer_lease.close()

    asyncio.run(exercise())


def test_coherent_frozen_history_rewrite_cannot_reduce_the_trusted_hold(tmp_path):
    async def exercise():
        budget, privacy, provider, owner, binding, original = await opening(tmp_path)
        finance = ConversationAllowance(budget, privacy, binding)
        try:
            ledger = json.loads(budget.path.read_text())
            event = ledger["conversation_continuation"]
            frozen = json.loads(event["frozen_ledger_json"])
            frozen["conversation_activities"]["old-turn"]["amount_bound"] = 0.01
            event["frozen_ledger_json"] = json.dumps(frozen)
            event["opening_sha256"] = hashlib.sha256(
                event["frozen_ledger_json"].encode()
            ).hexdigest()
            event["held_gross_usd"] = 0.01
            ledger["conversation_activities"]["old-turn"]["amount_bound"] = 0.01
            budget._save(ledger)
            with pytest.raises(ValueError):
                await finance.admit(owner, "forged", "QUESTION")
            assert provider.calls == 2
        finally:
            finance._writer_lease.close()

    asyncio.run(exercise())


def test_expired_original_binding_can_only_continue_via_exact_authorized_amendment(tmp_path):
    async def exercise():
        budget, privacy, provider, owner, binding, original = await opening(tmp_path)
        old = ConversationFinancialBinding.model_validate(binding.continuation.prior_binding)
        old = old.model_copy(update={"expires_at": datetime.now(UTC) - timedelta(hours=1)})
        ledger = json.loads(original)
        ledger["conversation_expires_at"] = old.expires_at.isoformat()
        ledger["conversation_binding_fingerprint"] = fingerprint(old.model_dump(mode="json"))
        budget._save(ledger)
        raw = budget.path.read_bytes()
        amendment = binding.continuation.model_copy(
            update={
                "prior_binding": old.model_dump(mode="json"),
                "opening_sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
        binding = binding.model_copy(update={"continuation": amendment})
        finance = ConversationAllowance(budget, privacy, binding)
        try:
            assert (
                json.loads(budget.path.read_text())["conversation_continuation"][
                    "frozen_ledger_json"
                ].encode()
                == raw
            )
            await finance.admit(owner, "new-turn", "QUESTION")
            assert provider.calls == 2
        finally:
            finance._writer_lease.close()

    asyncio.run(exercise())


async def stopped_before_dispatch(tmp_path, owner=None):
    budget, privacy, provider, owner, binding, _ = await opening(tmp_path, owner)
    finance = ConversationAllowance(budget, privacy, binding)
    await finance.admit(owner, "context-failed-turn", "QUESTION")
    await budget.stop_campaign("EXECUTION_FAILED")
    finance._writer_lease.close()
    frozen = budget.path.read_bytes()
    recovery = binding.model_copy(
        update={
            "max_turns": 3,
            "continuation": ConversationContinuationAmendment(
                version="conversation-continuation-v0.2",
                amendment_ref="explicit-fixture-zero-dispatch-recovery",
                attempt_ref="one-final-combined-activity",
                opening_sha256=hashlib.sha256(frozen).hexdigest(),
                prior_binding=binding.model_dump(mode="json"),
                max_new_calls=28,
            ),
        }
    )
    return budget, privacy, provider, owner, recovery, frozen


def test_zero_dispatch_recovery_preserves_both_gross_holds_stop_and_entire_history(tmp_path):
    async def exercise():
        budget, privacy, provider, owner, recovery, frozen = await stopped_before_dispatch(tmp_path)
        finance = ConversationAllowance(budget, privacy, recovery)
        try:
            ledger = json.loads(budget.path.read_text())
            assert ledger["conversation_continuation"]["frozen_ledger_json"].encode() == frozen
            assert json.loads(frozen)["conversation_campaign_stopped"] == "EXECUTION_FAILED"
            assert conversation_spend(ledger) == pytest.approx(1.63072)
            for old in ("old-turn", "context-failed-turn"):
                with pytest.raises(ValueError):
                    await finance.admit(owner, old, "QUESTION")
            await finance.admit(owner, "combined-turn", "INVESTIGATE")
            ledger = json.loads(budget.path.read_text())
            assert conversation_spend(ledger) + ledger["conversation_activities"]["combined-turn"][
                "amount_bound"
            ] == pytest.approx(4.89216)
            assert provider.calls == 2
        finally:
            finance._writer_lease.close()
        # Exact restart is idempotent, with all previously held activities frozen.
        before = budget.path.read_bytes()
        restarted = ConversationAllowance(budget, privacy, recovery)
        restarted._writer_lease.close()
        assert budget.path.read_bytes() == before

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "privacy",
        "semantic",
        "provider",
        "sha",
        "binding",
        "extra_call",
        "recursive",
        "old_hold",
        "coherent_prior_archive",
    ],
)
def test_zero_dispatch_recovery_never_overrides_paid_or_privacy_failures(tmp_path, defect):
    async def exercise():
        budget, privacy, provider, owner, recovery, frozen = await stopped_before_dispatch(tmp_path)
        ledger = json.loads(frozen)
        if defect in {"privacy", "semantic", "provider"}:
            ledger["conversation_campaign_stopped"] = {
                "privacy": "PRIVACY_VETO",
                "semantic": "SEMANTIC_VETO",
                "provider": "PROVIDER_AMBIGUOUS_OR_FAILED",
            }[defect]
        elif defect == "extra_call":
            ledger["calls"].append({**ledger["calls"][0], "operation_hash": "new-completed-call"})
        elif defect == "old_hold":
            ledger["conversation_activities"]["old-turn"]["amount_bound"] = 0
        elif defect == "coherent_prior_archive":
            event = ledger["conversation_continuation"]
            previous = json.loads(event["frozen_ledger_json"])
            previous["conversation_activities"]["old-turn"]["amount_bound"] = 0.1
            ledger["conversation_activities"]["old-turn"]["amount_bound"] = 0.1
            event["frozen_ledger_json"] = json.dumps(previous)
            event["opening_sha256"] = hashlib.sha256(
                event["frozen_ledger_json"].encode()
            ).hexdigest()
            event["held_gross_usd"] = 0.1
        elif defect == "recursive":
            old = recovery.continuation.prior_binding
            old["continuation"]["version"] = "conversation-continuation-v0.2"
        budget._save(ledger)
        amend = recovery.continuation.model_copy(
            update={"opening_sha256": hashlib.sha256(budget.path.read_bytes()).hexdigest()}
        )
        if defect == "sha":
            amend = amend.model_copy(update={"opening_sha256": "0" * 64})
        if defect == "binding":
            amend.prior_binding["operating_limits"]["max_outcomes"] = 1
        recovery = recovery.model_copy(update={"continuation": amend})
        before = budget.path.read_bytes()
        with pytest.raises((ValueError, PortError)):
            ConversationAllowance(budget, privacy, recovery)
        assert budget.path.read_bytes() == before and provider.calls == 2

    asyncio.run(exercise())
