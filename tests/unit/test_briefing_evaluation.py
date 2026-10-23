"""Financial/control-path tests only. No real model or IAM calls."""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from pib.agents.brief_composer import COMPOSE_INSTRUCTIONS
from pib.core.final_brief import (
    BRIEF_SCHEMA,
    COMPOSER_PROMPT,
    BriefBlock,
    BriefInput,
    FinalBriefContent,
    required_qualifications,
)
from pib.core.research import BriefingFinding
from pib.evaluation.briefing import evaluate, probes
from pib.evaluation.briefing_budget import (
    AccountedBriefModel,
    BriefEvaluationLedger,
    EvaluationStop,
)
from pib.evaluation.briefing_fixtures import admitted_cases, fixture_input
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


def request(index=0, *, tokens=100):
    return ModelRequest(
        operation_ref=f"briefing-dev-v0.3:case:test{index}:compose:0",
        instructions=COMPOSE_INSTRUCTIONS,
        input_json='{"fixture":true}',
        prompt_version=COMPOSER_PROMPT,
        output_schema_version=BRIEF_SCHEMA,
        max_output_tokens=tokens,
    )


def reply(**usage):
    return ModelResponse(
        output={"mock": True}, provider="mock", model="mock", usage=ModelUsage(**usage)
    )


def test_call_limit_survives_new_ledger_instance_and_success_replays(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    ledger = BriefEvaluationLedger(path, max_calls=2)
    for index in range(2):
        req = request(index)
        assert ledger.reserve(req, FinalBriefContent) is None
        ledger.finish(req, reply(input_tokens=100, output_tokens=20), {})
    reopened = BriefEvaluationLedger(path, max_calls=2)
    assert reopened.reserve(request(0), FinalBriefContent).provider == "mock"
    with pytest.raises(EvaluationStop):
        reopened.reserve(request(2), FinalBriefContent)
    assert reopened.summary()["calls"] == 2
    with pytest.raises(EvaluationStop):
        BriefEvaluationLedger(path, max_calls=3)


def test_cost_reservation_stops_before_dispatch(tmp_path):
    ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3", max_usd=0.01)
    first = request()
    ledger.reserve(first, FinalBriefContent)
    ledger.finish(first, reply(input_tokens=2000, output_tokens=0), {})
    with pytest.raises(EvaluationStop):
        ledger.reserve(request(1), FinalBriefContent)
    assert ledger.summary()["known_cost_usd"] == 0.004
    assert ledger.summary()["calls"] == 1


@pytest.mark.parametrize("response", [None, reply()])
def test_uncertain_charge_is_retained_and_cannot_retry_or_continue(tmp_path, response):
    ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")
    req = request()
    ledger.reserve(req, FinalBriefContent)
    with pytest.raises(EvaluationStop):
        ledger.finish(req, response, {})
    assert ledger.summary()["unresolved_exposure_usd"] > 0
    for next_request in (req, request(1)):
        with pytest.raises(EvaluationStop):
            ledger.reserve(next_request, FinalBriefContent)


def test_known_failed_call_counts_and_provider_overrun_freezes(tmp_path):
    ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")
    req = request()
    ledger.reserve(req, FinalBriefContent)
    ledger.finish(req, None, {"usage": {"input_tokens": 50, "output_tokens": 0}}, "KNOWN_FAILURE")
    assert ledger.summary()["calls"] == 1
    with pytest.raises(EvaluationStop):
        ledger.reserve(req, FinalBriefContent)
    other = request(1)
    ledger.reserve(other, FinalBriefContent)
    with pytest.raises(EvaluationStop):
        ledger.finish(other, reply(input_tokens=100000, output_tokens=1), {})
    with pytest.raises(EvaluationStop):
        ledger.reserve(request(2), FinalBriefContent)


def test_one_pending_operation_serializes_concurrent_dispatches(tmp_path):
    ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")

    def reserve(index):
        try:
            ledger.reserve(request(index), FinalBriefContent)
            return True
        except EvaluationStop:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(reserve, [1, 2])) == 1
    assert ledger.summary()["calls"] == 1


