"""Unpaid study admission and expectation-isolation checks, not semantic evidence."""

import json

from scripts import cluster5_semantic_study as study
from scripts.cluster5_semantic_study import (
    CORPUS,
    MANIFEST,
    calibration_request,
)
from tests.cluster5_freeze_support import assert_historical_freeze


def test_calibration_freeze_covers_executable_requests_and_no_answers_are_sent():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert_historical_freeze(study)
    cases = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    assert len({c["id"] for c in cases}) == 21
    assert len(manifest["rendered_requests"]) == len(cases)
    for case in cases:
        request, _, _ = calibration_request(case)
        payload = json.loads(request.input_json)
        assert "expected" not in payload
        assert "material_issue_required" not in payload
        assert "personalized_variant" not in payload
        assert case["id"] not in request.input_json
        assert request.max_output_tokens <= manifest["max_output_tokens"]


def test_minimized_fidelity_review_consumes_actual_output_without_replacement():
    cases = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    case = next(c for c in cases if c["kind"] == "MINIMIZED_REVIEW")
    changed_excerpt = "A deliberately wrong generalized preference."
    request, _, _ = calibration_request(
        case,
        {
            case["source_case"]: {"minimized_excerpt": changed_excerpt},
        },
    )
    payload = json.loads(request.input_json)
    assert payload["proposal"]["summary"] == changed_excerpt
    assert payload["feedback"]["expression"] != changed_excerpt
    assert "expected" not in payload
