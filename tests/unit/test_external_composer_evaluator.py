"""Offline transport and preservation checks, never real semantic evaluation."""

import copy
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from pib.core.brief_qualifications import catalog
from pib.core.final_brief import QualifiedBriefContent
from scripts.brief_composer_evaluation import evaluate as tool
from tests.unit.test_final_brief import fixture


def pair():
    research, content = fixture()
    request = {
        "input": json.dumps(
            {
                "approved_research": research.model_dump(mode="json"),
                "qualification_catalog": [q.model_dump(mode="json") for q in catalog(research)],
                "unresolved_requirements": list(content.unresolved_requirements),
            }
        ),
        "text": {"format": {"schema": QualifiedBriefContent.model_json_schema()}},
    }
    return request, QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
        mode="json"
    )


def prices():
    return {
        "model": tool.MODEL,
        "as_of": "2026-11-17",
        "source_url": "https://example.org/test",
        "input_per_million": "2",
        "cached_input_per_million": "0.2",
        "output_per_million": "10",
    }


def assessment():
    definition = tool.rubric()
    return {
        "input_quality_context": {
            k: []
            for k in [
                "supported_answer",
                "unanswered_requests",
                "available_reader_context",
                "binding_obligations",
            ]
        },
        "upstream_gaps": [],
        "reader_utility": {
            m: {
                "score": 5,
                "reason": "Synthetic transport fixture, not a quality claim.",
                "evidence_refs": ["draft"],
                "deductions": [],
            }
            for m in definition["metrics"]
        },
        "integrity": {
            g: {"result": "UNASSESSABLE", "reason": "Fixture only.", "evidence_refs": []}
            for g in definition["gates"]
        },
        "material_objections": [],
        "most_important_improvements": [],
        "evaluator_uncertainties": [],
    }


def test_request_preserves_evidence_draft_and_latest_frozen_evaluator():
    request, draft = pair()
    originals = copy.deepcopy((request, draft))
    payload = tool.build_request(request, draft, [])
    data = json.loads(payload["input"])
    assert (request, draft) == originals
    assert data["accepted_input"] == json.loads(request["input"])
    assert data["draft"] == draft
    assert "known_test_persona" not in data["reader_context"]
    assert data["current_product_publication_authorization"] == "NOT_EXERCISED"
    assert data["structural_check"]["schema_valid"]
    assert payload["instructions"] == tool.rubric()["judge_instructions"]
    assert payload["text"]["format"]["schema"] == tool.rubric()["schema"]
    assert payload["max_output_tokens"] == 6144


def test_deduction_validation_never_repairs_scores():
    value = assessment()
    assert not tool.assessment_errors(value)
    value["reader_utility"]["economy"]["score"] = 3
    before = copy.deepcopy(value)
    assert tool.assessment_errors(value)
    assert value == before


def test_default_cli_is_offline_and_keeps_artifacts_outside_git(tmp_path, monkeypatch):
    request, draft = pair()
    (tmp_path / "source.json").write_text(json.dumps(request), encoding="utf-8")
    (tmp_path / "brief.json").write_text(json.dumps(draft), encoding="utf-8")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    result = subprocess.run(
        [
            sys.executable,
            str(Path(tool.__file__)),
            "--composer-request",
            str(tmp_path / "source.json"),
            "--brief",
            str(tmp_path / "brief.json"),
            "--output-dir",
            str(tmp_path / "private"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout)["mode"] == "prepared_without_provider_call"
    assert not (tmp_path / "private/admission.json").exists()
    with pytest.raises(ValueError, match="outside Git"):
        tool.private_directory(Path(__file__).resolve().parents[2] / "local-dev-private/eval")


def test_remote_schema_is_rejected_before_any_offline_resolution():
    request, draft = pair()
    request["text"]["format"]["schema"] = {"$ref": "https://example.org/schema"}
    with pytest.raises(ValueError, match="external schema"):
        tool.build_request(request, draft, [])


def test_insufficient_budget_or_missing_approval_cannot_dispatch(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-credential")
    request, draft = pair()
    payload = tool.build_request(request, draft, [])
    with pytest.raises(ValueError, match="ceiling"):
        tool.execute(tmp_path, payload, prices(), Decimal("0.00001"), "test-only")
    with pytest.raises(ValueError, match="approval"):
        tool.execute(tmp_path, payload, prices(), Decimal("1"), "")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("mode", ["success", "incomplete", "network", "invalid"])
def test_receipts_unknown_exposure_and_no_retries(tmp_path, monkeypatch, mode):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-credential")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    request, draft = pair()
    payload = tool.build_request(request, draft, [])
    calls = []

    def respond(request):
        calls.append(request)
        if mode == "network":
            raise httpx.ReadTimeout("synthetic timeout")
        value = assessment()
        if mode == "invalid":
            value["reader_utility"]["economy"]["score"] = 3
        return httpx.Response(
            200,
            json={
                "status": "incomplete" if mode == "incomplete" else "completed",
                "model": tool.MODEL,
                "id": "synthetic-response",
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 100,
                    "input_tokens_details": {"cached_tokens": 200},
                },
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": json.dumps(value)}],
                    }
                ],
            },
        )

    if mode == "success":
        tool.execute(
            tmp_path,
            payload,
            prices(),
            Decimal("1"),
            "unpaid-fixture",
            transport=httpx.MockTransport(respond),
        )
    else:
        with pytest.raises((ValueError, httpx.ReadTimeout)):
            tool.execute(
                tmp_path,
                payload,
                prices(),
                Decimal("1"),
                "unpaid-fixture",
                transport=httpx.MockTransport(respond),
            )
    admission = tool.read(tmp_path / "admission.json")
    assert admission["max_calls"] == 1 and admission["retries"] == 0
    if mode == "network":
        assert not (tmp_path / "receipt.json").exists()
        assert Decimal(admission["reserved_usd"]) > 0
    else:
        receipt = tool.read(tmp_path / "receipt.json")
        assert Decimal(receipt["estimated_cost_usd"]) == Decimal("0.00264")
    if mode == "invalid":
        assert (
            tool.read(tmp_path / "invalid-assessment.json")["reader_utility"]["economy"]["score"]
            == 3
        )
        assert not (tmp_path / "assessment.json").exists()
    with pytest.raises(ValueError, match="prior admission"):
        tool.execute(
            tmp_path,
            payload,
            prices(),
            Decimal("1"),
            "unpaid-fixture",
            transport=httpx.MockTransport(respond),
        )
    assert len(calls) == 1
    assert "synthetic-test-credential" not in "".join(p.read_text() for p in tmp_path.iterdir())
