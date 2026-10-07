"""Deterministic coverage/seed plumbing; real-model evidence lives under evals."""

import asyncio

import pytest

from pib.agents.intent_formation.models import WorkingIntent
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.evaluation.corpus import Partition, load_corpus
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts.run_semantic_cleanliness import CORPUS, EvaluationUnavailable, QuotaGuard, main, seed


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
    fields = (
        "goal",
        "subjects/0",
        "geography",
        "temporal_scope",
        "lifecycle_basis",
        "cadence",
        "delivery",
        "requirements/0/meaning",
        "requirements/0/condition",
        "source_requirements/0/meaning",
    )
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
                await guard.generate(request, WorkingIntent)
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
        await guard.generate(request, WorkingIntent)
        with pytest.raises(EvaluationUnavailable, match="call cap reached"):
            await guard.generate(request, WorkingIntent)
        assert inner.calls == 1

    asyncio.run(exercise())


def test_evaluator_defaults_to_offline_plan(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["semantic-cleanliness"])

    def forbidden_provider(*args, **kwargs):
        raise AssertionError("Offline plan must not open a model provider")

    monkeypatch.setattr("scripts.run_semantic_cleanliness.configured_model", forbidden_provider)
    main()
    assert '"provider_calls": 0' in capsys.readouterr().out
