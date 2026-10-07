import asyncio

import pytest

from pib.agents.intent_formation.models import FidelityReview
from pib.model.models import ModelRequest
from scripts.run_semantic_v05_regression import BudgetModel, RegressionStop


def request():
    return ModelRequest(
        operation_ref="one",
        instructions="test",
        input_json="{}",
        prompt_version="formation-v0.5",
        output_schema_version="test",
        max_output_tokens=4096,
    )


def test_shared_prior_spend_and_dirty_head_reject_before_io(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.run_semantic_v05_regression.git_state", lambda: ("head", False))

    class Inner:
        async def generate(self, *args):
            pytest.fail("Paid I/O must not occur")

    model = BudgetModel(Inner(), tmp_path, "head", prior=4.99, cap=5)
    with pytest.raises(RegressionStop, match="ceiling"):
        asyncio.run(model.generate(request(), FidelityReview))
    assert not (tmp_path / "cost-ledger.jsonl").exists()
    monkeypatch.setattr("scripts.run_semantic_v05_regression.git_state", lambda: ("head", True))
    with pytest.raises(RegressionStop, match="dirty"):
        asyncio.run(BudgetModel(Inner(), tmp_path, "head").generate(request(), FidelityReview))


def test_failed_call_retains_durable_reservation(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.run_semantic_v05_regression.git_state", lambda: ("head", False))

    class Inner:
        async def generate(self, *args):
            raise RuntimeError("injected")

    model = BudgetModel(Inner(), tmp_path, "head")
    with pytest.raises(RuntimeError, match="injected"):
        asyncio.run(model.generate(request(), FidelityReview))
    assert model.entries[0]["event"] == "RESERVED"
    assert model.entries[0]["usd"] > 0
    assert (tmp_path / "cost-ledger.jsonl").exists()


def test_unapproved_higher_cap_is_rejected(tmp_path):
    with pytest.raises(RegressionStop, match="USD 5"):
        BudgetModel(object(), tmp_path, "head", cap=6)
