"""Small action vocabulary; investigation order and sufficiency remain model decisions."""

from typing import Annotated, Literal

from pydantic import Field

from pib.core.research import BriefText, ExcerptText, ResearchAssessment, StopReason
from pib.core.types import Contract, Reference
from pib.tools.public_research import InspectSource, PublicSearch

AGENT_VERSION = "adaptive-research-v0.1"
PROMPT_VERSION = "adaptive-research-v0.5"
CANDIDATE_PROMPT_VERSION = "adaptive-research-v0.7"
SCHEMA_VERSION = "adaptive-research-actions-v0.1"
REVIEW_VERSION = "research-fidelity-v0.5"
REVIEW_SCHEMA_VERSION = "research-fidelity-v0.5"


class SearchAction(Contract):
    kind: Literal["public_search"]
    arguments: PublicSearch


class InspectAction(Contract):
    kind: Literal["inspect_source"]
    arguments: InspectSource


class RecallAction(Contract):
    kind: Literal["retrieve_evidence"]


class RecordAction(Contract):
    kind: Literal["record_finding"]
    claim: BriefText
    observation_ref: Reference
    supporting_excerpt: ExcerptText
    uncertainty: BriefText | None
    replaces_finding_ref: Reference | None = None
    limitations: tuple[BriefText, ...] = Field(max_length=10)
    competing_observation_refs: tuple[Reference, ...] = Field(max_length=20)


class FinishAction(Contract):
    kind: Literal["finish"]
    title: BriefText
    summary: BriefText
    assessment: ResearchAssessment
    stop_reason: StopReason
    unmet_requirements: tuple[BriefText, ...] = Field(max_length=20)
    limitations: tuple[BriefText, ...] = Field(max_length=20)


class ResearchDecision(Contract):
    # Concise externally inspectable status, never private reasoning traces.
    status: Annotated[str, Field(min_length=1, max_length=500)]
    action: Annotated[
        SearchAction | InspectAction | RecallAction | RecordAction | FinishAction,
        Field(discriminator="kind"),
    ]


class FidelityReview(Contract):
    approved: bool
    reviewed_publication_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    critical_violations: tuple[BriefText, ...] = Field(max_length=20)
    coverage_and_limitations: BriefText
