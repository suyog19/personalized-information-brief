"""Paid smoke must refuse excess cost before I/O and retain failed-call estimates."""

import asyncio

import pytest

from pib.agents.intent_formation.models import FidelityReview
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts.run_context_progress_smoke import BudgetExceeded, CostGuard, cost, projection


class Model:
    def __init__(self, error=None):
        self.calls = 0
        self.error = error

    async def generate(self, request, output_type):
        self.calls += 1
        if self.error:
            raise self.error
        return ModelResponse(
            output={"status": "PASS", "reviewed_revision": 1},
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=100, output_tokens=20),
        )


def request():
    return ModelRequest(
        operation_ref="operation:fixture",
        instructions="Review the supported intent.",
        input_json='{"revision":1}',
        prompt_version="v0.3",
        output_schema_version="semantic-v0.1.2",
        max_output_tokens=4096,
    )


def test_preflight_is_bounded_to_eight_cases_and_five_dollars():
    plan = projection()
    assert plan["cases"] == 8
    assert plan["trials_per_case"] == 1
    assert plan["grader_calls"]["ceiling"] == 4
    assert plan["conservative_estimated_usd"] <= plan["budget_usd"] == 5


def test_projected_excess_refuses_before_paid_io():
    model = Model()
    guarded = CostGuard(model, cap=0.001)
    with pytest.raises(BudgetExceeded):
        asyncio.run(guarded.generate(request(), FidelityReview))
    assert model.calls == 0
    assert guarded.ledger == []


def test_reported_usage_replaces_reservation():
    model = Model()
    guarded = CostGuard(model)
    asyncio.run(guarded.generate(request(), FidelityReview))
    assert guarded.ledger[0]["accounted_estimated_usd"] == cost(100, 20)
    assert guarded.ledger[0]["reported_input_tokens"] == 100


def test_failed_call_keeps_reservation_and_does_not_retry():
    error = PortError(
        ControlError(category=ErrorCategory.MODEL_UNAVAILABLE, code="fixture_failure")
    )
    model = Model(error)
    guarded = CostGuard(model)
    with pytest.raises(PortError) as caught:
        asyncio.run(guarded.generate(request(), FidelityReview))
    assert caught.value is error
    assert model.calls == 1
    assert guarded.ledger[0]["reported_input_tokens"] is None
    assert guarded.ledger[0]["accounted_estimated_usd"] >= cost(1024, 4096)
