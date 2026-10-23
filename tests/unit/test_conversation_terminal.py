"""Terminal accounting/control fixtures only; no provider or real IAM dispatch."""

import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from pib.adapters.model.local_acceptance_budget import conversation_spend
from pib.bootstrap.conversation_budget import (
    ConversationAllowance,
    ConversationContinuationAmendment,
    task_policy_fingerprint,
)
from pib.bootstrap.conversation_terminal import prove_terminal_study
from pib.core.errors import PortError
from pib.identity.models import AuthorizationDecision
from pib.model.guarded import model_dispatch_scope
from pib.runtime.policy import fingerprint
from tests.unit.test_conversation_budget import Output, request
from tests.unit.test_conversation_continuation import stopped_before_dispatch


class Authority:
    allowed = True

    async def authorize(self, command):
        return AuthorizationDecision(
            allowed=self.allowed, policy_version="fixture", reason_code="fixture"
        )


class Rows:
    def __init__(self, rows):
        self.rows = rows

    async def fetchall(self):
        return self.rows

    async def fetchone(self):
        return self.rows[0]


class TerminalDB:
    defect = None

    @asynccontextmanager
    async def transaction(self):
        yield self

    async def execute(self, sql, args):
        if "SELECT body FROM pii.research_programs" in sql:
            return Rows([{"body": self.programme.model_dump(mode="json")}])
        if "SELECT e.turn_ref" in sql:
            return Rows(
                [
                    {
                        "turn_ref": turn,
                        "run_ref": "runtime-" + turn,
                        "state": "RUNNING" if self.defect == "live" else "FAILED",
                        "runtime_status": "RUNNING" if self.defect == "runtime" else "FAILED",
                        "request": {"input": {"tracking_ref": "fixture-tracking"}},
                    }
                    for turn in args[1]
                    if turn != "old-turn"
                ]
            )
        if "SELECT operation_ref" in sql:
            return Rows([{"record": {"status": "STARTED"}}] if self.defect == "operation" else [])
        return Rows([{"n": int(self.defect is not None and self.defect in sql)}])


async def candidate(tmp_path, owner=None):
    budget, privacy, provider, owner, old, _ = await stopped_before_dispatch(tmp_path, owner)
    finance = ConversationAllowance(budget, privacy, old)
    await finance.admit(owner, "combined-turn", "INVESTIGATE")
    budget._conversation_pre_dispatch = lambda ref: finance.check(owner, ref)
    async with model_dispatch_scope(lambda: finance.check(owner, "combined-turn")):
        await finance.check(owner, "combined-turn")
        await budget.generate(request("combined-privacy-a"), Output)
        await budget.generate(request("combined-privacy-b"), Output)
    await budget.stop_campaign("PRIVACY_VETO")
    finance._writer_lease.close()
    raw = budget.path.read_bytes()
    d = json.loads(raw)
    root = d
    while root.get("conversation_continuation"):
        root = json.loads(root["conversation_continuation"]["frozen_ledger_json"])
    receipt = {
        "status": "STOPPED",
        "study_ref": old.programme_ref,
        "calls": len(root["calls"]),
        "unresolved_reserved_usd": 0,
        "settled_usd": sum(c["charged_usd"] for c in root["calls"]),
    }
    amend = ConversationContinuationAmendment(
        version="conversation-continuation-v0.3",
        amendment_ref="explicit-terminal-owner-fixture",
        attempt_ref="same-study-v02-controlled-once",
        opening_sha256=hashlib.sha256(raw).hexdigest(),
        prior_binding=old.model_dump(mode="json"),
        max_new_calls=36,
        task_policy_fingerprint=task_policy_fingerprint(),
    )
    new = old.model_copy(
        update={
            "continuation": amend,
            "opening_calls": 4,
            "opening_fingerprint": fingerprint(d["calls"]),
            "max_calls": 40,
            "max_turns": 5,
            "expires_at": datetime.now(UTC) + timedelta(hours=1),
        }
    )
    return budget, privacy, provider, owner, old, new, raw, receipt


