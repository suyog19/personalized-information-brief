"""Deterministic paid-call accounting controls, not semantic evidence."""

import asyncio
import json
from decimal import Decimal

import pytest

from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.core.errors import PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts.run_personalization_smoke import BudgetedModel
from tests.unit.test_semantic_agent import formed


def request():
    return ModelRequest(
        operation_ref="fixture",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=20,
    )


class Provider:
    calls = 0
    last_response_metadata = {"usage": {"input_tokens_details": {"cached_tokens": 8}}}

    async def generate(self, value, output_type):
        self.calls += 1
        assert json.loads(self.path.read_text())["calls"][-1]["status"] == "RESERVED"
        return ModelResponse(
            output=formed(),
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=3),
        )


def test_reservation_precedes_dispatch_and_cached_usage_is_measured(tmp_path):
    provider = Provider()
    provider.path = tmp_path / "ledger.json"
    ledger = {"calls": [], "max_calls": 60, "approved_usd": "2", "current_stage": "fixture"}
    model = BudgetedModel(provider, ledger, provider.path)
    asyncio.run(model.generate(request(), FormationResponse))
    entry = json.loads(provider.path.read_text())["calls"][0]
    assert entry["status"] == "COMPLETED"
    assert Decimal(entry["measured_usd"]) == Decimal("0.0000064")
    assert Decimal(entry["reservation_usd"]) > Decimal(entry["accounted_usd"])


@pytest.mark.parametrize("limit", ["calls", "cost"])
def test_cumulative_limits_include_ambiguous_attempts_without_dispatch(tmp_path, limit):
    provider = Provider()
    ledger = {
        "calls": [{"accounted_usd": "2", "status": "FAILED_OR_AMBIGUOUS"}]
        if limit == "cost"
        else [{"accounted_usd": "0.001"}] * 60,
        "max_calls": 60,
        "approved_usd": "2",
        "current_stage": "fixture",
    }
    model = BudgetedModel(provider, ledger, tmp_path / "ledger.json")
    with pytest.raises(PortError, match="PHASE6_SPEND_LIMIT"):
        asyncio.run(model.generate(request(), FormationResponse))
    assert provider.calls == 0
