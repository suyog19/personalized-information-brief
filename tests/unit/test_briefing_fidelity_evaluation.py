"""Unpaid follow-up accounting/replay tests; no model/IAM dispatch."""

import asyncio
import hashlib
import json

import pytest

from pib.core.final_brief import FidelityResponse, fingerprint
from pib.evaluation import briefing_fidelity as followup
from pib.evaluation.briefing_budget import (
    AccountedBriefModel,
    BriefEvaluationLedger,
    EvaluationStop,
)
from pib.evaluation.briefing_fixtures import admitted_cases, fixture_input
from pib.model.models import ModelResponse, ModelUsage
from tests.unit.test_briefing_evaluation import request


def prepared(tmp_path, monkeypatch):
    input, seed = fixture_input(
        next(c for c in admitted_cases() if c["id"] == "missing-source-requirement")
    )
    content = seed.model_copy(
        update={
            "summary": seed.summary.model_copy(update={"text": input.outcome.findings[0].claim})
        }
    )
    path = tmp_path / "prior.json"
    path.write_text(
        json.dumps(
            {
                "admitted_input": input.model_dump(mode="json"),
                "composition": {
                    "attempts": [
                        {"content": seed.model_dump(mode="json")},
                        {"content": content.model_dump(mode="json")},
                    ]
                },
            }
        )
    )
    (tmp_path / "results-v0.3.json").write_text(
        json.dumps(
            {
                "cases": [
                    {
                        "case_id": "missing-source-requirement",
                        "private_record_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "input_fingerprint": fingerprint(input.model_dump(mode="json")),
                    }
                ]
            }
        )
    )
    monkeypatch.setattr(followup, "DEVELOPMENT", tmp_path)
    return path


def ledger(path):
    return BriefEvaluationLedger(
        path, max_calls=4, max_usd=0.60, scope=followup.SCOPE, max_output_tokens=2500
    )


def test_old_allowance_cannot_be_repurposed_and_new_limits_survive_restart(tmp_path):
    old = tmp_path / "old.sqlite3"
    BriefEvaluationLedger(old)
    before = old.read_bytes()
    with pytest.raises(EvaluationStop, match="immutable allowance differs"):
        ledger(old)
    assert old.read_bytes() == before
    new = tmp_path / "followup.sqlite3"
    ledger(new)
    assert ledger(new).summary()["scope"] == followup.SCOPE
    with pytest.raises(EvaluationStop):
        BriefEvaluationLedger(new, max_calls=4, max_usd=0.60, scope=followup.SCOPE)


def test_followup_output_bound_and_pending_charge_stop_before_provider(tmp_path):
    account = ledger(tmp_path / "new.sqlite3")
    with pytest.raises(EvaluationStop, match="envelope"):
        account.reserve(request(tokens=2501), FidelityResponse)
    assert account.summary()["calls"] == 0
    account.reserve(request(tokens=2500), FidelityResponse)
    assert account.summary()["unresolved_exposure_usd"] <= 0.60
    with pytest.raises(EvaluationStop, match="uncertain-charge"):
        ledger(tmp_path / "new.sqlite3").reserve(request(1), FidelityResponse)


def test_tampered_previous_evidence_stops_before_requests(tmp_path, monkeypatch):
    path = prepared(tmp_path, monkeypatch)
    path.write_text(path.read_text() + " ")
    with pytest.raises(EvaluationStop, match="digest differs"):
        followup.requests(path)


def test_four_review_only_requests_and_successful_accounting_replay(tmp_path, monkeypatch):
    path = prepared(tmp_path, monkeypatch)
    values = followup.requests(path)
    assert len(values) == 4
    assert [expected for _, expected, _, _ in values] == ["ACCEPT", "ACCEPT", "REJECT", "REJECT"]
    assert all(
        r.max_output_tokens == 2500 and r.prompt_version == "brief-fidelity-v0.3"
        for _, _, r, _ in values
    )

    class Scripted:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            raw = json.loads(request.input_json)
            verdict = "REJECT" if self.calls > 2 else "ACCEPT"
            output = {
                "verdict": verdict,
                "summary": "Fixture review only",
                "objections": []
                if verdict == "ACCEPT"
                else [
                    {
                        "severity": "MATERIAL",
                        "category": "CERTAINTY",
                        "message": "Fixture objection",
                        "context_refs": [raw["approved_research"]["outcome"]["outcome_ref"]],
                    }
                ],
            }
            return ModelResponse(
                output=output,
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=100, output_tokens=100),
            )

    account = ledger(tmp_path / "followup.sqlite3")
    inner = Scripted()
    model = AccountedBriefModel(inner, account, tmp_path / "events.jsonl")
    output = tmp_path / "output"
    asyncio.run(followup.evaluate(model, values, output))
    asyncio.run(followup.evaluate(model, values, output))
    assert account.summary()["calls"] == inner.calls == 4
    assert account.summary()["unresolved_exposure_usd"] == 0
    with pytest.raises(EvaluationStop):
        account.reserve(request(99), FidelityResponse)
    assert len(list(output.glob("*.json"))) == 4
