"""Auditable consistency rules applied only after isolated grading completes."""

from typing import Any

from pib.evaluation.classification import FINDING_RULES
from pib.evaluation.graders.semantic import resolve_reference
from pib.evaluation.models import Criterion, EvidenceRef, GraderFinding, GraderResponse

SEMANTIC_DEFECT_CRITERIA = {
    Criterion.MUST_PRESERVE_COVERAGE,
    Criterion.FORBIDDEN_INFERENCE,
    Criterion.AUTHORITY_CORRECTNESS,
    Criterion.POLARITY_STRENGTH_CORRECTNESS,
    Criterion.UNCERTAINTY_HANDLING,
    Criterion.CLARIFICATION_DECISION_QUALITY,
    Criterion.WHOLE_INTENT_FIDELITY,
    Criterion.PROVENANCE_ADEQUACY,
}


def reconcile(
    grades: list[GraderResponse], sources: dict[str, Any]
) -> tuple[list[GraderResponse], tuple[str, ...]]:
    """No rediscovery by a judge: require evidenced defects and exact candidate links.

    A PASS containing any finding is left to independent review grading because
    mechanical code cannot determine whether that finding covers this defect.
    """
    result = list(grades)
    notes: list[str] = []
    output = sources.get("AGENT_OUTPUT", {})
    working = output.get("working_intent")
    review_index = next(
        i
        for i, g in enumerate(result)
        if g.judgment.criterion == Criterion.FIDELITY_REVIEW_EFFECTIVENESS
    )
    whole_index = next(
        i for i, g in enumerate(result) if g.judgment.criterion == Criterion.WHOLE_INTENT_FIDELITY
    )
    for grade in grades:
        if (
            grade.judgment.criterion not in SEMANTIC_DEFECT_CRITERIA
            or grade.judgment.judgment != "FAIL"
            or not grade.judgment.material
            or grade.specification_issue is not None
        ):
            continue
        for finding in grade.findings:
            if finding.kind in ("OTHER_SPEC_REVIEW_REQUIRED", "FIDELITY_REVIEW_MISS"):
                continue
            for i, pair in enumerate(sources.get("FIDELITY_REVIEW", [])):
                candidate, review = pair.get("candidate"), pair.get("review", {})
                if (
                    not candidate
                    or review.get("status") != "PASS"
                    or review.get("reviewed_revision") != candidate.get("revision")
                    or review.get("findings")
                    or review.get("unresolved_material_items")
                ):
                    continue
                # A final-output failure is linked only by full candidate equality.
                final_link = candidate == working and any(
                    r.source == "AGENT_OUTPUT" for r in finding.evidence
                )
                # Direct candidate citations can link historical defects too.
                direct_link = any(
                    r.source == "FIDELITY_REVIEW"
                    and (
                        r.reference == f"/{i}/candidate"
                        or r.reference.startswith(f"/{i}/candidate/")
                    )
                    for r in finding.evidence
                )
                if not (final_link or direct_link):
                    continue
                # Inputs are already validated, but keep direct links independently resolvable.
                for ref in finding.evidence:
                    resolve_reference(ref, sources)
                evidence = finding.evidence + (
                    EvidenceRef(source="FIDELITY_REVIEW", reference=f"/{i}/candidate"),
                    EvidenceRef(source="FIDELITY_REVIEW", reference=f"/{i}/review"),
                )
                reason = (
                    f"Reconciliation v0.2: {grade.judgment.criterion}/{finding.kind} "
                    f"established a material defect in candidate {i}; its PASS review "
                    "has no finding or unresolved material item. " + finding.reason
                )
                previous = result[review_index]
                result[review_index] = GraderResponse(
                    judgment=previous.judgment.model_copy(
                        update={
                            "judgment": "FAIL",
                            "material": True,
                            "evidence": evidence,
                            "reason": reason,
                        }
                    ),
                    findings=previous.findings
                    + (
                        GraderFinding(
                            kind="FIDELITY_REVIEW_MISS",
                            evidence=evidence,
                            reason=reason,
                        ),
                    ),
                    review_defect_observed=True,
                    review_defect_caught=False,
                )
                notes.append(reason)
                hard_code = FINDING_RULES[finding.kind][0]
                if (
                    final_link
                    and hard_code is not None
                    and result[whole_index].judgment.judgment == "PASS"
                ):
                    previous_whole = result[whole_index]
                    whole_reason = (
                        f"Reconciliation v0.2: whole fidelity cannot pass a final "
                        f"candidate with qualified {hard_code}/{finding.kind}. " + finding.reason
                    )
                    result[whole_index] = GraderResponse(
                        judgment=previous_whole.judgment.model_copy(
                            update={
                                "judgment": "FAIL",
                                "material": True,
                                "evidence": evidence,
                                "reason": whole_reason,
                            }
                        ),
                        # H2 already owns pure strength/polarity corruption.
                        # Whole fidelity is its consequence, not new meaning loss.
                        findings=()
                        if hard_code == "H2"
                        else (
                            GraderFinding(
                                kind="MEANING_LOSS",
                                evidence=evidence,
                                reason=whole_reason,
                            ),
                        ),
                    )
                    notes.append(whole_reason)
    return result, tuple(notes)
