"""Unpaid activation checks for the explicitly approved operational amendment."""

import copy
import json
import sys
from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

from pib.adapters.model.local_acceptance_budget import LocalBudgetContinuation
from pib.runtime.policy import fingerprint
from scripts import cluster4_semantic_functional as functional


def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(functional, "OUTPUT", tmp_path)
    monkeypatch.setattr(functional, "BUDGET", tmp_path / "amendment.json")
    calls = [
        {
            "operation_hash": fingerprint(str(i)),
            "status": "COMPLETED",
            "input_tokens": 1,
            "output_tokens": 1,
            "charged_usd": 0.001,
        }
        for i in range(211)
    ]
    calls.append(
        {
            "operation_hash": fingerprint("uncertain"),
            "status": "AMBIGUOUS_OR_FAILED",
            "charged_usd": 0.292604,
        }
    )
    ledger = {
        "max_calls": 240,
        "max_usd": 10,
        "approval_ref": "original-owner",
        "single_attempt_per_operation": True,
        "calls": calls,
    }
    (tmp_path / "budget.json").write_text(json.dumps(ledger))
    approval = LocalBudgetContinuation(
        approval_ref="explicit-continuation",
        allowance_ref="original-owner",
        opening_calls=212,
        opening_calls_fingerprint=fingerprint(calls),
        max_calls=336,
        max_usd=10,
        new_calls_bound=124,
        retained_uncertain_hashes=(fingerprint("uncertain"),),
    )
    amendment = {
        "version": "unit-amendment",
        "opening_ledger_sha256": functional.sha(tmp_path / "budget.json"),
        "max_calls": 336,
        "max_usd_including_uncertain": 10,
        "max_input_tokens_including_unknown": 2500000,
        "max_output_tokens_including_unknown": 450000,
        "budget_continuation": approval.model_dump(mode="json"),
    }
    functional.BUDGET.write_text(json.dumps(amendment))
    return ledger, amendment


def test_approved_amendment_preserves_every_record_and_retains_the_reservation(
    tmp_path, monkeypatch
):
    original, _ = setup(tmp_path, monkeypatch)
    functional.activate_budget()
    current = json.loads((tmp_path / "budget.json").read_text())
    assert current["max_calls"] == 336 and current["max_usd"] == 10
    assert current["calls"] == original["calls"]
    assert current["calls"][-1]["status"] == "AMBIGUOUS_OR_FAILED"
    assert current["calls"][-1]["charged_usd"] == 0.292604
    assert (
        json.loads((tmp_path / "budget-before-functional-amendment-v0.1.json").read_text())
        == original
    )
    with pytest.raises(ValueError, match="opening financial ledger"):
        functional.activate_budget()


@pytest.mark.parametrize("defect", ["calls", "dollars", "history"])
def test_unapproved_scope_or_changed_history_cannot_activate(tmp_path, monkeypatch, defect):
    ledger, amendment = setup(tmp_path, monkeypatch)
    if defect == "history":
        ledger["calls"][-1]["charged_usd"] = 0
        (tmp_path / "budget.json").write_text(json.dumps(ledger))
    else:
        amendment["max_calls" if defect == "calls" else "max_usd_including_uncertain"] = 999
        functional.BUDGET.write_text(json.dumps(amendment))
    before = copy.deepcopy(json.loads((tmp_path / "budget.json").read_text()))
    with pytest.raises(ValueError):
        functional.activate_budget()
    assert json.loads((tmp_path / "budget.json").read_text()) == before
    assert not (tmp_path / "functional-budget-activation-v0.1.json").exists()


def test_functional_cli_uses_compatible_async_runner_and_does_not_implicitly_dispatch(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["functional", "run", "--resume-preparation"])
    monkeypatch.setattr(functional, "operator_lock", lambda _: nullcontext())
    run = AsyncMock()
    monkeypatch.setattr(functional, "run", run)
    functional.main()
    run.assert_awaited_once_with("pilot", "baseline", "prepare", False, True, False)
