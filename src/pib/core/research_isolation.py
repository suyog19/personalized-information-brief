"""Conservative, review-required isolation of invalid supporting passages.

This transformation is not a publication decision. The independent reviewer must
receive the original proposal and all observations as untrusted context and the
caller must bind that context to the resulting review.
"""

from dataclasses import dataclass

from pib.core.canonicalization import CanonicalIntent
from pib.core.research import (
    BriefingFinding,
    ResearchAssessment,
    ResearchPublication,
    SourceObservation,
    StopReason,
    SupportStatus,
    supporting_excerpt_present,
)
from pib.core.research_review import validate_research_proposal

ISOLATION_VERSION = "evidence-isolation-v0.1"
ISOLATION_LIMITATION = (
    "Some source evidence was excluded because its quoted passage could not be "
    "verified. The remaining evidence requires independent review."
)


@dataclass(frozen=True)
class IsolationResult:
    proposal: ResearchPublication
    original_proposal: ResearchPublication
    excluded_assessment_refs: tuple[str, ...]
    excluded_finding_refs: tuple[str, ...]
    version: str = ISOLATION_VERSION


def isolate_invalid_evidence(
    intent: CanonicalIntent,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
) -> IsolationResult:
    """Isolate only invalid supporting quotes; raise when safe closure is uncertain."""
    original = ResearchPublication.model_validate_json(proposal.model_dump_json())
    observations = tuple(
        SourceObservation.model_validate_json(o.model_dump_json()) for o in observations
    )
    if original.world_knowledge is not None:
        raise ValueError("evidence isolation does not accept World updates")
    sources = {o.observation_ref: o for o in observations}
    if len(sources) != len(observations):
        raise ValueError("duplicate source observation")
    assessments = {a.assessment_ref: a for a in original.assessments}
    if len(assessments) != len(original.assessments):
        raise ValueError("duplicate evidence assessment")
    invalid = set()
    structural_assessments = []
    for assessment in original.assessments:
        source = sources.get(assessment.observation_ref)
        if source is None or not set(assessment.competing_observation_refs).issubset(sources):
            raise ValueError("evidence isolation cannot use foreign sources")
        if supporting_excerpt_present(source.excerpt, assessment.supporting_excerpt):
            structural_assessments.append(assessment)
            continue
        if (
            assessment.support != SupportStatus.SUPPORTED
            or assessment.limitations
            or assessment.competing_observation_refs
            or not source.excerpt
        ):
            raise ValueError("evidence isolation cannot safely exclude this assessment")
        invalid.add(assessment.assessment_ref)
        # Used only to validate unrelated structural invariants, never returned.
        character = next(char for char in source.excerpt if not char.isspace())
        structural_assessments.append(
            assessment.model_copy(update={"supporting_excerpt": character})
        )
    if not invalid:
        raise ValueError("evidence isolation requires invalid supporting evidence")
    structural = original.model_copy(update={"assessments": tuple(structural_assessments)})
    validate_research_proposal(intent, structural, observations)
    findings = []
    displayed = []
    excluded_findings = []
    dropped_uncertainties = []
    for finding in original.outcome.findings:
        refs = tuple(ref for ref in finding.assessment_refs if ref not in invalid)
        supported = tuple(
            dict.fromkeys(
                assessments[ref].observation_ref
                for ref in refs
                if assessments[ref].support == SupportStatus.SUPPORTED
            )
        )
        if not supported:
            excluded_findings.append(finding.finding_ref)
            if finding.uncertainty:
                dropped_uncertainties.append(finding.uncertainty)
            continue
        findings.append(finding.model_copy(update={"assessment_refs": refs}))
        displayed.append(
            BriefingFinding(
                finding_ref=finding.finding_ref,
                text=finding.claim,
                citation_observation_refs=supported,
            )
        )
    if not findings:
        raise ValueError("evidence isolation has no independently supported finding")
    limitations = tuple(
        dict.fromkeys((*original.outcome.limitations, *dropped_uncertainties, ISOLATION_LIMITATION))
    )
    briefing_limits = tuple(dict.fromkeys((*original.briefing.limitations, *limitations)))
    if len(limitations) > 20 or len(briefing_limits) > 20:
        raise ValueError("evidence isolation limitations exceed contract bounds")
    outcome = original.outcome.model_copy(
        update={
            "assessment": ResearchAssessment.PARTIAL
            if findings
            else ResearchAssessment.INCONCLUSIVE,
            "stop_reason": StopReason.EVIDENCE_INSUFFICIENT
            if original.outcome.stop_reason == StopReason.EVIDENCE_SUFFICIENT
            else original.outcome.stop_reason,
            "findings": tuple(findings),
            "limitations": limitations,
        }
    )
    briefing = original.briefing.model_copy(
        update={
            "title": "Research result with evidence limitations",
            "summary": "Some source evidence could not be verified. "
            "See the findings and limitations.",
            "findings": tuple(displayed),
            "limitations": briefing_limits,
        }
    )
    candidate = original.model_copy(
        update={
            "outcome": outcome,
            "briefing": briefing,
            "assessments": tuple(
                a for a in original.assessments if a.assessment_ref not in invalid
            ),
        }
    )
    candidate = ResearchPublication.model_validate_json(candidate.model_dump_json())
    validate_research_proposal(intent, candidate, observations)
    return IsolationResult(
        proposal=candidate,
        original_proposal=original,
        excluded_assessment_refs=tuple(
            a.assessment_ref for a in original.assessments if a.assessment_ref in invalid
        ),
        excluded_finding_refs=tuple(excluded_findings),
    )
