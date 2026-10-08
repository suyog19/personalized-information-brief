"""Spend limits and ambiguous accounting, without provider calls."""

import asyncio
import json
from decimal import Decimal

import pytest

from pib.agents.knowledge_learning.agent import prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.errors import PortError
from pib.model.models import ModelResponse, ModelUsage
from scripts.run_knowledge_learning_smoke import BudgetedModel, reservation
from tests.unit.test_knowledge_learning_agent import signal


def test_reservation_is_durable_before_attempt_and_prior_spend_enforced(tmp_path):
    path = tmp_path / "ledger.json"
    ledger = {"calls": []}

    class Provider:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            assert json.loads(path.read_text())["calls"][0]["status"] == "RESERVED"
            return ModelResponse(
                output={},
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=10, output_tokens=10),
            )

    provider = Provider()
    request = prepare_request(signal())
    blocked = BudgetedModel(
        provider,
        Decimal("2"),
        ledger,
        path,
        prior_cost=Decimal("2") - reservation(request) / 2,
        prior_calls=2,
    )
    with pytest.raises(PortError):
        asyncio.run(blocked.generate(request, LearningResponse))
    assert provider.calls == 0
    model = BudgetedModel(provider, Decimal("2"), ledger, path, prior_calls=6)
    asyncio.run(model.generate(request, LearningResponse))
    assert provider.calls == 1
    with pytest.raises(PortError):
        asyncio.run(model.generate(request, LearningResponse))
    assert provider.calls == 1
