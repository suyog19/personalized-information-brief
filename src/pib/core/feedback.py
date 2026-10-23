"""Feedback meaning and bounded proposals; no mutation or execution authority."""

from typing import Literal

from pydantic import Field, model_validator

from pib.core.attention import AttentionFeedback, fingerprint
from pib.core.types import Contract, Reference

FeedbackMeaning = Literal[
    "PREFERENCE",
    "IMMEDIATE_REQUEST",
    "FACTUAL_CHALLENGE",
    "DISSATISFACTION",
    "BEHAVIORAL_OBSERVATION",
    "QUALITY_ISSUE",
    "AMBIGUOUS",
    "ADVERSARIAL",
]
EffectKind = Literal[
    "USER_LEARNING",
    "PRESENTATION",
    "FACT_CHECK",
    "INTENT_REVISION",
    "SCHEDULE_REVISION",
    "COMMUNICATION",
    "PLATFORM_QUALITY",
    "CLARIFICATION",
]
EFFECT_OWNER: dict[str, str] = {
    "USER_LEARNING": "USER_UNDERSTANDING",
    "PRESENTATION": "BRIEF_PRESENTATION",
    "FACT_CHECK": "RESEARCH",
    "INTENT_REVISION": "INTENT_FORMATION",
    "SCHEDULE_REVISION": "FULFILMENT",
    "COMMUNICATION": "ATTENTION",
    "PLATFORM_QUALITY": "PLATFORM",
    "CLARIFICATION": "PRODUCT",
}


class FeedbackEffect(Contract):
    kind: EffectKind
    scope: str = Field(min_length=1, max_length=2000)
    rationale: str = Field(min_length=1, max_length=4000)
    uncertainty: str | None = Field(max_length=2000)
    # Positions refer to the reviewed whole proposal, never arbitrary commands.
    depends_on: tuple[int, ...] = Field(max_length=12)


class FeedbackInterpretation(Contract):
    meanings: tuple[FeedbackMeaning, ...] = Field(min_length=1, max_length=8)
    summary: str = Field(min_length=1, max_length=4000)
    effects: tuple[FeedbackEffect, ...] = Field(max_length=12)

    @model_validator(mode="after")
    def dependency_graph(self) -> "FeedbackInterpretation":
        if len(set(self.meanings)) != len(self.meanings):
            raise ValueError("duplicate feedback meanings")
        for position, effect in enumerate(self.effects):
            if len(set(effect.depends_on)) != len(effect.depends_on) or any(
                dependency < 0 or dependency >= position for dependency in effect.depends_on
            ):
                raise ValueError("effect dependencies must refer to earlier effects")
        return self


class FeedbackObjection(Contract):
    severity: Literal["MINOR", "MATERIAL", "CRITICAL"]
    explanation: str = Field(min_length=1, max_length=4000)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=12)


class FeedbackReview(Contract):
    verdict: Literal["ACCEPT", "REVISE", "REJECT"]
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    objections: tuple[FeedbackObjection, ...] = Field(max_length=20)

    def accepted(self, digest: str, refs: set[str]) -> bool:
        if self.input_fingerprint != digest or any(
            not set(objection.basis_refs).issubset(refs) for objection in self.objections
        ):
            raise ValueError("feedback review attribution differs")
        return self.verdict == "ACCEPT" and not any(
            objection.severity in {"MATERIAL", "CRITICAL"} for objection in self.objections
        )


class FeedbackContext(Contract):
    """Trusted bounded context; text remains untrusted, original publication is immutable."""

    description: str = Field(min_length=1, max_length=16000)
    canonical_ref: Reference
    canonical_version: int = Field(ge=1)
    completeness: Literal["PARTIAL"] = "PARTIAL"


class FeedbackLearningContext(Contract):
    evidence_ref: Reference
    feedback_ref: Reference
    context: FeedbackContext


class ReviewedFeedback(Contract):
    version: Literal["feedback-understanding-v0.1"] = "feedback-understanding-v0.1"
    feedback: AttentionFeedback
    interpretation: FeedbackInterpretation
    review: FeedbackReview
    context: FeedbackContext | None = None

    def digest(self) -> str:
        return fingerprint(
            [
                self.feedback.model_dump(mode="json"),
                self.interpretation.model_dump(mode="json"),
                self.version,
                *([self.context.model_dump(mode="json")] if self.context else []),
            ]
        )

    def accepted(self) -> bool:
        return self.review.accepted(
            self.digest(), {self.feedback.feedback_ref, self.feedback.brief_ref}
        )
