"""Bounded view of retained prior work, never evidence or publication authority."""

import hashlib
import json
from collections.abc import Mapping
from typing import Literal

from pydantic import Field, model_validator

from pib.core.canonicalization import CanonicalIntent
from pib.core.research import BriefingFinding, BriefText, Finding, SourceObservation, SupportStatus
from pib.core.research_review import ResearchCompletion, validate_publication_review
from pib.core.research_sufficiency import SufficiencyReview
from pib.core.types import Contract, Reference
from pib.core.world import WorldUpdate

MAX_CORRECTION_CONTEXT_BYTES = 32_768


class CorrectionContextOverflow(ValueError):
    """Optional correction must decline, without truncating prior work/judgments."""


class PriorAssessment(Contract):
    assessment_ref: Reference
    observation_ref: Reference
    # Linked assessments inherit the exact claim through Finding.assessment_refs.
    # Unlinked assessments retain their claim (including unsupported/contrary work).
    claim: BriefText | None = Field(default=None, exclude_if=lambda v: v is None)
    support: SupportStatus
    limitations: tuple[BriefText, ...] = Field(max_length=10)
    competing_observation_refs: tuple[Reference, ...] = Field(max_length=20)


class ResearchCorrectionContext(Contract):
    version: Literal["research-correction-context-v0.1"] = "research-correction-context-v0.1"
    proposal_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    review_ref: Reference
    review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    findings: tuple[Finding, ...] = Field(max_length=30)
    rendered_findings: tuple[BriefingFinding, ...] = Field(max_length=30)
    assessments: tuple[PriorAssessment, ...] = Field(max_length=600)
    summary: BriefText
    limitations: tuple[BriefText, ...] = Field(max_length=40)
    unmet_requirements: tuple[BriefText, ...] = Field(max_length=20)
    review_summary: BriefText
    review_caveats: tuple[BriefText, ...] = Field(max_length=20)
    sufficiency: SufficiencyReview | None
    # Consulted revisions already exist in ResearchInput.world_context.
    world_updates: tuple[WorldUpdate, ...] | None = Field(
        default=None, max_length=12, exclude_if=lambda v: v is None
    )

    @model_validator(mode="after")
    def bounded(self) -> "ResearchCorrectionContext":
        if context_bytes(self.model_dump(mode="json")) > MAX_CORRECTION_CONTEXT_BYTES:
            raise ValueError("Complete correction context exceeds its escaped JSON bound")
        findings = {f.finding_ref for f in self.findings}
        assessments = {a.assessment_ref: a for a in self.assessments}
        if len(findings) != len(self.findings) or len(assessments) != len(self.assessments):
            raise ValueError("Duplicate prior-work identity")
        for finding in self.findings:
            for ref in finding.assessment_refs:
                if ref not in assessments:
                    raise ValueError("Prior claim/assessment binding differs")
        for assessment in self.assessments:
            if (
                assessment.claim is None
                and len(
                    {
                        f.claim
                        for f in self.findings
                        if assessment.assessment_ref in f.assessment_refs
                    }
                )
                != 1
            ):
                raise ValueError("Omitted prior assessment claim is not uniquely recoverable")
        return self


def _fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def context_bytes(body: Mapping[str, object]) -> int:
    # Match research_input_json's escaped JSON serialization, including the field.
    return len(json.dumps({"correction_context": body}).encode("utf-8"))


def correction_context(
    intent: CanonicalIntent,
    original: ResearchCompletion,
    observations: tuple[SourceObservation, ...],
) -> ResearchCorrectionContext:
    """Revalidate the retained pair before projecting; do not rejudge its semantics."""
    proposal, review = original.proposal, original.review
    if validate_publication_review(intent, proposal, observations, review) != original.disposition:
        raise ValueError("Original correction disposition differs")
    linked = {
        a.assessment_ref
        for a in proposal.assessments
        if any(a.assessment_ref in f.assessment_refs for f in proposal.outcome.findings)
        and all(
            a.claim == f.claim
            for f in proposal.outcome.findings
            if a.assessment_ref in f.assessment_refs
        )
    }
    findings = {f.finding_ref: f for f in proposal.outcome.findings}
    body = {
        "proposal_fingerprint": _fingerprint(proposal.model_dump(mode="json")),
        "review_ref": review.assessment_ref,
        "review_fingerprint": _fingerprint(review.model_dump(mode="json")),
        "findings": [f.model_dump(mode="json") for f in proposal.outcome.findings],
        "rendered_findings": [
            f.model_dump(mode="json")
            for f in proposal.briefing.findings
            if f.text != findings[f.finding_ref].claim
        ],
        "assessments": [
            {
                **a.model_dump(mode="json", exclude={"claim", "supporting_excerpt"}),
                **({"claim": a.claim} if a.assessment_ref not in linked else {}),
            }
            for a in proposal.assessments
        ],
        "summary": proposal.briefing.summary,
        "limitations": list(
            dict.fromkeys((*proposal.outcome.limitations, *proposal.briefing.limitations))
        ),
        "unmet_requirements": list(proposal.outcome.unmet_requirements),
        "review_summary": review.summary,
        "review_caveats": list(review.caveats),
        "sufficiency": review.sufficiency.model_dump(mode="json") if review.sufficiency else None,
        **(
            {"world_updates": [u.model_dump(mode="json") for u in proposal.world_knowledge.updates]}
            if proposal.world_knowledge
            else {}
        ),
        "version": "research-correction-context-v0.1",
    }
    if context_bytes(body) > MAX_CORRECTION_CONTEXT_BYTES:
        raise CorrectionContextOverflow("Complete prior work/review cannot fit")
    return ResearchCorrectionContext.model_validate(body)
