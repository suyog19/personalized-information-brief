"""Execution attribution differs from the frozen synthetic evidence observation time."""

import json
from datetime import datetime

import pytest

from pib.agents.research.models import ResearchInput
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts import cluster5_missing_information as previous
from scripts import cluster5_missing_information_v02 as study
from tests.presentation_support import run
from tests.unit.test_research_agent import Model


def test_metadata_amendment_preserves_original_freeze_and_all_semantic_financial_criteria():
    old = json.loads(previous.MANIFEST.read_text(encoding="utf-8"))
    current = json.loads(study.MANIFEST.read_text(encoding="utf-8"))
    assert current == {
        **old,
        "version": "cluster5-missing-information-study-v0.2",
        "runner_sha256": study.digest(study.ROOT / "scripts/cluster5_missing_information_v02.py"),
    }
    assert (
        previous.digest(previous.ROOT / "scripts/cluster5_missing_information.py")
        == (old["runner_sha256"])
    )
    assert study.CORPUS == previous.CORPUS


def test_actual_review_is_attributed_to_execution_not_frozen_evidence_time():
    case = study.cases()["unreported-required"]
    context = ResearchInput.model_validate(case["input"])
    candidate = ResearchPublication.model_validate(case["candidate"])
    model = Model({"verdict": "QUALIFY", "summary": "Scripted faithful partial"})
    before = study.utc_now()
    review = run(study.review_candidate(model, context, candidate, "test:current-review"))
    after = study.utc_now()
    assert before <= review.assessed_at <= after
    assert review.assessed_at > context.observed_at
    assert json.loads(model.calls[0][0].input_json)["proposal"] == case["candidate"]
    assert context.observed_at == candidate.outcome.evaluated_at


@pytest.mark.parametrize("failure", [False, True])
def test_provider_receipts_have_actual_utc_attempt_and_completion_or_error_times(
    failure, monkeypatch, tmp_path
):
    monkeypatch.setattr(study, "OUTPUT", tmp_path)

    class Provider:
        last_response_metadata = {
            "model": "gpt-6-sol",
            "service_tier": "default",
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            },
        }

        async def generate(self, request, output_type):
            if failure:
                raise RuntimeError("Synthetic provider transport failure")
            return ModelResponse(
                output={"verdict": "ACCEPT", "summary": "Fixture"},
                provider="fixture",
                model="gpt-6-sol",
                usage=ModelUsage(input_tokens=10, output_tokens=5),
            )

    request = ModelRequest(
        operation_ref="test:actual-time",
        instructions="Fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=1800,
    )
    before = study.utc_now()
    if failure:
        with pytest.raises(RuntimeError):
            run(study.ObservedProvider(Provider()).generate(request, ResearchReviewResponse))
    else:
        run(study.ObservedProvider(Provider()).generate(request, ResearchReviewResponse))
    after = study.utc_now()
    artifact = next(tmp_path.glob("*.json"))
    value = json.loads(artifact.read_text(encoding="utf-8"))
    started = datetime.fromisoformat(value["provider_started_at_utc"])
    completed = datetime.fromisoformat(
        value["failed_at_utc" if failure else "provider_returned_at_utc"]
    )
    assert before <= started <= completed <= after
    assert started.utcoffset().total_seconds() == 0
