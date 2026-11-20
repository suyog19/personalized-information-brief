"""Provider-neutral contracts for bounded, owner-scoped research outcomes.

These models contain no credentials, framework types, or provider payloads.
Authentication, authorization, semantic evidence review and persistence fences
are separate boundary responsibilities.
"""

import hashlib
import re
from enum import StrEnum
from typing import Annotated

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.pdf import PdfPageProvenance
from pib.core.snapshots import SnapshotProvenance
from pib.core.types import Contract, PositiveInt, Reference
from pib.core.world import WorldProposal

BriefText = Annotated[str, Field(min_length=1, max_length=8000, pattern=r"\S")]
ExcerptText = Annotated[str, Field(min_length=1, max_length=12000, pattern=r"\S")]


class ResearchState(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SUPERSEDED = "SUPERSEDED"


class RetrievalStatus(StrEnum):
    RETRIEVED = "RETRIEVED"
    UNAVAILABLE = "UNAVAILABLE"
    PARTIAL = "PARTIAL"


class SupportStatus(StrEnum):
    SUPPORTED = "SUPPORTED"
    DISPUTED = "DISPUTED"
    INSUFFICIENT = "INSUFFICIENT"


class ResearchAssessment(StrEnum):
    SUFFICIENT = "SUFFICIENT"
    PARTIAL = "PARTIAL"
    INCONCLUSIVE = "INCONCLUSIVE"


class StopReason(StrEnum):
    EVIDENCE_SUFFICIENT = "EVIDENCE_SUFFICIENT"
    LIMIT_REACHED = "LIMIT_REACHED"
    SOURCES_UNAVAILABLE = "SOURCES_UNAVAILABLE"
    EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"


class CanonicalIntentLink(Contract):
    canonical_ref: Reference
    canonical_version: PositiveInt


class ResearchRun(Contract):
    run_ref: Reference
    tracking_ref: Reference
    owner_scope: Reference
    intent: CanonicalIntentLink
    state: ResearchState
    started_at: AwareDatetime
    completed_at: AwareDatetime | None = None
    outcome_ref: Reference | None = None

    @model_validator(mode="after")
    def coherent(self) -> "ResearchRun":
        terminal = self.state in {
            ResearchState.COMPLETED,
            ResearchState.FAILED,
            ResearchState.CANCELLED,
            ResearchState.SUPERSEDED,
        }
        if terminal != (self.completed_at is not None):
            raise ValueError("terminal research state must have completion time")
        if self.state != ResearchState.COMPLETED and self.outcome_ref is not None:
            raise ValueError("only completed research may reference an outcome")
        if self.state == ResearchState.COMPLETED and self.outcome_ref is None:
            raise ValueError("completed research requires an outcome reference")
        if self.completed_at is not None and self.completed_at < self.started_at:
            raise ValueError("completion precedes start")
        return self


class SourceObservation(Contract):
    snapshot: SnapshotProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    pdf: PdfPageProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    observation_ref: Reference
    source_url: HttpUrl
    retrieved_at: AwareDatetime
    retrieval_status: RetrievalStatus
    tool_operation_ref: Reference
    content_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")] | None = None
    excerpt: ExcerptText | None = None
    source_title: BriefText | None = None
    source_origin_ref: Reference | None = None
    information_boundary: Annotated[str, Field(pattern="^PUBLIC$")] = "PUBLIC"

    @model_validator(mode="after")
    def coherent(self) -> "SourceObservation":
        if self.snapshot is not None and (
            str(self.source_url) != self.snapshot.locator
            or self.retrieval_status != RetrievalStatus.RETRIEVED
        ):
            raise ValueError("Snapshot source identity differs from replay provenance")
        if self.pdf is not None and (
            self.retrieval_status != RetrievalStatus.RETRIEVED
            or not self.excerpt
            or not self.content_sha256
            or self.pdf.text_offset + len(self.excerpt) > self.pdf.page_characters
            or hashlib.sha256(self.excerpt.encode()).hexdigest() != self.content_sha256
        ):
            raise ValueError("PDF provenance requires an admitted page excerpt")
        if self.retrieval_status == RetrievalStatus.UNAVAILABLE and (
            self.excerpt is not None or self.content_sha256 is not None
        ):
            raise ValueError("unavailable source cannot contain retrieved content")
        if self.excerpt is not None and self.content_sha256 is None:
            raise ValueError("an excerpt needs a content fingerprint")
        return self


class EvidenceAssessment(Contract):
    assessment_ref: Reference
    observation_ref: Reference
    claim: BriefText
    supporting_excerpt: ExcerptText | None = None
    support: SupportStatus
    limitations: tuple[BriefText, ...] = Field(default_factory=tuple, max_length=10)
    competing_observation_refs: tuple[Reference, ...] = Field(default_factory=tuple, max_length=20)

    @model_validator(mode="after")
    def coherent(self) -> "EvidenceAssessment":
        if self.support == SupportStatus.SUPPORTED and not self.supporting_excerpt:
            raise ValueError("supported claim requires source-grounded excerpt")
        if self.observation_ref in self.competing_observation_refs:
            raise ValueError("source cannot compete with itself")
        return self


class Finding(Contract):
    finding_ref: Reference
    claim: BriefText
    assessment_refs: tuple[Reference, ...] = Field(min_length=1, max_length=20)
    uncertainty: BriefText | None = None


class ResearchOutcome(Contract):
    outcome_ref: Reference
    run_ref: Reference
    intent: CanonicalIntentLink
    assessment: ResearchAssessment
    stop_reason: StopReason
    findings: tuple[Finding, ...] = Field(max_length=30)
    unmet_requirements: tuple[BriefText, ...] = Field(default_factory=tuple, max_length=20)
    limitations: tuple[BriefText, ...] = Field(default_factory=tuple, max_length=20)
    evaluated_at: AwareDatetime

    @model_validator(mode="after")
    def coherent(self) -> "ResearchOutcome":
        if self.assessment == ResearchAssessment.SUFFICIENT and self.unmet_requirements:
            raise ValueError("sufficient outcome has unmet requirements")
        if self.assessment == ResearchAssessment.INCONCLUSIVE and self.findings:
            raise ValueError("inconclusive outcome cannot assert findings")
        if self.assessment == ResearchAssessment.SUFFICIENT and not self.findings:
            raise ValueError("sufficient outcome needs findings")
        return self


class BriefingFinding(Contract):
    finding_ref: Reference
    text: BriefText
    citation_observation_refs: tuple[Reference, ...] = Field(min_length=1, max_length=20)


class Briefing(Contract):
    briefing_ref: Reference
    outcome_ref: Reference
    run_ref: Reference
    intent: CanonicalIntentLink
    title: BriefText
    summary: BriefText
    findings: tuple[BriefingFinding, ...] = Field(max_length=30)
    limitations: tuple[BriefText, ...] = Field(default_factory=tuple, max_length=20)
    observed_through: AwareDatetime


class ResearchPublication(Contract):
    """Proposed or accepted result envelope; storage authority remains separate."""

    world_knowledge: WorldProposal | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    outcome: ResearchOutcome
    briefing: Briefing
    assessments: tuple[EvidenceAssessment, ...] = Field(max_length=600)


def supporting_excerpt_present(source: str | None, excerpt: str | None) -> bool:
    """Existing passage-membership rule; not paraphrase or semantic equivalence."""
    return excerpt is None or (
        source is not None
        and re.sub(r"\n{3,}", "\n\n", excerpt.replace("\r\n", "\n"))
        in re.sub(r"\n{3,}", "\n\n", source.replace("\r\n", "\n"))
    )


def validate_briefing_references(
    briefing: Briefing,
    outcome: ResearchOutcome,
    assessments: tuple[EvidenceAssessment, ...],
    observations: tuple[SourceObservation, ...],
) -> None:
    """Validate references and passage provenance; semantic fidelity needs separate review."""
    if (
        briefing.outcome_ref != outcome.outcome_ref
        or briefing.run_ref != outcome.run_ref
        or briefing.intent != outcome.intent
    ):
        raise ValueError("briefing lineage differs from research outcome")
    source_by_ref = {item.observation_ref: item for item in observations}
    if len(source_by_ref) != len(observations):
        raise ValueError("duplicate source observation")
    assessment_by_ref = {item.assessment_ref: item for item in assessments}
    if len(assessment_by_ref) != len(assessments):
        raise ValueError("duplicate evidence assessment")
    for item in assessments:
        source = source_by_ref.get(item.observation_ref)
        if source is None:
            raise ValueError("evidence assessment has missing source")
        if any(ref not in source_by_ref for ref in item.competing_observation_refs):
            raise ValueError("evidence assessment has missing competing source")
        # Compare only line-ending/excess-blank-line layout; retain both originals.
        # Preserve indentation, horizontal whitespace and single/paragraph boundaries.
        # Membership is provenance, never semantic equivalence: review the originals.
        if not supporting_excerpt_present(source.excerpt, item.supporting_excerpt):
            raise ValueError("assessment excerpt absent from source observation")
    outcome_findings = {finding.finding_ref: finding for finding in outcome.findings}
    if len(outcome_findings) != len(outcome.findings):
        raise ValueError("duplicate research finding")
    for finding in outcome.findings:
        if any(ref not in assessment_by_ref for ref in finding.assessment_refs):
            raise ValueError("research finding lacks evidence assessment")
    if len({finding.finding_ref for finding in briefing.findings}) != len(briefing.findings):
        raise ValueError("duplicate briefing finding")
    for displayed in briefing.findings:
        original = outcome_findings.get(displayed.finding_ref)
        if original is None:
            raise ValueError("briefing finding absent from outcome")
        evidence = []
        for ref in original.assessment_refs:
            assessment = assessment_by_ref[ref]
            if assessment.support == SupportStatus.SUPPORTED:
                evidence.append(assessment.observation_ref)
        if not evidence:
            raise ValueError("briefing finding has no supported evidence")
        if not set(displayed.citation_observation_refs).issubset(set(evidence)):
            raise ValueError("briefing cites unsupported or unknown evidence")
