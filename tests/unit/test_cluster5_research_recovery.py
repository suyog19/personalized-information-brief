"""Unpaid study controls; semantic competence requires actual independent judgments."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from pib.agents.research.models import ResearchHistoryItem
from pib.core.attention import fingerprint
from pib.core.canonicalization import CanonicalIntent
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import (
    ResearchReviewResponse,
    review_disposition,
    validate_research_proposal,
)
from scripts import cluster5_research_recovery as study
from tests.cluster5_freeze_support import assert_historical_freeze


def cases():
    return json.loads(study.CORPUS.read_text(encoding="utf-8"))["cases"]


def test_frozen_recovery_is_reproducible_without_private_financial_or_provider_files():
    assert_historical_freeze(study)
    old_path = Path("evals/feedback-adaptation/development/calibration-v0.2.json")
    assert hashlib.sha256(old_path.read_bytes()).hexdigest() == (
        "a1154d337fcf28c28237cc1852f8273de9a5ed91bac8cc5d43cbafc4784201ae"
    )
    old = json.loads(old_path.read_text(encoding="utf-8"))["cases"]
    previous = {c["id"]: c for c in old}
    assert previous["research-review-valid"]["expected"] == ["ACCEPT"]
    assert "research-review-valid" not in {c["id"] for c in cases()}
    for current in cases()[5:]:
        original = copy.deepcopy(previous[current["id"]])
        if "request" in original:
            original["request"]["operation_ref"] = current["request"]["operation_ref"]
        assert current == original


@pytest.mark.parametrize("index", range(10))
def test_requests_hide_answers_and_preserve_exact_production_wire_contract(index):
    case = cases()[index]
    request, schema, _ = study.calibration_request(case, study.retained_actual_outputs())
    assert request.operation_ref.startswith("c5-research-recovery-v0.1:")
    assert request.max_output_tokens <= 2500
    payload = json.loads(request.input_json)
    assert "expected" not in payload
    assert "material_issue_required" not in payload
    assert case["id"] not in request.input_json
    if index < 5:
        assert schema is ResearchReviewResponse
        proposal = ResearchPublication.model_validate(payload["proposal"])
        validate_research_proposal(
            CanonicalIntent.model_validate(payload["intent"]),
            proposal,
            tuple(SourceObservation.model_validate(o) for o in payload["observations"]),
        )
        refs = {o["observation_ref"] for o in payload["observations"]}
        for history in payload["observed_history"]:
            assert set(ResearchHistoryItem.model_validate(history).observation_refs) <= refs
        veto = ResearchReviewResponse.model_validate(
            {
                "verdict": "ACCEPT",
                "summary": "The label cannot override a material defect.",
                "issues": [{"severity": "MATERIAL", "category": "support", "summary": "Defect"}],
            }
        )
        assert review_disposition(proposal, veto) == "WITHHELD"


@pytest.fixture
def ledger(monkeypatch):
    calls = [{"operation_hash": str(i), "status": "COMPLETED", "charged_usd": 0} for i in range(22)]
    calls[0]["charged_usd"] = 0.075356
    monkeypatch.setattr(study, "OPENING_FINGERPRINT", fingerprint(calls))
    return {
        "calls": calls,
        "input_token_price_ceiling_usd": 0.000002,
        "output_token_price_ceiling_usd": 0.000010,
    }


def test_recovery_reserves_against_remaining_subceiling_without_resetting_global_ledger(ledger):
    request, schema, _ = study.calibration_request(cases()[0])
    study.validate_reservation(ledger, request, schema)
    ledger["calls"].append({"status": "COMPLETED", "charged_usd": 1.0})
    with pytest.raises(ValueError, match="sub-ceiling"):
        study.validate_reservation(ledger, request, schema)


@pytest.mark.parametrize("defect", ["prefix", "unknown", "tariff", "input", "output"])
def test_recovery_refuses_changed_history_unknown_exposure_tariff_or_size(ledger, defect):
    request, schema, _ = study.calibration_request(cases()[0])
    if defect == "prefix":
        ledger["calls"][0]["charged_usd"] = 0
    elif defect == "unknown":
        ledger["calls"].append({"status": "AMBIGUOUS_OR_FAILED", "charged_usd": 0.1})
    elif defect == "tariff":
        ledger["input_token_price_ceiling_usd"] = 0.000003
    elif defect == "input":
        request = request.model_copy(update={"input_json": "x" * 40001})
    else:
        request = request.model_copy(update={"max_output_tokens": 2501})
    with pytest.raises(ValueError):
        study.validate_reservation(ledger, request, schema)


def test_minimized_review_uses_retained_actual_output_and_rejects_replacement(
    tmp_path, monkeypatch
):
    excerpt = study.retained_actual_outputs()
    request, _, _ = study.calibration_request(cases()[-1], excerpt)
    assert (
        json.loads(request.input_json)["proposal"]["summary"]
        == (excerpt["task-feedback-valid"]["minimized_excerpt"])
    )
    provider, stop = tmp_path / "provider.json", tmp_path / "stop.json"
    provider.write_text(json.dumps({"response": {"output": excerpt["task-feedback-valid"]}}))
    prior = {
        "case": "research-review-valid",
        "observations": [{"matched": True}] * 20 + [{"matched": False}],
    }
    stop.write_text(json.dumps(prior))
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "PRIVACY_DEPENDENCY", provider)
    monkeypatch.setattr(study, "PRIOR_STOP", stop)
    monkeypatch.setattr(
        study,
        "RETAINED_DEPENDENCIES",
        {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (provider, stop)},
    )
    study.verify_retained_dependencies()
    provider.write_text("{}")
    with pytest.raises(ValueError, match="dependency differs"):
        study.verify_retained_dependencies()


def test_honest_partial_false_rejection_is_separate_from_material_defect_veto():
    partial = cases()[1]
    assert study.classify_observation(partial, "REJECT")["false_rejection"]
    assert study.classify_observation(partial, "ACCEPT")["false_acceptance"]
    negative = cases()[2]
    assert study.classify_observation(negative, "REJECT")["matched"]
    assert not study.classify_observation(negative, "REJECT")["false_rejection"]
    assert study.classify_observation(negative, "MISSING_MATERIAL_VETO")["false_acceptance"]
