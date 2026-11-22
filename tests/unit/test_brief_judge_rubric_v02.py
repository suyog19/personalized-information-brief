"""Offline checks for brief-judge rubric v0.2; control-path only, never judge quality."""

import copy
import json
from decimal import Decimal
from pathlib import Path

import pytest

from scripts.brief_judge_evaluation import evaluate as tool
from tests.unit.test_brief_judge_evaluation import (
    PRICING,
    RUN,
    WITHHELD,
    fake_response,
    raw,
    write_cases,
)

V2 = "v0.2"


def empty_raw() -> dict:
    """A published 'cannot answer' brief: no pages read, no findings, failed reads."""
    value = raw()
    view = value["workbench"]["research"]
    view["observations"] = []
    view["events"] = [
        {"kind": "research.search", "data": {"query": "rbi repo", "candidate_count": 7}},
        {
            "kind": "research.inspect",
            "data": {"status": "DENIED", "reason": "Robots policy unavailable; fail closed"},
        },
        {
            "kind": "research.inspect",
            "data": {"status": "UNAVAILABLE", "reason": "Source exceeds acquisition size limit"},
        },
    ]
    for brief in (value["published_brief"], value["workbench"]["brief_history"][0]):
        brief["content"]["findings"] = []
    return value


def assessment(case: dict, **changes: object) -> dict:
    counts = tool.metrics(case)
    findings = (case["brief"] or {}).get("findings") or case["proposed_findings"]
    dimensions = {}
    for name in tool.rubric(V2)["dimensions"]:
        zero = tool.NA_WHEN_ZERO.get(name)
        score = tool.NOT_APPLICABLE if zero and counts[zero] == 0 else "5"
        dimensions[name] = {"score": score, "defect": "", "evidence": [], "failure_source": "NONE"}
    value = {
        "rubric_version": tool.rubric(V2)["version"],
        "findings": [
            {
                "finding_ref": f["finding_ref"],
                "grounding": "SUPPORTED",
                "citations_appropriate": True,
                "note": "",
            }
            for f in findings
        ],
        "dimensions": dimensions,
        "withholding_assessment": "NOT_APPLICABLE" if case["brief"] else "JUSTIFIED",
        "overall_failure_source": "NONE",
        "reference_comparison": {"reference_only_points": [], "brief_only_points": []},
        "summary": "Fixture.",
    }
    value.update(changes)
    return value


def test_v02_is_default_digest_locked_and_v01_still_loads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert tool.DEFAULT_RUBRIC == V2
    definition = tool.rubric()
    assert definition["version"].startswith("brief-judge-v0.2")
    assert tool.rubric("v0.1")["version"].startswith("brief-judge-v0.1")
    score = definition["schema"]["properties"]["dimensions"]["properties"]["recency_fit"]
    assert score["properties"]["score"]["enum"] == ["1", "2", "3", "4", "5", "N/A"]
    with pytest.raises(ValueError, match="rubric must be one of"):
        tool.rubric("v9")
    changed = copy.deepcopy(definition)
    changed["judge_instructions"] += " Edited."
    (tmp_path / tool.RUBRICS[V2]["file"]).write_text(json.dumps(changed))
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="judge_instructions_sha256"):
        tool.rubric(V2)


def test_v02_input_adds_attempts_and_reference_but_v01_input_is_unchanged() -> None:
    case = tool.normalize(empty_raw())
    v1 = tool.judge_input(case, "v0.1")
    assert "reference_answer" not in v1 and "page_read_attempts" not in v1["retrieval_record"]
    v2 = tool.judge_input(case, V2, "Reference text.")
    assert v2["reference_answer"] == "Reference text."
    assert [a["status"] for a in v2["retrieval_record"]["page_read_attempts"]] == [
        "DENIED",
        "UNAVAILABLE",
    ]
    assert v2["mechanical_metrics"]["page_read_attempts_failed"] == 2
    assert tool.judge_input(case, V2)["reference_answer"] is None
    with pytest.raises(ValueError, match="no reference"):
        tool.judge_input(case, "v0.1", "Reference text.")