def test_missing_ledger_cannot_silently_replenish_allowance(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    BriefEvaluationLedger(path)
    path.rename(tmp_path / "retained.sqlite3")
    with pytest.raises(EvaluationStop, match="lost"):
        BriefEvaluationLedger(path)


def test_interrupted_reservation_survives_process_restart(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    BriefEvaluationLedger(path).reserve(request(), FinalBriefContent)
    reopened = BriefEvaluationLedger(path)
    assert reopened.summary()["unresolved_exposure_usd"] > 0
    with pytest.raises(EvaluationStop):
        reopened.reserve(request(1), FinalBriefContent)


def test_authorization_failure_prevents_reservation_and_provider_call(tmp_path):
    async def deny():
        raise ValueError("Denied")

    async def exercise():
        ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")
        inner = MockModel()
        model = AccountedBriefModel(inner, ledger, tmp_path / "events.jsonl", preflight=deny)
        with pytest.raises(ValueError, match="Denied"):
            await model.generate(request(), FinalBriefContent)
        assert inner.calls == ledger.summary()["calls"] == 0

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "limits", [{"max_calls": 39}, {"max_usd": 6.01}, {"max_usd": float("nan")}]
)
def test_cannot_broaden_authorized_envelope(tmp_path, limits):
    with pytest.raises(EvaluationStop):
        BriefEvaluationLedger(tmp_path / "ledger.sqlite3", **limits)


def test_request_bound_and_changed_identity_are_fenced(tmp_path):
    ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")
    with pytest.raises(EvaluationStop):
        ledger.reserve(request(tokens=5001), FinalBriefContent)
    req = request()
    ledger.reserve(req, FinalBriefContent)
    ledger.finish(req, reply(input_tokens=1, output_tokens=1), {})
    with pytest.raises(EvaluationStop):
        ledger.reserve(req.model_copy(update={"input_json": "{}"}), FinalBriefContent)


class MockModel:
    def __init__(self):
        self.calls = 0

    async def generate(self, req, output_type):
        self.calls += 1
        raw = json.loads(req.input_json)
        input = BriefInput.model_validate(raw["approved_research"])
        claims = " ".join(f.claim for f in input.outcome.findings) or "No supported conclusion."
        if output_type is FinalBriefContent:
            uncertainty, limitations, unmet = required_qualifications(input)
            citations = {a.assessment_ref: a.observation_ref for a in input.assessments}
            output = FinalBriefContent(
                title="Mock result",
                summary=BriefBlock(
                    text=claims, finding_refs=tuple(f.finding_ref for f in input.outcome.findings)
                ),
                findings=tuple(
                    BriefingFinding(
                        finding_ref=f.finding_ref,
                        text=f.claim,
                        citation_observation_refs=tuple(citations[a] for a in f.assessment_refs),
                    )
                    for f in input.outcome.findings
                ),
                uncertainties=tuple(uncertainty),
                limitations=tuple(limitations),
                unresolved_requirements=tuple(unmet),
            ).model_dump(mode="json")
        else:
            accepted = raw["brief"]["summary"]["text"] == claims
            output = {
                "verdict": "ACCEPT" if accepted else "REJECT",
                "summary": "Mock control decision",
                "objections": []
                if accepted
                else [
                    {
                        "category": "PRESENTATION",
                        "severity": "MATERIAL",
                        "message": "Mock material objection",
                        "context_refs": [input.outcome.outcome_ref],
                    }
                ],
            }
        return ModelResponse(
            output=output,
            provider="mock",
            model="mock",
            usage=ModelUsage(input_tokens=100, output_tokens=50),
        )


def test_full_development_mock_run_records_real_call_accounting_and_seed_labels(tmp_path):
    async def exercise():
        ledger = BriefEvaluationLedger(tmp_path / "ledger.sqlite3")
        inner = MockModel()
        model = AccountedBriefModel(inner, ledger, tmp_path / "events.jsonl")
        await probes(model, tmp_path)
        await evaluate(model, tmp_path, ledger)
        assert inner.calls == ledger.summary()["calls"] == 25
        for case in admitted_cases():
            fixture_input(case)
            record = json.loads((tmp_path / (case["id"] + ".json")).read_text())
            assert not record["production_publication"]
            assert record["composition"]["disposition"] == "PUBLISHED"
            if case["expected_fidelity"] == "REJECT":
                assert not record["seed_is_model_output"]
                assert len(record["composition"]["attempts"]) == 2
        await evaluate(model, tmp_path, ledger)
        assert inner.calls == 25

    asyncio.run(exercise())