def test_terminal_disposition_preserves_records_fences_old_work_and_restarts(tmp_path):
    async def run():
        budget, privacy, provider, owner, old, new, raw, receipt = await candidate(tmp_path)
        proof = await prove_terminal_study(
            TerminalDB(), Authority(), owner, old.programme_ref, raw, receipt
        )
        finance = ConversationAllowance(budget, privacy, new, terminal_proof=proof)
        d = json.loads(budget.path.read_text())
        assert d["calls"] == json.loads(raw)["calls"]
        assert d["conversation_activities"] == json.loads(raw)["conversation_activities"]
        assert d["conversation_continuation"]["frozen_ledger_json"].encode() == raw
        assert conversation_spend(d) == pytest.approx(0.46592)
        assert conversation_spend(d) + 36 * 0.11648 == pytest.approx(4.6592)
        for ref in json.loads(raw)["conversation_activities"]:
            with pytest.raises(ValueError):
                await finance.admit(owner, ref, "QUESTION")
        await finance.admit(owner, "fresh-v02", "INVESTIGATE")
        budget._conversation_pre_dispatch = lambda ref: finance.check(owner, ref)
        async with model_dispatch_scope(lambda: finance.check(owner, "fresh-v02")):
            await finance.check(owner, "fresh-v02")
            # Every old paid operation remains blocked even inside the new activity.
            with pytest.raises(PortError, match="RETRY_DENIED"):
                await budget.generate(request("combined-privacy-a"), Output)
        assert provider.calls == 4
        finance._writer_lease.close()
        original = budget.path.read_bytes()
        restart = ConversationAllowance(budget, privacy, new)
        assert budget.path.read_bytes() == original
        restart._writer_lease.close()
        with pytest.raises(ValueError):
            ConversationAllowance(budget, privacy, old)

    asyncio.run(run())


@pytest.mark.parametrize(
    "defect",
    [
        "live",
        "runtime",
        "operation",
        "focused_research_bindings",
        "conversation_feedback_bindings",
        "research_launches",
        "research_budget_operations",
        "iam",
        "receipt",
    ],
)
def test_terminal_proof_denies_unresolved_work_or_wrong_authority(tmp_path, defect):
    async def run():
        budget, _, provider, owner, old, _, raw, receipt = await candidate(tmp_path)
        db, auth = TerminalDB(), Authority()
        db.defect = defect
        if defect == "iam":
            auth.allowed = False
        if defect == "receipt":
            receipt["study_ref"] = "another-study"
        with pytest.raises(ValueError):
            await prove_terminal_study(db, auth, owner, old.programme_ref, raw, receipt)
        assert budget.path.read_bytes() == raw
        assert provider.calls == 4

    asyncio.run(run())


@pytest.mark.parametrize(
    "defect",
    [
        "missing-proof",
        "unissued-proof",
        "old-proof",
        "wrong-owner",
        "policy",
        "ceiling",
        "delayed-charge",
        "unknown",
        "prior-identity",
        "recursive",
    ],
)
def test_terminal_amendment_denies_invalid_or_unfunded_disposition(tmp_path, defect):
    async def run():
        budget, privacy, provider, owner, old, new, raw, receipt = await candidate(tmp_path)
        proof = await prove_terminal_study(
            TerminalDB(), Authority(), owner, old.programme_ref, raw, receipt
        )
        if defect == "missing-proof":
            proof = None
        elif defect == "unissued-proof":
            proof = replace(proof, _issuer=None)
        elif defect == "old-proof":
            proof = replace(
                proof, checked_at=(datetime.now(UTC) - timedelta(minutes=2)).isoformat()
            )
        elif defect == "wrong-owner":
            proof = replace(proof, owner_scope="foreign")
        elif defect == "policy":
            new = new.model_copy(
                update={
                    "continuation": new.continuation.model_copy(
                        update={"task_policy_fingerprint": "stale-v01"}
                    )
                }
            )
        elif defect == "ceiling":
            new = new.model_copy(
                update={
                    "max_calls": 104,
                    "continuation": new.continuation.model_copy(update={"max_new_calls": 100}),
                }
            )
        elif defect in {"delayed-charge", "unknown", "prior-identity"}:
            d = json.loads(raw)
            if defect == "delayed-charge":
                d["calls"][-1]["charged_usd"] = 99
            elif defect == "unknown":
                d["calls"][-1]["status"] = "STARTED"
            else:
                d["conversation_continuation"]["attempt_ref"] = "rewritten"
            budget.path.write_text(json.dumps(d), encoding="utf-8")
        elif defect == "recursive":
            f = ConversationAllowance(budget, privacy, new, terminal_proof=proof)
            f._writer_lease.close()
            new = new.model_copy(
                update={
                    "continuation": new.continuation.model_copy(update={"amendment_ref": "repeat"})
                }
            )
        before = budget.path.read_bytes()
        with pytest.raises((ValueError, PortError)):
            ConversationAllowance(budget, privacy, new, terminal_proof=proof)
        assert budget.path.read_bytes() == before
        assert provider.calls == 4

    asyncio.run(run())


