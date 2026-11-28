"""Brief judge core: control paths only, never real judge quality."""

import json
from typing import Any

import pytest

from pib.judge import core

OBS = [
    {
        "observation_ref": "obs_1",
        "source_url": "https://www.docs.example.org/a",
        "source_title": "A",
        "retrieved_at": "2026-11-22T05:00:00Z",
        "excerpt": "Alpha text." + "x" * 7000,
    },
    {
        "observation_ref": "obs_2",
        "source_url": "https://other.example.net/b",
        "source_title": "B",
        "retrieved_at": "2026-11-22T05:01:00Z",
        "excerpt": "Beta text.",
    },
]


def run_view(*, observations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "final_brief_status": "PUBLISHED",
        "publication": {"disposition": "PUBLISHED", "reason": "fixture"},
        "observations": OBS if observations is None else observations,
        "events": [
            {"kind": "research.search", "data": {"query": "q", "candidate_count": 7}},
            {"kind": "research.inspect", "data": {"status": "OK"}},
            {"kind": "research.inspect", "data": {"status": "DENIED", "reason": "robots"}},
        ],
        "evaluation": {"verdict": "QUALIFY"},
        "briefing": {"findings": [{"finding_ref": "p1", "citation_observation_refs": ["obs_1"]}]},
    }


def brief(findings: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "published_at": "2026-11-22T05:10:00Z",
        "content": {
            "title": "T",
            "findings": [
                {"finding_ref": "f1", "text": "A.", "citation_observation_refs": ["obs_1"]},
                {
                    "finding_ref": "f2",
                    "text": "B.",
                    "citation_observation_refs": ["obs_1", "obs_2"],
                },
            ]
            if findings is None
            else findings,
        },
    }


def assessment(case: dict[str, Any], **changes: Any) -> core.JudgeAssessment:
    counts = core.metrics(case)
    dims = {}
    for name in core.DIMENSIONS:
        zero = core.NA_WHEN_ZERO.get(name)
        na = zero is not None and counts[zero] == 0
        dims[name] = {
            "score": "N/A" if na else "5",
            "defect": "",
            "evidence": [],
            "failure_source": "NONE",
        }
    value = {
        "rubric_version": core.RUBRIC_VERSION,
        "findings": [
            {
                "finding_ref": f["finding_ref"],
                "grounding": "SUPPORTED",
                "citations_appropriate": True,
                "note": "",
            }
            for f in core.findings_of(case)
        ],
        "dimensions": dims,
        "withholding_assessment": "NOT_APPLICABLE" if case["brief"] else "JUSTIFIED",
        "overall_failure_source": "NONE",
        "reference_comparison": {"reference_only_points": [], "brief_only_points": []},
        "summary": "Fixture.",
    } | changes
    return core.JudgeAssessment.model_validate(value)


def test_rubric_is_digest_locked_and_matches_the_offline_tool_copy() -> None:
    definition = core.rubric()
    assert definition["version"] == core.RUBRIC_VERSION
    assert "Rubric brief-judge-v0.2-20261122" in core.instructions()
    with open("scripts/brief_judge_evaluation/rubric-v0.2.json", encoding="utf-8") as stream:
        assert json.load(stream) == definition


def _resolve(schema: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in node:
        return _resolve(schema, schema["$defs"][node["$ref"].split("/")[-1]])
    return node


def test_answer_contract_mirrors_the_rubric_schema() -> None:
    expected = core.rubric()["schema"]
    actual = core.JudgeAssessment.model_json_schema()

    def same(e: dict[str, Any], a: dict[str, Any]) -> None:
        a = _resolve(actual, a)
        if "enum" in e:
            assert a.get("enum", [a.get("const")]) == e["enum"]
        if e.get("type") == "object":
            assert set(a["properties"]) == set(e["properties"])
            assert set(a["required"]) == set(e["required"])
            assert a.get("additionalProperties") is False
            for key, child in e["properties"].items():
                same(child, a["properties"][key])
        if e.get("type") == "array":
            same(e["items"], a["items"])

    same(expected, actual)


def test_case_uses_retained_evidence_and_excludes_pipeline_verdicts() -> None:
    case = core.build_case({"goal": {"text": "g"}}, run_view(), brief())
    assert "evaluation" not in json.dumps(case)
    assert len(case["sources_read"][0]["excerpt"]) == core.MAX_EXCERPT_CHARACTERS
    assert case["proposed_findings"] == []
    assert core.metrics(case) | {"max_findings_share_one_source": None} == {
        "published": True,
        "findings": 2,
        "uncited_findings": 0,
        "unresolved_citations": [],
        "pages_read": 2,
        "distinct_urls": 2,
        "distinct_domains": 2,
        "sources_cited": 2,
        "pages_read_not_cited": 0,
        "max_findings_share_one_source": None,
        "searches": 1,
        "candidates_returned": 7,
        "page_read_attempts": 2,
        "page_read_attempts_failed": 1,
    }
    withheld = core.build_case(None, run_view(), None)
    assert withheld["brief"] is None and withheld["proposed_findings"][0]["finding_ref"] == "p1"
    assert core.judge_input(case)["reference_answer"] is None


def test_valid_assessment_passes_and_rules_reject_inconsistent_scores() -> None:
    case = core.build_case(None, run_view(), brief())
    assert core.assessment_errors(assessment(case), case) == []
    low = assessment(case)
    low.dimensions.intent_coverage.score = "2"
    assert any("needs a defect" in e for e in core.assessment_errors(low, case))
    na = assessment(case)
    na.dimensions.recency_fit.score = "N/A"
    assert any("recency_fit" in e for e in core.assessment_errors(na, case))
    missing = assessment(case, findings=[])
    assert any("exactly once" in e for e in core.assessment_errors(missing, case))
    compared = assessment(
        case, reference_comparison={"reference_only_points": ["x"], "brief_only_points": []}
    )
    assert any("reference_comparison" in e for e in core.assessment_errors(compared, case))


def test_empty_brief_requires_na_for_unjudgeable_dimensions() -> None:
    empty = core.build_case(None, run_view(observations=[]), brief(findings=[]))
    assert core.assessment_errors(assessment(empty), empty) == []
    scored = assessment(empty)
    scored.dimensions.citation_correctness.score = "1"
    assert any("N/A is required" in e for e in core.assessment_errors(scored, empty))


def test_unknown_score_value_is_rejected_by_the_contract() -> None:
    case = core.build_case(None, run_view(), brief())
    value = assessment(case).model_dump()
    value["dimensions"]["clarity_structure"]["score"] = "6"
    with pytest.raises(ValueError):
        core.JudgeAssessment.model_validate(value)
