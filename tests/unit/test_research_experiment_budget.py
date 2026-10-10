import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest

from pib.adapters.model.research_experiment_budget import (
    ExperimentBudget,
    ExperimentModel,
    ExperimentTool,
)
from pib.agents.research.models import FidelityReview
from pib.core.errors import PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.tools.models import ToolRequest, ToolResponse


def ledger(tmp_path, phase="development"):
    path = tmp_path / "ledger.sqlite"
    ExperimentBudget.initialize(path)
    return ExperimentBudget(path, phase)


def test_historical_charge_and_phase_allocations_survive_restart(tmp_path):
    budget = ledger(tmp_path)
    assert budget.report()["estimated_settled_usd"] == 0.021
    key = budget.reserve("one", "fingerprint", "search", 0.007)
    budget.settle(key, 0.007, {"basis": "configured_tariff"})
    restarted = ExperimentBudget(budget.path, "validation")
    report = restarted.report()
    assert report["remaining_authorization_usd"] == pytest.approx(1.972)
    assert report["allocations_usd"]["browser"] == 0.6
    assert report["actual_provider_billing"] == "unverified"
    with pytest.raises(FileExistsError):
        ExperimentBudget.initialize(budget.path)


def test_cross_process_style_atomic_reservation_prevents_overspend(tmp_path):
    budget = ledger(tmp_path)

    def claim(i):
        try:
            ExperimentBudget(budget.path, "development").reserve(str(i), str(i), "model", 0.6)
            return True
        except PortError:
            return False

    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(claim, range(4))) == 1
    assert budget.report()["outstanding_reservations_usd"] == 0.6
    # Exhausted development allocation never consumes browser/validation reserve.
    with pytest.raises(PortError, match="AGGREGATE_CEILING"):
        budget.reserve("last", "last", "review", 0.4)


@pytest.mark.parametrize("amount", [-1, float("nan"), float("inf")])
def test_invalid_prices_fail_before_reservation(tmp_path, amount):
    budget = ledger(tmp_path)
    with pytest.raises(ValueError):
        budget.reserve("bad", "bad", "model", amount)
    assert len(budget.report()["calls"]) == 1


def test_ambiguous_failure_and_zero_cost_dispatch_are_counted(tmp_path):
    budget = ledger(tmp_path)

    class Broken:
        async def execute(self, request):
            assert budget.report()["outstanding_reservations_usd"] == 0.007
            raise TimeoutError()

    request = ToolRequest(
        operation_ref="one", tool_name="public_search", tool_version="v1", arguments={}
    )
    tool = ExperimentTool(Broken(), budget, 0.007)
    with pytest.raises(TimeoutError):
        asyncio.run(tool.execute(request))
    with pytest.raises(PortError, match="ALREADY_DISPATCHED"):
        asyncio.run(tool.execute(request))
    inspection = budget.reserve("inspection", "hash", "inspection", 0)
    budget.settle(inspection, 0, {})
    report = budget.report()
    assert len(report["calls"]) == 3
    assert report["outstanding_reservations_usd"] == 0.007


def test_settlement_above_worst_case_keeps_reservation(tmp_path):
    budget = ledger(tmp_path)
    key = budget.reserve("one", "one", "search", 0.007)
    with pytest.raises(PortError, match="TARIFF_EXCEEDED"):
        budget.settle(key, 0.008, {})
    assert budget.report()["outstanding_reservations_usd"] == 0.007


def test_model_review_usage_reconciles_tokens_without_claiming_billing(tmp_path):
    budget = ledger(tmp_path)

    class Provider:
        async def generate(self, request, output_type):
            assert budget.report()["outstanding_reservations_usd"] > 0
            return ModelResponse(
                output={},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=100, output_tokens=20),
            )

    model = ExperimentModel(Provider(), budget, 0.4e-6, 1.6e-6)
    request = ModelRequest(
        operation_ref="review",
        instructions="Review evidence",
        input_json="{}",
        prompt_version="research-fidelity-v0.1",
        output_schema_version="v1",
        max_output_tokens=100,
    )
    asyncio.run(model.generate(request, FidelityReview))
    call = budget.report()["calls"][-1]
    assert call["kind"] == "review"
    assert call["charged"] == pytest.approx(0.000072)
    assert call["metadata"]["input_tokens"] == 100


def test_missing_ledger_never_auto_initializes(tmp_path):
    with pytest.raises(ValueError, match="approved"):
        ExperimentBudget(tmp_path / "missing.sqlite", "browser")


def test_successful_inspection_counted_with_no_provider_fee(tmp_path):
    budget = ledger(tmp_path)

    class Provider:
        async def execute(self, request):
            return ToolResponse(content={}, cost_usd=0)

    tool = ExperimentTool(Provider(), budget, 0)
    request = ToolRequest(
        operation_ref="inspection", tool_name="inspect_source", tool_version="v1", arguments={}
    )
    asyncio.run(tool.execute(request))
    assert budget.report()["calls"][-1]["kind"] == "inspection"
