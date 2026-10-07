"""Deterministic coverage/seed plumbing; real-model evidence lives under evals."""

import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from pib.agents.intent_formation.models import FidelityReview, WorkingIntent
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.settings import Settings
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.evaluation.corpus import Partition, load_corpus
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts.run_semantic_cleanliness import (
    CORPUS,
    MAX_REQUEST_BYTES,
    REVIEW_CHECKS,
    EvaluationUnavailable,
    QuotaGuard,
    capture,
    digest,
    gate_plan,
    main,
    next_case,
    run,
    save,
    seed,
)


@pytest.mark.parametrize("probe_id", ["lifecycle-basis-narration"])
def test_production_probe_wiring_and_call_bounds_without_provider(probe_id):
    plan, scenarios = gate_plan()
    case = next(c for c in plan["cases"] if c["id"] == probe_id)

    class FixtureModel:
        reviews = 0

        async def generate(self, request, output_type):
            value = json.loads(request.input_json)
            if output_type is FormationResponse:
                _, working = seed(case["field"], contaminated=False)
                working["revision"] = value["next_revision"]
                output = {"working_intent": working, "decision": {"action": "REVIEW_FIDELITY"}}
            else:
                assert output_type is FidelityReview
                self.reviews += 1
                dirty = case["group"] == "probe" and self.reviews == 1
                output = {
                    "status": "REVISE" if dirty else "PASS",
                    "reviewed_revision": value["working_intent"]["revision"],
                    "findings": [
                        {
                            "code": "SEMANTIC_VALUE_NARRATION",
                            "target_ref": case["field"],
                            "evidence_refs": ["turn:current"],
                        }
                    ]
                    if dirty
                    else [],
                }
            return ModelResponse(
                output=output,
                provider="fixture",
                model="fixture",
                usage=ModelUsage(),
            )

    async def exercise():
        guard = QuotaGuard(FixtureModel(), case_id=case["id"], case_cap=case["cap"])
        record = await capture(case, scenarios, guard, Settings(model="gpt-6-sol"))
        assert "error" not in record
        assert len(guard.calls) == case["cap"]
        assert record["agent_step"]["decision"]["action"] == "PROPOSE_INTENT"
        assert record["structural_checks"]["first_review_status"] == (
            "REVISE" if case["group"] == "probe" else "PASS"
        )
        assert record["grader_calls"] == []
        assert all(c["request_bytes"] <= MAX_REQUEST_BYTES for c in guard.calls)

    asyncio.run(exercise())


def test_frozen_gate_is_exactly_three_units_and_seven_calls():
    plan, scenarios = gate_plan()
    assert [c["id"] for c in plan["cases"]] == [
        "IF-DEV-101",
        "lifecycle-basis-narration",
        "IF-VAL-101",
    ]
    assert set(scenarios) == {"IF-DEV-101", "IF-VAL-101"}
    assert sum(c["cap"] for c in plan["cases"]) == 7
    assert plan["grader_calls"] == 0
    assert plan["maximum_total_reservation_usd"] == "1.05"
    assert scenarios["IF-DEV-101"].domain != scenarios["IF-VAL-101"].domain
    assert all(s.partition != Partition.HOLDOUT for s in scenarios.values())


def test_manual_review_blocks_progress_and_binds_to_exact_artifact(tmp_path):
    plan, _ = gate_plan()
    case_id = plan["cases"][0]["id"]
    record = {"agent_step": {"decision": {"action": "PROPOSE_INTENT"}}}
    save(tmp_path / f"{case_id}.json", record)
    with pytest.raises(EvaluationUnavailable, match="requires manual review"):
        next_case(plan, tmp_path)
    review = {
        "case_id": case_id,
        "artifact_sha256": digest(record),
        "reviewer": "Reviewer",
        "conclusion": "PASS",
        "checks": dict.fromkeys(REVIEW_CHECKS, "PASS"),
        "notes": "Checked structured output and current-user evidence.",
    }
    save(tmp_path / f"{case_id}.review.json", review)
    assert next_case(plan, tmp_path)["id"] == plan["cases"][1]["id"]
    for change in (
        {"conclusion": "FAIL"},
        {"conclusion": "REVIEW_REQUIRED"},
        {"artifact_sha256": "wrong"},
        {"checks": dict.fromkeys(REVIEW_CHECKS, "PENDING")},
    ):
        save(tmp_path / f"{case_id}.review.json", review | change)
        with pytest.raises(EvaluationUnavailable, match="not manually accepted"):
            next_case(plan, tmp_path)


