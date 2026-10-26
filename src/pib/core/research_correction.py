"""Versioned retained-evidence correction; historical review contracts stay pinned."""

from typing import Literal

from pydantic import Field, model_validator

from pib.core.research_review import (
    REPAIRABLE_RESEARCH_ISSUES,
    IndependentResearchReview,
    ResearchReviewIssue,
)
from pib.core.types import Contract, Reference

RESEARCH_CORRECTION_VERSION = "v0.2"


class ResearchCorrectionFeedback(Contract):
    """Complete cited rejection, carried within the existing private research boundary."""

    version: Literal["research-correction-feedback-v0.1"] = "research-correction-feedback-v0.1"
    assessment_ref: Reference
    assessment_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    issues: tuple[ResearchReviewIssue, ...] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def bounded(self) -> "ResearchCorrectionFeedback":
        if len(self.model_dump_json().encode("utf-8")) > 32768:
            raise ValueError("Complete correction feedback exceeds 32768 bytes")
        return self


def research_correction_eligible(review: IndependentResearchReview, *, revisions: int) -> bool:
    """Semantic eligibility only; application separately admits bounded correction work."""
    return (
        review.publication_disposition == "WITHHELD"
        and revisions == 0
        and bool(review.issues)
        and any(issue.severity == "MATERIAL" for issue in review.issues)
        and all(
            issue.severity != "CRITICAL" and issue.category in REPAIRABLE_RESEARCH_ISSUES
            for issue in review.issues
        )
        and not any(
            check.judgment in {"DUPLICATE", "UNRESOLVED"}
            for check in review.continuity_checks or ()
        )
    )
