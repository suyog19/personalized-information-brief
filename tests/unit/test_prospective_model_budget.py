"""Prospective demand shares the existing allowance, never grants new funding."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.core.errors import PortError
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.model.prospective import (
    ProspectiveModelTail,
    current_model_tail,
    prospective_model_scope,
)
from tests.presentation_support import run
from tests.unit.test_research_sequence import Output, request


class Provider:
    calls = 0

    async def generate(self, request, output_type):
        self.calls += 1
        return ModelResponse(
            output={"value": "authored"},
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=10, output_tokens=5),
        )


def fixture(tmp_path):
    path = tmp_path / "new-synthetic-budget.json"
    ledger = {
        "approval_ref": "UNPAID_SYNTHETIC_ONLY",
        "max_calls": 10,
        "max_usd": 2.0,
        "single_attempt_per_operation": True,
        "calls": [],
    }
    path.write_text(json.dumps(ledger))
    policy = OutputCapacityPolicy()
    budget = LocalAcceptanceBudget(
        Provider(), path, 0.000001, 0.000002, output_capacity_policy=policy
    )
    tail = ProspectiveModelTail(
        role_calls={"general": 2},
        policy=policy,
        input_price_usd=0.000001,
        output_price_usd=0.000002,
        cost_usd=0.112384,
    )
    return budget, tail, ledger


@pytest.mark.parametrize(
    "mutation,reason",
    [
        ({"max_calls": 1}, "MODEL_CALLS"),
        ({"max_usd": 0.1}, "COST"),
        ({"input_token_price_ceiling_usd": 0.000003}, "UNKNOWN"),
        ({"calls": [{"status": "AMBIGUOUS_OR_FAILED", "charged_usd": 0.01}]}, "UNRESOLVED"),
        ({"calls": [{"status": "COMPLETED", "charged_usd": 0.01}]}, "UNRESOLVED"),
        ({"conversation_binding_fingerprint": "missing-authority"}, "UNKNOWN"),
    ],
)
def test_preflight_rejects_incomplete_funding_without_calls_or_mutations(
    tmp_path, mutation, reason
):
    budget, tail, ledger = fixture(tmp_path)
    ledger.update(mutation)
    budget.path.write_text(json.dumps(ledger))
    before = budget.path.read_bytes()
    with pytest.raises(PortError, match="CORRECTION_SEQUENCE_FUNDED_" + reason):
        run(budget.preflight_sequence(tail))
    assert budget.path.read_bytes() == before
    assert budget.provider.calls == 0


def test_dispatch_rechecks_complete_tail_after_preflight_and_proves_no_dispatch(tmp_path):
    budget, tail, ledger = fixture(tmp_path)

    async def exercise():
        await budget.preflight_sequence(tail)
        # A completed intervening operation consumes headroom after lookahead.
        ledger["calls"] = [
            {
                "operation_hash": "another-operation",
                "status": "COMPLETED",
                "charged_usd": 1.9,
                "input_tokens": 10,
                "output_tokens": 5,
            }
        ]
        budget.path.write_text(json.dumps(ledger))
        before = budget.path.read_bytes()
        with prospective_model_scope(tail):
            with pytest.raises(PortError, match="CORRECTION_SEQUENCE_FUNDED_COST") as failure:
                await budget.generate(
                    budget.output_capacity_policy.prepare(request(), Output), Output
                )
        assert failure.value.error.model_execution.phase == "BEFORE_DISPATCH"
        assert budget.path.read_bytes() == before
        assert budget.provider.calls == 0
        assert current_model_tail() is None

    run(exercise())


@pytest.mark.parametrize("change", ["roles", "expiry", "policy", "calls", "amount"])
def test_activity_restrictions_also_bound_the_complete_remaining_sequence(tmp_path, change):
    budget, tail, ledger = fixture(tmp_path)
    ledger.update(
        conversation_binding_fingerprint="owned-synthetic-binding",
        conversation_active="activity",
        conversation_expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        conversation_capacity_policy=tail.policy.model_dump(mode="json"),
        conversation_capacity_plans={
            "synthetic": {
                "groups": [{"roles": ["general"], "calls": 2}],
            }
        },
        conversation_activities={
            "activity": {
                "status": "ADMITTED",
                "mode": "synthetic",
                "opening_calls": 0,
                "calls_bound": 2,
                "amount_bound": 0.2,
            }
        },
    )
    budget._conversation_activity.set("activity")
    # First prove the complete two-operation tail fits the activity.
    budget.path.write_text(json.dumps(ledger))
    run(budget.preflight_sequence(tail))
    if change == "roles":
        ledger["conversation_capacity_plans"]["synthetic"]["groups"][0]["calls"] = 1
    elif change == "expiry":
        ledger["conversation_expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    elif change == "policy":
        ledger["conversation_capacity_policy"] = {"version": "unsupported"}
    elif change == "calls":
        ledger["conversation_activities"]["activity"]["calls_bound"] = 1
    else:
        ledger["conversation_activities"]["activity"]["amount_bound"] = 0.1
    budget.path.write_text(json.dumps(ledger))
    before = budget.path.read_bytes()
    with pytest.raises(PortError, match="CORRECTION_SEQUENCE_FUNDED_"):
        run(budget.preflight_sequence(tail))
    assert budget.path.read_bytes() == before
    assert budget.provider.calls == 0


def test_prospective_scope_and_legacy_dispatch_keep_the_original_response(tmp_path):
    budget, tail, _ = fixture(tmp_path)
    with prospective_model_scope(tail):
        with prospective_model_scope(None):
            assert current_model_tail() == tail
    assert current_model_tail() is None
    result = run(budget.generate(request(), Output))
    assert result.output == {"value": "authored"}
    assert budget.provider.calls == 1


def test_tail_rejects_unknown_roles_and_understated_cost(tmp_path):
    _, tail, _ = fixture(tmp_path)
    for change in ({"role_calls": {"unknown": 1}}, {"cost_usd": 0.01}):
        with pytest.raises(ValueError):
            ProspectiveModelTail.model_validate({**tail.model_dump(), **change})
