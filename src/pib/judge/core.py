"""Brief judge core: rubric, judge input, answer contract and deterministic rules.

Provider-neutral and side-effect free. The same digest-locked rubric v0.2 is used by
the offline tool in `scripts/brief_judge_evaluation/`. The judge is evaluation only:
it reads a finished brief and its retained evidence and never changes either.
"""

import hashlib
import json
from functools import cache
from importlib.resources import files
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict

RUBRIC_FILE = "rubric-v0.2.json"
RUBRIC_VERSION = "brief-judge-v0.2-20261122"
INSTRUCTIONS_SHA256 = "ecbf9a550753d1756dc01075d91c5394a5c9e63b96f7c4d5aec1643bff8e43d1"
DIMENSIONS_SHA256 = "4ec6df94d8ecb876a2f55c49f1bcf57ed08bc1f6238cb2f1270ef5a0db9dbcec"
SCHEMA_SHA256 = "9ec27f9a1ac11037d7ccc34abc5f9fa2243d8dda7fa82823aea0f309775e4d33"
JUDGE_PROMPT_VERSION = "brief-judge-prompt-v0.2"
JUDGE_SCHEMA_VERSION = "brief-judge-assessment-v0.2"
NOT_APPLICABLE = "N/A"
# Dimension -> metric that must be zero for N/A; N/A is then required.
NA_WHEN_ZERO = {
    "factual_grounding": "findings",
    "citation_correctness": "findings",
    "recency_fit": "pages_read",
}
DIMENSIONS = (
    "factual_grounding",
    "citation_correctness",
    "source_sufficiency",
    "intent_coverage",
    "uncertainty_honesty",
    "recency_fit",
    "clarity_structure",
    "overall_usefulness",
)
MAX_EXCERPT_CHARACTERS = 6000

