"""Minimal immutable final-publication snapshot, separate from research execution state."""

from typing import Literal, Protocol

from pydantic import AwareDatetime, Field, model_validator

from pib.core.communication_meaning import PublicationSource
from pib.core.final_brief import BriefComposition, FinalBriefContent
from pib.core.research import (
    CanonicalIntentLink,
    EvidenceAssessment,
    ResearchOutcome,
    SourceObservation,
)
from pib.core.types import Contract, Reference
from pib.identity.models import Principal
from pib.persistence.research_execution import SourcePermit


def publication_source_catalog(
    observations: tuple[SourceObservation, ...], permits: tuple[SourcePermit, ...]
) -> tuple[PublicationSource, ...]:
    """Exact public metadata from authoritative observations and current permits."""
    by_ref = {p.observation_ref: p for p in permits}
    if len(by_ref) != len(permits) or set(by_ref) != {o.observation_ref for o in observations}:
        raise ValueError("publication metadata lacks exact source permits")
    return tuple(
        PublicationSource(
            snapshot=o.snapshot,
            observation_ref=o.observation_ref,
            source_url=str(o.source_url),
            source_title=o.source_title,
            retrieved_at=o.retrieved_at,
            attribution_notice=by_ref[o.observation_ref].attribution_notice,
            license_url=str(by_ref[o.observation_ref].license_url)
            if by_ref[o.observation_ref].license_url
            else None,
            source_mapping_url=str(by_ref[o.observation_ref].source_mapping_url)
            if by_ref[o.observation_ref].source_mapping_url
            else None,
        )
        for o in observations
    )


class PublishedBrief(Contract):
    brief_ref: Reference
    tracking_ref: Reference
    run_ref: Reference
    intent: CanonicalIntentLink
    outcome: ResearchOutcome
    research_review_ref: Reference
    research_review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    research_eligibility: Literal["SUPPORTED", "QUALIFIED"]
    composition: BriefComposition
    content: FinalBriefContent
    observations: tuple[SourceObservation, ...] = Field(max_length=40)
    assessments: tuple[EvidenceAssessment, ...] = Field(max_length=600)
    permits: tuple[SourcePermit, ...] = Field(max_length=40)
    published_at: AwareDatetime
    observed_through: AwareDatetime
    expires_at: AwareDatetime

    @model_validator(mode="after")
    def coherent(self) -> "PublishedBrief":
        if self.outcome.run_ref != self.run_ref or self.outcome.intent != self.intent:
            raise ValueError("published brief lineage differs from evaluated outcome")
        if self.observed_through > self.published_at or self.expires_at <= self.published_at:
            raise ValueError("published brief has incoherent cutoff or retention")
        last = self.composition.attempts[-1]
        if (
            self.composition.application_veto is not None
            or self.composition.disposition != "PUBLISHED"
            or last.content != self.content
            or last.fidelity is None
            or last.fidelity.reviewed_at > self.published_at
            or last.fidelity.verdict != "ACCEPT"
            or any(item.severity != "MINOR" for item in last.fidelity.objections)
        ):
            raise ValueError("published content or fidelity differs from accepted composition")
        return self


class FinalBriefRepository(Protocol):
    async def revoke(self, principal: Principal, brief_ref: str) -> None: ...
    async def list(
        self, principal: Principal, tracking_ref: str, *, before: str | None = None
    ) -> tuple[PublishedBrief, ...]: ...
    async def get(
        self, principal: Principal, tracking_ref: str, brief_ref: str
    ) -> PublishedBrief | None: ...
