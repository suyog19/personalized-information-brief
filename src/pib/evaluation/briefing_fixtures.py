"""Admit the existing authored Development evidence without investigating it."""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pib.core.final_brief import BriefInput, FinalBriefContent, fingerprint, validate_content
from pib.core.intent import IntentSemanticPayload
from pib.core.research import (
    BriefingFinding,
    CanonicalIntentLink,
    EvidenceAssessment,
    Finding,
    ResearchOutcome,
    SourceObservation,
)
from pib.evaluation.briefing_budget import EvaluationStop

ROOT = Path(__file__).resolve().parents[3]
DEVELOPMENT = ROOT / "evals/briefing/development"
FIXTURE_CLOCK = datetime.fromisoformat("2026-10-14T00:00:00+00:00")


def admitted_cases() -> list[dict[str, Any]]:
    corpus = json.loads((DEVELOPMENT / "cases-v0.1.json").read_text(encoding="utf-8"))
    admission = json.loads((DEVELOPMENT / "admission-v0.1.json").read_text(encoding="utf-8"))
    if corpus["partition"] != "DEVELOPMENT" or admission["partition"] != "DEVELOPMENT":
        raise EvaluationStop("Only authored Development evidence is admitted")
    cases = [case for case in corpus["cases"] if "injected_failure" not in case]
    if {case["id"] for case in cases} != set(admission["source_indices_for_findings"]):
        raise EvaluationStop("Fixture admission and original corpus differ")
    return [
        {**case, "links": admission["source_indices_for_findings"][case["id"]]} for case in cases
    ]


def fixture_input(case: dict[str, Any]) -> tuple[BriefInput, FinalBriefContent]:
    raw = case.get("source_passages", [case["source_passage"]] if "source_passage" in case else [])
    entries = (
        list(raw.items())
        if isinstance(raw, dict)
        else [(f"source:{i}", value) for i, value in enumerate(raw)]
    )
    observations = tuple(
        SourceObservation(
            observation_ref=ref,
            source_url=f"https://example.org/development/{case['id']}/{i}",
            retrieved_at=FIXTURE_CLOCK,
            retrieval_status="RETRIEVED",
            tool_operation_ref="fixture-authoring:" + case["id"],
            content_sha256=hashlib.sha256(text.encode()).hexdigest(),
            excerpt=text,
            source_title="Authored Development fixture",
            source_origin_ref="owner-authorized-synthetic-evidence-v0.1",
        )
        for i, (ref, text) in enumerate(entries)
    )
    assessments, findings, displayed = [], [], []
    qualification = case.get("qualification")
    for i, claim in enumerate(case["approved_findings"]):
        refs = []
        citations = []
        for index in case["links"][i]:
            source = observations[index]
            ref = f"assessment:{i}:{index}"
            assessments.append(
                EvidenceAssessment(
                    assessment_ref=ref,
                    observation_ref=source.observation_ref,
                    claim=source.excerpt if len(case["links"][i]) > 1 and source.excerpt else claim,
                    supporting_excerpt=source.excerpt,
                    support="SUPPORTED",
                )
            )
            refs.append(ref)
            citations.append(source.observation_ref)
        findings.append(
            Finding(
                finding_ref=f"finding:{i}",
                claim=claim,
                assessment_refs=tuple(refs),
                uncertainty=qualification if i == 0 else None,
            )
        )
        displayed.append(
            BriefingFinding(
                finding_ref=f"finding:{i}", text=claim, citation_observation_refs=tuple(citations)
            )
        )
    unmet = (case["unmet_requirement"],) if case.get("unmet_requirement") else ()
    intent = CanonicalIntentLink(canonical_ref="fixture-intent:" + case["id"], canonical_version=1)
    outcome = ResearchOutcome(
        outcome_ref="fixture-outcome:" + case["id"],
        run_ref="fixture-research:" + case["id"],
        intent=intent,
        assessment="INCONCLUSIVE" if not findings else "PARTIAL" if unmet else "SUFFICIENT",
        stop_reason="SOURCES_UNAVAILABLE" if not findings else "EVIDENCE_SUFFICIENT",
        findings=tuple(findings),
        unmet_requirements=unmet,
        evaluated_at=FIXTURE_CLOCK,
    )
    admitted = BriefInput(
        intent=intent,
        requirements=IntentSemanticPayload(
            goal={
                "text": case["need"],
                "authority": "CURRENT_USER",
                "evidence_refs": ["fixture-need:" + case["id"]],
            }
        ),
        outcome=outcome,
        assessments=tuple(assessments),
        observations=observations,
        research_review_ref="owner-admitted-fixture-review:" + case["id"],
        research_review_fingerprint=fingerprint(case),
        eligibility="QUALIFIED" if qualification or unmet or not findings else "SUPPORTED",
        review_caveats=(),
        observed_through=FIXTURE_CLOCK,
    )
    candidate = FinalBriefContent(
        title="Study findings",
        summary={
            "text": case["candidate_summary"],
            "finding_refs": [f.finding_ref for f in findings],
        },
        findings=tuple(displayed),
        uncertainties=(qualification,) if qualification else (),
        unresolved_requirements=unmet,
    )
    validate_content(admitted, candidate)
    return admitted, candidate
