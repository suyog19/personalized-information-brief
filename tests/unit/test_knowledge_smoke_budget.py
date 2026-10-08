"""Spend limits and ambiguous accounting, without provider calls."""

import asyncio
import json
from decimal import Decimal

import pytest

from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from scripts.run_knowledge_learning_smoke import BudgetedModel, failure_record, reservation
from tests.unit.test_knowledge_learning_agent import FixedModel, output, signal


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


@pytest.mark.parametrize("limit", ["additional-cost", "aggregate-cost", "call-count"])
def test_closure_caps_block_before_dispatch(tmp_path, limit):
    class Never:
        async def generate(self, request, output_type):
            pytest.fail("A blocked call must not reach the provider")

    request = prepare_request(signal())
    ledger = {"calls": [{}] * 4 if limit == "call-count" else []}
    if limit == "call-count":
        ledger["calls"] = [{"accounted_usd": "0"} for _ in range(4)]
    model = BudgetedModel(
        Never(),
        Decimal("2"),
        ledger,
        tmp_path / "ledger.json",
        prior_cost=Decimal("2") if limit == "aggregate-cost" else Decimal("0.0051832"),
        prior_calls=7,
        max_calls=4,
        max_total_calls=11,
        additional_ceiling=Decimal("0.00001") if limit == "additional-cost" else Decimal("0.05"),
    )
    with pytest.raises(PortError):
        asyncio.run(model.generate(request, LearningResponse))


def test_schema_rejects_model_authored_identity_without_preserving_it():
    value = output("SPLIT")
    value["changes"][0]["proposed_narratives"][0]["id"] = "invented-sensitive-id"
    agent = KnowledgeLearningAgent(FixedModel(value))
    with pytest.raises(PortError) as caught:
        asyncio.run(agent.evaluate(Principal(user_id="owner"), signal()))
    assert caught.value.error.code == "LEARNING_SCHEMA_INVALID"
    record = failure_record(agent, signal(), caught.value)
    assert record["output"] is None
    assert "invented-sensitive-id" not in json.dumps(record)
    assert "Qualified synthetic context" not in json.dumps(record)


def test_structural_failure_keeps_only_authorized_diagnostics():
    value = output("SPLIT")
    value["changes"][0]["affected_refs"][0]["id"] = "invented-sensitive-id"
    agent = KnowledgeLearningAgent(FixedModel(value))
    with pytest.raises(PortError) as caught:
        asyncio.run(agent.evaluate(Principal(user_id="owner"), signal()))
    record = failure_record(agent, signal(), caught.value)
    assert record["diagnostic_changes"][0]["operation"] == "SPLIT"
    assert "invented-sensitive-id" not in json.dumps(record)
    assert "Qualified synthetic context" not in json.dumps(record)