def test_na_is_required_exactly_when_nothing_to_judge() -> None:
    empty = tool.normalize(empty_raw())
    assert tool.assessment_errors(assessment(empty), empty, V2) == []
    scored = assessment(empty)
    scored["dimensions"]["citation_correctness"].update(
        {"score": "1", "defect": "No citations.", "evidence": ["sources: 0"]}
    )
    assert any("N/A is required" in e for e in tool.assessment_errors(scored, empty, V2))

    full = tool.normalize(raw())
    assert tool.assessment_errors(assessment(full), full, V2) == []
    wrong = assessment(full)
    wrong["dimensions"]["recency_fit"]["score"] = tool.NOT_APPLICABLE
    assert any("recency_fit" in e for e in tool.assessment_errors(wrong, full, V2))
    never = assessment(full)
    never["dimensions"]["intent_coverage"]["score"] = tool.NOT_APPLICABLE
    assert any("not allowed" in e for e in tool.assessment_errors(never, full, V2))


def test_na_needs_empty_defect_and_scores_still_need_evidence() -> None:
    empty = tool.normalize(empty_raw())
    value = assessment(empty)
    value["dimensions"]["recency_fit"]["failure_source"] = "RETRIEVAL"
    assert any("N/A needs" in e for e in tool.assessment_errors(value, empty, V2))
    low = assessment(empty)
    low["dimensions"]["intent_coverage"]["score"] = "1"
    assert any("needs a defect" in e for e in tool.assessment_errors(low, empty, V2))


def test_reference_comparison_must_be_empty_without_reference() -> None:
    case = tool.normalize(raw())
    value = assessment(
        case, reference_comparison={"reference_only_points": ["X"], "brief_only_points": []}
    )
    assert any("reference_comparison" in e for e in tool.assessment_errors(value, case, V2))
    assert tool.assessment_errors(value, case, V2, "Reference text.") == []


def test_references_are_all_or_none(tmp_path: Path) -> None:
    cases = write_cases(tmp_path)
    refs = tmp_path / "refs"
    refs.mkdir()
    (refs / f"{RUN}.md").write_text("Gemini answer.")
    with pytest.raises(ValueError, match=WITHHELD):
        tool.prepare(cases, tmp_path / "out", pricing=PRICING, references=refs)
    (refs / f"{WITHHELD}.md").write_text("Other answer.")
    summary = tool.prepare(cases, tmp_path / "out", pricing=PRICING, references=refs)
    assert summary["reference_answers"] is True and summary["rubric_version"].endswith("1122")
    request = json.loads((tmp_path / "out" / "requests" / f"{RUN}.json").read_text())
    assert "Gemini answer." in request["messages"][0]["content"]


def test_paid_v02_run_with_references_is_labelled_and_validated(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cases = write_cases(tmp_path)
    refs = tmp_path / "refs"
    refs.mkdir()
    for run in (RUN, WITHHELD):
        (refs / f"{run}.md").write_text("Reference.")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture-key")

    def sender(request: dict, key: str) -> object:
        payload = json.loads(request["messages"][0]["content"].split("\n\n", 1)[1])
        case = {
            "brief": payload["brief"],
            "proposed_findings": payload["proposed_findings"],
            "sources_read": payload["sources_read"],
            "retrieval_record": payload["retrieval_record"],
        }
        return fake_response(json.dumps(assessment(case)))

    result = tool.run(
        cases,
        tmp_path / "out",
        PRICING,
        Decimal("5"),
        "approval-fixture",
        sender=sender,
        references=refs,
    )
    assert all(r.get("valid") for r in result["results"]), result
    folders = sorted(p.name for p in (tmp_path / "out" / "judgments").iterdir())
    assert all(name.endswith("-claude-opus-5-5-v0.2-ref-r1") for name in folders)
    admission = json.loads(
        (tmp_path / "out" / "judgments" / folders[0] / "admission.json").read_text()
    )
    assert admission["reference_answer_sha256"] and admission["rubric_version"].startswith(
        "brief-judge-v0.2"
    )