def test_persisted_attempts_never_retry_after_refusal_or_crash(tmp_path):
    class RefusingModel:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            raise RuntimeError("Fixture connection failure")

    async def exercise():
        inner = RefusingModel()
        path = tmp_path / "ledger.json"
        guard = QuotaGuard(inner, ledger_path=path)
        request = ModelRequest(
            operation_ref="persist",
            instructions="test",
            input_json="{}",
            prompt_version="formation-v0.6",
            output_schema_version="test",
            max_output_tokens=32,
        )
        with pytest.raises(EvaluationUnavailable, match="Provider failure"):
            await guard.generate(request, FormationResponse)
        assert json.loads(path.read_text())["calls"][0]["status"] == "INCOMPLETE"
        with pytest.raises(EvaluationUnavailable):
            await guard.generate(request, FormationResponse)
        assert inner.calls == 1

    asyncio.run(exercise())


def test_byte_token_and_role_limits_stop_before_provider():
    class ForbiddenModel:
        async def generate(self, request, output_type):
            raise AssertionError("Must stop before provider")

    async def exercise():
        guard = QuotaGuard(ForbiddenModel())
        request = ModelRequest(
            operation_ref="limit",
            instructions="test",
            input_json="{}",
            prompt_version="formation-v0.6",
            output_schema_version="test",
            max_output_tokens=32,
        )
        for value, output_type in (
            (
                request.model_copy(update={"instructions": "x" * MAX_REQUEST_BYTES}),
                FormationResponse,
            ),
            (request.model_copy(update={"max_output_tokens": 4097}), FormationResponse),
            (request, WorkingIntent),
        ):
            with pytest.raises(EvaluationUnavailable):
                await guard.generate(value, output_type)
        assert guard.calls == []

    asyncio.run(exercise())


def test_financial_reservation_ceiling_stops_before_provider():
    class ForbiddenModel:
        async def generate(self, request, output_type):
            raise AssertionError("Budget must be checked before sending")

    async def exercise():
        guard = QuotaGuard(
            ForbiddenModel(),
            ledger={
                "calls": [{"case_id": "previous", "reserved_micro_usd": 350_000} for _ in range(6)]
            },
        )
        request = ModelRequest(
            operation_ref="budget",
            instructions="test",
            input_json="{}",
            prompt_version="formation-v0.6",
            output_schema_version="test",
            max_output_tokens=32,
        )
        with pytest.raises(EvaluationUnavailable, match="USD 2.00"):
            await guard.generate(request, FormationResponse)
        assert len(guard.calls) == 6

    asyncio.run(exercise())


def test_resume_preserves_budget_and_pending_review_opens_no_provider(tmp_path, monkeypatch):
    opened = []

    @asynccontextmanager
    async def fixture_provider(settings, *, standard_pricing=False):
        assert standard_pricing
        opened.append(settings.model)
        yield object()

    async def fixture_capture(case, scenarios, model, settings):
        return {"case": case, "model_calls": [], "agent_step": {"fixture": True}}

    monkeypatch.setattr(
        "scripts.run_semantic_cleanliness.git_state", lambda: ("fixture-head", False)
    )
    monkeypatch.setattr("scripts.run_semantic_cleanliness.configured_model", fixture_provider)
    monkeypatch.setattr("scripts.run_semantic_cleanliness.capture", fixture_capture)
    monkeypatch.setattr("scripts.run_semantic_cleanliness.APPROVED_OUTPUT", tmp_path)
    monkeypatch.setattr("scripts.run_semantic_cleanliness.CAPTURED_SUMMARY", tmp_path / "absent")
    args = SimpleNamespace(output=tmp_path, max_provider_calls=7)
    asyncio.run(run(args))
    with pytest.raises(EvaluationUnavailable, match="requires manual review"):
        asyncio.run(run(args))
    assert opened == ["gpt-6-sol"]
    with pytest.raises(ValueError, match="budget changed"):
        asyncio.run(run(SimpleNamespace(output=tmp_path, max_provider_calls=6)))
    assert opened == ["gpt-6-sol"]


