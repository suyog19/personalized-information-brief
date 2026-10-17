"""Owner amendments retain exposure and stop on every subsequent unknown charge."""

import asyncio
import copy
import json

import pytest

from pib.adapters.model.local_acceptance_budget import (
    LocalAcceptanceBudget,
    LocalBudgetContinuation,
)
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.core.errors import PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint


def setup(tmp_path, *, maximum=1):
    ledger = {
        "approval_ref": "original-owner-allowance",
        "max_usd": maximum,
        "max_calls": 10,
        "single_attempt_per_operation": True,
        "calls": [
            {
                "operation_hash": fingerprint("old"),
                "status": "AMBIGUOUS_OR_FAILED",
                "charged_usd": 0.3,
            }
        ],
    }
    approval = LocalBudgetContinuation(
        approval_ref="explicit-owner-continuation",
        allowance_ref=ledger["approval_ref"],
        opening_calls=1,
        opening_calls_fingerprint=fingerprint(ledger["calls"]),
        retained_uncertain_hashes=(fingerprint("old"),),
        max_usd=maximum,
        max_calls=10,
        new_calls_bound=2,
    )
    path = tmp_path / "budget.json"
    path.write_text(json.dumps(ledger))
    return ledger, path, approval


def request(ref="new"):
    return ModelRequest(
        operation_ref=ref,
        instructions="unit",
        input_json="{}",
        prompt_version="unit",
        output_schema_version="unit",
        max_output_tokens=100,
    )


class Provider:
    calls = 0

    async def generate(self, request, output_type):
        self.calls += 1
        return ModelResponse(
            provider="unit",
            model="unit",
            output={},
            usage=ModelUsage(input_tokens=2, output_tokens=2, cost_usd=0.01),
        )


def run(path, approval, provider, ref="new"):
    return asyncio.run(
        LocalAcceptanceBudget(provider, path, 0.000002, 0.00001, continuation=approval).generate(
            request(ref), PrivacyDecision
        )
    )


def test_continuation_retains_full_frozen_entry_and_survives_restart(tmp_path):
    original, path, approval = setup(tmp_path)
    run(path, approval, Provider())
    run(path, approval, Provider(), "second")
    ledger = json.loads(path.read_text())
    assert ledger["calls"][:1] == original["calls"]
    assert sum(c["charged_usd"] for c in ledger["calls"]) == 0.32
    with pytest.raises(PortError, match="LOCAL_CONTINUATION_EXHAUSTED"):
        run(path, approval, Provider(), "third")


@pytest.mark.parametrize("defect", ["release", "edit", "remove", "replace", "limit", "disable"])
def test_mutated_history_or_allowance_never_dispatches(tmp_path, defect):
    ledger, path, approval = setup(tmp_path)
    if defect == "release":
        ledger["calls"][0]["charged_usd"] = 0
    elif defect == "edit":
        ledger["calls"][0]["status"] = "COMPLETED"
    elif defect == "remove":
        ledger["calls"] = []
    elif defect == "replace":
        ledger["calls"][0]["operation_hash"] = fingerprint("other")
    elif defect == "limit":
        ledger["max_usd"] = 2
    else:
        ledger["single_attempt_per_operation"] = False
    path.write_text(json.dumps(ledger))
    provider = Provider()
    with pytest.raises(PortError, match="LOCAL_CONTINUATION_INVALID"):
        run(path, approval, provider)
    assert provider.calls == 0


def test_duplicate_uncertain_operation_never_retries(tmp_path):
    _, path, approval = setup(tmp_path)
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_RETRY_DENIED"):
        run(path, approval, Provider(), "old")


def test_new_provider_failure_preserves_reservation_and_stops_next_call(tmp_path):
    original, path, approval = setup(tmp_path)

    class FailedProvider(Provider):
        async def generate(self, request, output_type):
            raise RuntimeError("unknown provider charge")

    with pytest.raises(RuntimeError, match="unknown provider charge"):
        run(path, approval, FailedProvider())
    ledger = json.loads(path.read_text())
    assert ledger["calls"][:1] == original["calls"]
    assert ledger["calls"][1]["status"] == "AMBIGUOUS_OR_FAILED"
    assert ledger["calls"][1]["charged_usd"] > 0
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        run(path, approval, Provider(), "another")


def test_reservation_still_counts_toward_ceiling(tmp_path):
    _, path, approval = setup(tmp_path, maximum=0.300001)
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_CEILING"):
        run(path, approval, Provider())


@pytest.mark.parametrize("status", ["STARTED", "AMBIGUOUS_OR_FAILED", "COMPLETED"])
def test_every_new_unknown_charge_stops_continuation(tmp_path, status):
    ledger, path, approval = setup(tmp_path)
    ledger["calls"].append(
        {"operation_hash": fingerprint("another"), "status": status, "charged_usd": 0.2}
    )
    path.write_text(json.dumps(ledger))
    before = copy.deepcopy(ledger)
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        run(path, approval, Provider())
    assert json.loads(path.read_text()) == before
