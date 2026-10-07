from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from pib.core.types import Contract, PositiveInt, Text
from pib.model.models import ModelUsage
from pib.runtime.policy import fingerprint

Copy = Annotated[str, Field(min_length=1, max_length=4000, pattern=r"\S")]


class PresentationContext(Contract):
    """Explicit application-authorized inputs. Product v0.1 supplies defaults only."""

    language: Text | None = None
    locale: Text | None = None
    conversational_style: Text | None = None
    verbosity: Text | None = None
    accessibility_preferences: tuple[Text, ...] = ()
    channel_or_form_factor: Text | None = None

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class PresentationKey(Contract):
    canonical_ref: Text
    canonical_version: PositiveInt
    representation_contract_version: Text = "v0.1"
    presentation_context_fingerprint: Text
    renderer_version: Text
    fidelity_version: Text

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class PresentationDetail(Contract):
    key: Annotated[str, Field(min_length=1, max_length=80)]
    label: Annotated[str, Field(min_length=1, max_length=120)]
    value: Copy


class PresentationCandidate(Contract):
    title: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    summary: Copy
    details: Annotated[tuple[PresentationDetail, ...], Field(max_length=40)] = ()
    unresolved_information: Annotated[tuple[Copy, ...], Field(max_length=40)] = ()

    @model_validator(mode="after")
    def unique_keys(self) -> Self:
        if len({detail.key for detail in self.details}) != len(self.details):
            raise ValueError("duplicate detail keys")
        return self


class UserFacingIntentRepresentation(PresentationCandidate):
    canonical_ref: Text
    canonical_version: PositiveInt
    presentation_version: Text


class PresentationFinding(Contract):
    code: Literal[
        "UNSUPPORTED_ADDITION",
        "MATERIAL_OMISSION",
        "STRENGTH_POLARITY_CHANGE",
        "SCOPE_CHANGE",
        "UNCERTAINTY_RESOLVED",
        "FABRICATED_FULFILMENT",
        "INTERNAL_NARRATION",
        "CONTEXT_CHANGED_MEANING",
        "CANONICAL_DEFECT",
    ]
    target: Annotated[str, Field(min_length=1, max_length=200)]


class PresentationFidelityReview(Contract):
    status: Literal["PASS", "REVISE", "FAIL"]
    findings: Annotated[tuple[PresentationFinding, ...], Field(max_length=40)] = ()

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (self.status == "PASS") != (not self.findings):
            raise ValueError("PASS requires no findings; other outcomes require findings")
        if any(f.code == "CANONICAL_DEFECT" for f in self.findings) and self.status != "FAIL":
            raise ValueError("canonical defects cannot be repaired by presentation")
        return self


class RenderResult(Contract):
    candidate: PresentationCandidate
    usage: ModelUsage


class ReviewResult(Contract):
    review: PresentationFidelityReview
    usage: ModelUsage


class StoredPresentation(Contract):
    key: PresentationKey
    representation: UserFacingIntentRepresentation
    fallback_used: bool
    review: PresentationFidelityReview | None = None
    usage: tuple[ModelUsage, ...] = ()

    @model_validator(mode="after")
    def attributed(self) -> Self:
        if (
            self.representation.canonical_ref != self.key.canonical_ref
            or self.representation.canonical_version != self.key.canonical_version
            or self.representation.presentation_version != self.key.fingerprint
        ):
            raise ValueError("presentation attribution mismatch")
        if not self.fallback_used and (self.review is None or self.review.status != "PASS"):
            raise ValueError("enhanced presentation requires fidelity approval")
        return self