def test_captured_final_evidence_forbids_further_execution(tmp_path):
    with pytest.raises(EvaluationUnavailable, match="already captured"):
        asyncio.run(run(SimpleNamespace(output=tmp_path, max_provider_calls=7)))


@pytest.mark.parametrize(
    "flag",
    [
        "--baseline",
        "--reuse",
        "--concurrency",
        "--grader-concurrency",
        "--model",
    ],
)
def test_old_broad_execution_options_are_removed(monkeypatch, flag):
    monkeypatch.setattr("sys.argv", ["semantic-cleanliness", flag, "anything"])
    with pytest.raises(SystemExit):
        main()


def test_frozen_supplement_has_distinct_partition_coverage():
    dev = load_corpus(CORPUS)
    val = load_corpus(CORPUS, Partition.VALIDATION)
    assert len(dev) == len(val) == 6
    assert {s.interaction_type for s in dev} == {s.interaction_type for s in val}
    assert not {s.scenario_id for s in dev}.intersection(s.scenario_id for s in val)
    assert all(s.partition == Partition.DEVELOPMENT for s in dev)
    assert all(s.partition == Partition.VALIDATION for s in val)
    assert all(s.prior_conversation and s.acceptable_outcomes for s in dev + val)


def test_review_probe_mutates_only_value_representation_and_remains_schema_valid():
    fields = ("subjects/0", "cadence", "source_requirements/0/meaning", "lifecycle_basis")
    for field in fields:
        text, clean = seed(field, contaminated=False)
        contaminated_text, contaminated = seed(field)
        assert text == contaminated_text
        WorkingIntent.model_validate(contaminated)
        parent = contaminated
        clean_parent = clean
        for segment in field.split("/"):
            parent = parent[int(segment)] if isinstance(parent, list) else parent[segment]
            clean_parent = (
                clean_parent[int(segment)]
                if isinstance(clean_parent, list)
                else clean_parent[segment]
            )
        assert parent["text"] != clean_parent["text"]
        assert parent["authority"] == clean_parent["authority"]
        assert parent["evidence_refs"] == clean_parent["evidence_refs"]
        parent["text"] = clean_parent["text"]
        assert contaminated == clean


def test_quota_refusal_stops_subsequent_provider_calls():
    class RefusingModel:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            raise PortError(
                ControlError(category=ErrorCategory.MODEL_UNAVAILABLE, code="provider_http_429")
            )

    async def exercise():
        inner = RefusingModel()
        guard = QuotaGuard(inner)
        request = ModelRequest(
            operation_ref="quota-test",
            instructions="Test only",
            input_json="{}",
            prompt_version="test-v1",
            output_schema_version="test-v1",
            max_output_tokens=32,
        )
        for _ in range(2):
            with pytest.raises(EvaluationUnavailable):
                await guard.generate(request, FormationResponse)
        assert inner.calls == 1
        assert guard.calls[0]["error"]["code"] == "provider_http_429"

    asyncio.run(exercise())


def test_explicit_call_cap_stops_before_another_paid_request():
    class SuccessfulModel:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            return ModelResponse(output={}, provider="fixture", model="fixture", usage=ModelUsage())

    async def exercise():
        inner = SuccessfulModel()
        guard = QuotaGuard(inner, max_calls=1)
        request = ModelRequest(
            operation_ref="budget-test",
            instructions="Test only",
            input_json="{}",
            prompt_version="test-v1",
            output_schema_version="test-v1",
            max_output_tokens=32,
        )
        await guard.generate(request, FormationResponse)
        with pytest.raises(EvaluationUnavailable, match="call cap reached"):
            await guard.generate(request, FormationResponse)
        assert inner.calls == 1

    asyncio.run(exercise())


def test_evaluator_defaults_to_offline_plan(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["semantic-cleanliness"])

    def forbidden_provider(*args, **kwargs):
        raise AssertionError("Offline plan must not open a model provider")

    monkeypatch.setattr("scripts.run_semantic_cleanliness.configured_model", forbidden_provider)
    main()
    assert '"provider_calls": 0' in capsys.readouterr().out
