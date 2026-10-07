import asyncio
import json
from contextlib import asynccontextmanager

import pytest
from pydantic import BaseModel

from pib.bootstrap.settings import Settings
from pib.evaluation import milestone
from pib.evaluation.corpus import Partition, load_corpus
from pib.evaluation.harness import select_scenarios
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


class Payload(BaseModel):
    value: bool


def request(ref="call:1", size=20):
    return ModelRequest(
        operation_ref=ref,
        instructions="test",
        input_json="x" * size,
        prompt_version="formation-v0.4",
        output_schema_version="test",
        max_output_tokens=4096,
    )


def clean(monkeypatch):
    monkeypatch.setattr(milestone, "git_state", lambda: ("frozen", False))


def test_dirty_and_changed_head_stop_before_reservation(tmp_path, monkeypatch):
    ledger = milestone.CostLedger(tmp_path / "ledger.jsonl", "frozen")
    for state in [("frozen", True), ("changed", False)]:
        monkeypatch.setattr(milestone, "git_state", lambda state=state: state)
        with pytest.raises(milestone.MilestoneStop, match="HEAD"):
            ledger.reserve(request(), Payload)
    assert not ledger.path.exists()


def test_reservation_covers_outstanding_concurrent_calls(tmp_path, monkeypatch):
    clean(monkeypatch)
    ledger = milestone.CostLedger(tmp_path / "ledger.jsonl", "frozen")
    # Each call reserves roughly USD 10; the second must be refused before I/O.
    ledger.reserve(request(size=5_000_000), Payload)
    with pytest.raises(milestone.MilestoneStop, match="USD 20"):
        ledger.reserve(request("call:2", size=5_000_000), Payload)
    restored = milestone.CostLedger(ledger.path, "frozen")
    assert len(restored.entries) == 1
    assert restored.accounted_usd == ledger.accounted_usd
    assert restored.summary()["uncertain_reservations"] == 1


def test_record_response_before_return_and_settle_budget(tmp_path, monkeypatch):
    clean(monkeypatch)
    ledger = milestone.CostLedger(tmp_path / "ledger.jsonl", "frozen")

    class Inner:
        async def generate(self, req, output_type):
            return ModelResponse(
                output={"value": True},
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=100, output_tokens=10),
            )

    output = tmp_path / "calls"
    output.mkdir()
    model = milestone.BudgetModel(Inner(), ledger, output)
    asyncio.run(model.generate(request(), Payload))
    files = list(output.glob("*.json"))
    assert len(files) == 1
    assert json.loads(files[0].read_text())["response"]["output"] == {"value": True}
    assert ledger.accounted_usd == pytest.approx(0.0003)
    assert milestone.CostLedger(ledger.path, "frozen").accounted_usd == ledger.accounted_usd
    with pytest.raises(milestone.MilestoneStop):
        ledger.reserve(request(), Payload)


def test_failed_call_retains_reservation_and_propagates_stop(tmp_path, monkeypatch):
    clean(monkeypatch)
    ledger = milestone.CostLedger(tmp_path / "ledger.jsonl", "frozen")

    class Inner:
        async def generate(self, req, output_type):
            raise milestone.MilestoneStop("injected")

    with pytest.raises(milestone.MilestoneStop, match="injected"):
        asyncio.run(milestone.BudgetModel(Inner(), ledger, tmp_path).generate(request(), Payload))
    assert ledger.summary()["uncertain_reservations"] == 1
    assert ledger.accounted_usd > 0


def test_holdout_partition_controls_use_only_synthetic_rows():
    source = load_corpus(milestone.CORPUS_V2, Partition.DEVELOPMENT)[0]
    rows = tuple(
        source.model_copy(update={"partition": Partition.HOLDOUT, "scenario_id": f"synthetic:{i}"})
        for i in range(10)
    )
    milestone.verify_partition(rows, Partition.HOLDOUT)
    for invalid in [rows[:9], rows + (rows[0],), rows[:9] + (source,)]:
        with pytest.raises(milestone.MilestoneStop, match="exact frozen partition"):
            milestone.verify_partition(invalid, Partition.HOLDOUT)
    with pytest.raises(ValueError, match="HOLDOUT"):
        select_scenarios(Settings(), None, Partition.HOLDOUT)


def test_rejected_validation_gate_never_opens_holdout(tmp_path, monkeypatch):
    clean(monkeypatch)
    monkeypatch.setattr(milestone, "ROOT", tmp_path)
    monkeypatch.setattr(milestone, "verify_plan", lambda: {})

    def reject(head):
        raise milestone.MilestoneStop("Validation rejected")

    def forbidden(*args, **kwargs):
        pytest.fail("Holdout loader called before gate")

    monkeypatch.setattr(milestone, "validation_gate", reject)
    monkeypatch.setattr(milestone, "load_corpus", forbidden)
    with pytest.raises(milestone.MilestoneStop, match="Validation rejected"):
        asyncio.run(milestone.run(Partition.HOLDOUT, "frozen"))
    assert not (tmp_path / "holdout-consumed.json").exists()


def test_existing_output_rejects_before_model_or_corpus(tmp_path, monkeypatch):
    clean(monkeypatch)
    monkeypatch.setattr(milestone, "ROOT", tmp_path)
    monkeypatch.setattr(milestone, "verify_plan", lambda: {})
    (tmp_path / "holdout").mkdir()
    with pytest.raises(milestone.MilestoneStop, match="no overwrite or resume"):
        asyncio.run(milestone.run(Partition.HOLDOUT, "frozen"))


def test_old_milestone_rejects_new_semantic_candidate():
    with pytest.raises(milestone.MilestoneStop, match="Frozen"):
        milestone.verify_plan()


def test_consumption_is_recorded_before_holdout_rows_are_opened(tmp_path, monkeypatch):
    clean(monkeypatch)
    monkeypatch.setattr(milestone, "ROOT", tmp_path)
    monkeypatch.setattr(milestone, "validation_gate", lambda head: {"decision": "test gate"})
    monkeypatch.setattr(
        milestone,
        "verify_plan",
        lambda: {"partitions": {"holdout": {"conservative": {"estimated_usd": 0}}}},
    )

    @asynccontextmanager
    async def configured(settings):
        yield object()

    def open_rows(path, partition, *, allow_holdout=False):
        assert partition == Partition.HOLDOUT and allow_holdout
        assert (tmp_path / "holdout-consumed.json").exists()
        assert (tmp_path / "holdout/preflight.json").exists()
        # Simulate interruption during unseal; no real Holdout rows or paid model.
        raise milestone.MilestoneStop("synthetic interruption")

    monkeypatch.setattr(milestone, "configured_model", configured)
    monkeypatch.setattr(milestone, "load_corpus", open_rows)
    with pytest.raises(milestone.MilestoneStop, match="synthetic interruption"):
        asyncio.run(milestone.run(Partition.HOLDOUT, "frozen"))
    assert (tmp_path / "holdout-consumed.json").exists()
    with pytest.raises(milestone.MilestoneStop, match="no overwrite or resume"):
        asyncio.run(milestone.run(Partition.HOLDOUT, "frozen"))
