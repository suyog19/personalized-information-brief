"""Concurrent dispatch and ambiguous debit controls; no semantic-quality claims."""

import asyncio
import json
from decimal import Decimal

import pytest

from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.core.errors import PortError
from pib.model.models import ModelResponse, ModelUsage
from scripts.run_phase8_acceptance import approval
from scripts.run_product_integration_demo import BudgetedModel
from tests.unit.test_personalization_smoke_budget import request
from tests.unit.test_semantic_agent import formed


def test_overlapping_local_calls_share_durable_cap_and_metadata(tmp_path):
    class Provider:
        calls = 0
        last_response_metadata = {}

        async def generate(self, value, output_type):
            self.calls += 1
            assert json.loads(path.read_text())["calls"][-1]["status"] == "RESERVED"
            await asyncio.sleep(0.01)
            return ModelResponse(
                output=formed(),
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=10, output_tokens=3),
            )

    path = tmp_path / "ledger.json"
    ledger = {"calls": [], "max_calls": 1, "approved_usd": "0.50", "current_stage": "fixture"}
    provider = Provider()
    model = BudgetedModel(provider, ledger, path)

    async def exercise():
        outcomes = await asyncio.gather(
            model.generate(request(), FormationResponse),
            model.generate(request(), FormationResponse),
            return_exceptions=True,
        )
        assert sum(isinstance(result, PortError) for result in outcomes) == 1

    asyncio.run(exercise())
    assert provider.calls == 1
    assert len(json.loads(path.read_text())["calls"]) == 1


def test_cancellation_retains_full_paid_reservation_and_blocks_replay(tmp_path):
    class Provider:
        calls = 0

        async def generate(self, value, output_type):
            self.calls += 1
            raise asyncio.CancelledError

    path = tmp_path / "ledger.json"
    ledger = {"calls": [], "max_calls": 1, "approved_usd": "0.50", "current_stage": "fixture"}
    provider = Provider()
    model = BudgetedModel(provider, ledger, path)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(model.generate(request(), FormationResponse))
    entry = json.loads(path.read_text())["calls"][0]
    assert Decimal(entry["accounted_usd"]) == Decimal(entry["reservation_usd"]) > 0
    with pytest.raises(PortError, match="SPEND_LIMIT"):
        asyncio.run(model.generate(request(), FormationResponse))
    assert provider.calls == 1


@pytest.mark.parametrize(
    "usd,calls,ref",
    [("NaN", 24, "fresh"), ("0.51", 24, "fresh"), ("0.50", 25, "fresh"), ("0.50", 24, "")],
)
def test_phase8_requires_bounded_fresh_approval(usd, calls, ref):
    from argparse import Namespace

    with pytest.raises(ValueError):
        approval(Namespace(approved_usd=Decimal(usd), approved_calls=calls, approval_ref=ref))
