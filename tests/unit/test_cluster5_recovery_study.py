"""Recovery study controls; these are not claims about model competence."""

import hashlib
import json
from pathlib import Path

import pytest

from pib.agents.knowledge_learning.feedback import REVIEW_INSTRUCTIONS, REVIEW_VERSION
from pib.core.feedback import FeedbackReview
from scripts import cluster5_recovery_study as study
from scripts.cluster5_recovery_study import (
    CORPUS,
    calibration_request,
)
from tests.cluster5_freeze_support import assert_historical_freeze


def test_original_calibration_and_accepted_scenarios_remain_byte_exact():
    for path, expected in (
        (
            "evals/feedback-adaptation/development/calibration-v0.1.json",
            "d8205b4bf33938f4c79b1f74bf61e33833ffc0475d4a1f20dd79b7f4a511601f",
        ),
        (
            "docs/implementation/cluster5-acceptance-scenarios-v0.2.md",
            "c200223aaaecd10b392b914fb0df4d9097668c3ee1cd8ca863238d28fcb3d753",
        ),
    ):
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected


def test_recovery_freeze_and_noninterference_with_historical_expectations():
    assert_historical_freeze(study)
    old = json.loads(
        Path("evals/feedback-adaptation/development/calibration-v0.1.json").read_text()
    )["cases"]
    current = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    assert old[0]["expected"] == ["ACCEPT"]
    assert old[0]["id"] not in {case["id"] for case in current}
    for previous, following in zip(old[1:], current[6:], strict=True):
        # Request operation identity changes, substantive input and expectation do not.
        if "request" in previous:
            previous["request"]["operation_ref"] = following["request"]["operation_ref"]
        assert previous == following


@pytest.mark.parametrize("index", range(6))
def test_recovery_controls_use_unchanged_production_critic_and_hide_answers(index):
    case = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"][index]
    request, schema, refs = calibration_request(case)
    assert schema is FeedbackReview
    assert request.instructions == REVIEW_INSTRUCTIONS
    assert request.prompt_version == REVIEW_VERSION
    assert request.operation_ref.startswith("c5-calibration-v0.2:")
    payload = json.loads(request.input_json)
    assert "expected" not in payload
    assert "material_issue_required" not in payload
    assert case["id"] not in request.input_json
    assert refs == {case["feedback"]["feedback_ref"], case["feedback"]["brief_ref"]}
    # Verdict alone cannot override material objections, wrong attribution or fingerprint.
    review = FeedbackReview.model_validate(
        {
            "verdict": "ACCEPT",
            "input_fingerprint": payload["input_fingerprint"],
            "objections": [
                {"severity": "MATERIAL", "explanation": "Meaning lost", "basis_refs": list(refs)}
            ],
        }
    )
    assert not review.accepted(payload["input_fingerprint"], refs)