Score = Literal["1", "2", "3", "4", "5", "N/A"]
FailureSource = Literal["RETRIEVAL", "SYNTHESIS", "WRITING", "NONE"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DimensionAssessment(_Strict):
    score: Score
    defect: str
    evidence: list[str]
    failure_source: FailureSource


class DimensionScores(_Strict):
    factual_grounding: DimensionAssessment
    citation_correctness: DimensionAssessment
    source_sufficiency: DimensionAssessment
    intent_coverage: DimensionAssessment
    uncertainty_honesty: DimensionAssessment
    recency_fit: DimensionAssessment
    clarity_structure: DimensionAssessment
    overall_usefulness: DimensionAssessment


class FindingVerdict(_Strict):
    finding_ref: str
    grounding: Literal["SUPPORTED", "OVERSTATED", "UNSUPPORTED", "NOT_CHECKABLE"]
    citations_appropriate: bool
    note: str


class ReferenceComparison(_Strict):
    reference_only_points: list[str]
    brief_only_points: list[str]


class JudgeAssessment(_Strict):
    """Mirrors the rubric v0.2 output schema exactly (checked by a unit test)."""

    rubric_version: Literal["brief-judge-v0.2-20261122"]
    findings: list[FindingVerdict]
    dimensions: DimensionScores
    withholding_assessment: Literal["JUSTIFIED", "UNJUSTIFIED", "NOT_APPLICABLE"]
    overall_failure_source: FailureSource
    reference_comparison: ReferenceComparison
    summary: str


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


@cache
def rubric() -> dict[str, Any]:
    """The digest-locked rubric; any edit needs a new file and version."""
    value: dict[str, Any] = json.loads(
        files("pib.judge").joinpath(RUBRIC_FILE).read_text(encoding="utf-8")
    )
    pins = (
        (value["judge_instructions"].encode(), "judge_instructions_sha256", INSTRUCTIONS_SHA256),
        (_canonical(value["dimensions"]), "dimensions_sha256", DIMENSIONS_SHA256),
        (_canonical(value["schema"]), "schema_sha256", SCHEMA_SHA256),
    )
    for data, field, pinned in pins:
        if _digest(data) != value[field] or value[field] != pinned:
            raise ValueError(f"brief judge rubric {field} changed without a new version")
    if value["version"] != RUBRIC_VERSION:
        raise ValueError("brief judge rubric version mismatch")
    return value


def instructions() -> str:
    definition = rubric()
    anchors = json.dumps(definition["dimensions"], ensure_ascii=False, indent=1)
    return (
        str(definition["judge_instructions"])
        + f"\n\nRubric {definition['version']} - dimensions and score anchors:\n"
        + anchors
    )


def _domain(url: str | None) -> str | None:
    host = urlsplit(url or "").hostname
    return host.removeprefix("www.") if host else None


def build_case(
    intent: dict[str, Any] | None, run: dict[str, Any], brief: dict[str, Any] | None
) -> dict[str, Any]:
    """Judge case from an owner's research view (diagnostic, retained excerpts) and brief.

    `run` is the research read projection; `brief` is the published brief record or
    None when nothing was published. PIB's own review verdicts are deliberately left
    out so the judge is not anchored on them.
    """
    events = [e for e in run.get("events") or () if isinstance(e, dict)]
    content = (brief or {}).get("content") if brief else None
    briefing = run.get("briefing") or {}
    publication = run.get("publication") or {}
    return {
        "accepted_intent": intent,
        "publication": {
            "final_brief_status": run.get("final_brief_status"),
            "disposition": publication.get("disposition"),
            "reason": publication.get("reason"),
            "published_at": (brief or {}).get("published_at"),
        },
        "brief": content,
        "proposed_findings": [] if content else list(briefing.get("findings") or ()),
        "sources_read": [
            {
                "observation_ref": o.get("observation_ref"),
                "source_url": o.get("source_url"),
                "source_title": o.get("source_title"),
                "retrieved_at": o.get("retrieved_at"),
                "excerpt": str(o.get("excerpt") or "")[:MAX_EXCERPT_CHARACTERS],
            }
            for o in run.get("observations") or ()
        ],
        "retrieval_record": {
            "searches": [
                {
                    "query": (e.get("data") or {}).get("query"),
                    "candidate_count": (e.get("data") or {}).get("candidate_count"),
                }
                for e in events
                if e.get("kind") == "research.search"
            ],
            "page_read_attempts": [
                {
                    "status": (e.get("data") or {}).get("status"),
                    "reason": (e.get("data") or {}).get("reason"),
                }
                for e in events
                if e.get("kind") == "research.inspect"
            ],
        },
    }


def findings_of(case: dict[str, Any]) -> list[dict[str, Any]]:
    return list((case["brief"] or {}).get("findings") or case["proposed_findings"])


def metrics(case: dict[str, Any]) -> dict[str, Any]:
    """Deterministic counts from the retained record; no semantic judgment."""
    findings = findings_of(case)
    sources = {s["observation_ref"]: s for s in case["sources_read"] if s.get("observation_ref")}
    cited = [list(f.get("citation_observation_refs") or ()) for f in findings]
    all_cited = {ref for refs in cited for ref in refs}
    per_source = {ref: sum(ref in refs for refs in cited) for ref in all_cited}
    record = case["retrieval_record"]
    attempts = record["page_read_attempts"]
    return {
        "published": case["brief"] is not None,
        "findings": len(findings),
        "uncited_findings": sum(not refs for refs in cited),
        "unresolved_citations": sorted(all_cited - set(sources)),
        "pages_read": len(sources),
        "distinct_urls": len({s.get("source_url") for s in sources.values()}),
        "distinct_domains": len({_domain(s.get("source_url")) for s in sources.values()} - {None}),
        "sources_cited": len(all_cited & set(sources)),
        "pages_read_not_cited": len(set(sources) - all_cited),
        "max_findings_share_one_source": round(max(per_source.values()) / len(findings), 3)
        if findings and per_source
        else None,
        "searches": len(record["searches"]),
        "candidates_returned": sum(int(s.get("candidate_count") or 0) for s in record["searches"]),
        "page_read_attempts": len(attempts),
        "page_read_attempts_failed": sum(a.get("status") != "OK" for a in attempts),
    }


def judge_input(case: dict[str, Any]) -> dict[str, Any]:
    return case | {"mechanical_metrics": metrics(case), "reference_answer": None}


def assessment_errors(value: JudgeAssessment, case: dict[str, Any]) -> list[str]:
    """Rules the schema cannot express; a violating answer is kept but marked invalid."""
    errors: list[str] = []
    counts = metrics(case)
    for name in DIMENSIONS:
        entry: DimensionAssessment = getattr(value.dimensions, name)
        zero = NA_WHEN_ZERO.get(name)
        must_be_na = zero is not None and counts[zero] == 0
        if must_be_na != (entry.score == NOT_APPLICABLE):
            errors.append(
                f"{name}: N/A is required exactly when {zero} is zero"
                if zero
                else f"{name}: N/A is not allowed"
            )
            continue
        if entry.score == NOT_APPLICABLE:
            if entry.defect.strip() or entry.failure_source != "NONE":
                errors.append(f"{name}: N/A needs an empty defect and failure source NONE")
            continue
        score = int(entry.score)
        if score < 5 and (not entry.defect.strip() or not entry.evidence):
            errors.append(f"{name}: score below 5 needs a defect and evidence")
        if score == 5 and entry.defect.strip():
            errors.append(f"{name}: score 5 conflicts with a recorded defect")
    expected = {f.get("finding_ref") for f in findings_of(case)}
    if {f.finding_ref for f in value.findings} != expected or len(value.findings) != len(expected):
        errors.append("finding verdicts must cover each finding exactly once")
    withheld = case["brief"] is None
    if withheld == (value.withholding_assessment == "NOT_APPLICABLE"):
        errors.append("withholding_assessment does not match the publication outcome")
    comparison = value.reference_comparison
    if comparison.reference_only_points or comparison.brief_only_points:
        errors.append("reference_comparison must be empty without a reference answer")
    return errors