@pytest.mark.parametrize("defect", ["unknown", "overrun"])
def test_fresh_terminal_proof_cannot_hide_raw_liability(tmp_path, defect):
    async def run():
        budget, privacy, _, owner, old, new, raw, receipt = await candidate(tmp_path)
        d = json.loads(raw)
        if defect == "unknown":
            d["calls"][-1]["input_tokens"] = None
        else:
            d["calls"][-1]["output_tokens"] = d["calls"][-1]["reserved_output_tokens"] + 1
        budget.path.write_text(json.dumps(d), encoding="utf-8")
        changed = budget.path.read_bytes()
        proof = await prove_terminal_study(
            TerminalDB(), Authority(), owner, old.programme_ref, changed, receipt
        )
        new = new.model_copy(
            update={
                "opening_fingerprint": fingerprint(d["calls"]),
                "continuation": new.continuation.model_copy(
                    update={"opening_sha256": hashlib.sha256(changed).hexdigest()}
                ),
            }
        )
        with pytest.raises(ValueError, match="unresolved or overrun charge"):
            ConversationAllowance(budget, privacy, new, terminal_proof=proof)
        assert budget.path.read_bytes() == changed

    asyncio.run(run())


@pytest.mark.parametrize(
    "change", [None, "tariff_ref", "source_policy_ref", "approval_ref", "model", "same-ref"]
)
def test_successor_programme_renews_only_identity_and_expiry(tmp_path, change):
    from pib.persistence.research_execution import ResearchProgram
    from pib.runtime.models import ResourceLimits

    async def run():
        budget, privacy, _, owner, old, new, raw, receipt = await candidate(tmp_path)
        prior = ResearchProgram(
            program_ref=old.programme_ref,
            approval_ref=old.approval_ref,
            approved_budget_usd=5,
            uat_reserve_usd=0,
            expires_at=old.expires_at,
            model_provider=old.provider,
            model=old.model,
            input_token_price_usd=old.input_price_usd,
            output_token_price_usd=old.output_price_usd,
            tariff_ref=old.tariff_ref,
            provider_rights_ref="existing",
            source_policy_ref="existing",
            limits=ResourceLimits(max_attempts=1, max_tool_calls=2),
        )
        successor = prior.model_copy(
            update={
                "program_ref": "same-study:privacy-v02",
                "expires_at": old.expires_at + timedelta(hours=2),
            }
        )
        if change == "same-ref":
            successor = successor.model_copy(update={"program_ref": old.programme_ref})
        elif change:
            successor = successor.model_copy(update={change: "unapproved-change"})
        db = TerminalDB()
        db.programme = prior
        if change:
            with pytest.raises(ValueError, match="changes approved scope"):
                await prove_terminal_study(
                    db, Authority(), owner, old.programme_ref, raw, receipt, successor
                )
            assert budget.path.read_bytes() == raw
            return
        proof = await prove_terminal_study(
            db, Authority(), owner, old.programme_ref, raw, receipt, successor
        )
        amend = new.continuation.model_copy(
            update={
                "successor_programme_ref": successor.program_ref,
                "successor_programme_fingerprint": fingerprint(successor.model_dump(mode="json")),
            }
        )
        new = new.model_copy(update={"programme_ref": successor.program_ref, "continuation": amend})
        f = ConversationAllowance(budget, privacy, new, terminal_proof=proof)
        assert (
            json.loads(budget.path.read_text())["conversation_continuation"]["prior_programme_ref"]
            == old.programme_ref
        )
        f._writer_lease.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "field", ["prior_programme_ref", "successor_programme_ref", "successor_programme_fingerprint"]
)
def test_restart_rejects_corrupt_programme_lineage(tmp_path, field):
    async def run():
        budget, privacy, _, owner, old, new, raw, receipt = await candidate(tmp_path)
        proof = await prove_terminal_study(
            TerminalDB(), Authority(), owner, old.programme_ref, raw, receipt
        )
        f = ConversationAllowance(budget, privacy, new, terminal_proof=proof)
        f._writer_lease.close()
        d = json.loads(budget.path.read_text())
        d["conversation_continuation"][field] = "corrupted-attribution"
        budget.path.write_text(json.dumps(d), encoding="utf-8")
        before = budget.path.read_bytes()
        with pytest.raises(ValueError, match="lineage differs"):
            ConversationAllowance(budget, privacy, new)
        assert budget.path.read_bytes() == before

    asyncio.run(run())
