"""Controlled effect projection; owning capabilities retain all mutation authority."""

from dataclasses import dataclass
from typing import Protocol

from pib.core.errors import PortError
from pib.core.feedback import EFFECT_OWNER, ReviewedFeedback
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied


@dataclass(frozen=True)
class FeedbackEffectOutcome:
    position: int
    owner: str
    status: str
    operation_ref: str | None = None


class FeedbackLearningPort(Protocol):
    async def consider(
        self, principal: Principal, feedback_ref: str, position: int
    ) -> tuple[str, str | None]:
        """Trusted origin admission/Runtime dispatch; COMMITTED needs batch proof."""
        ...


async def project_effects(
    principal: Principal,
    reviewed: ReviewedFeedback,
    learning: FeedbackLearningPort,
) -> tuple[FeedbackEffectOutcome, ...]:
    """No schedule, canonical, World, publication, policy or arbitrary tool executor.

    Caller persists these outcomes under a reviewed whole-set fingerprint and uses
    stable per-effect Runtime identities. Rejected whole sets execute no effects.
    """
    if not reviewed.accepted():
        return ()
    return await apply_effect_plan(
        principal,
        reviewed.feedback.feedback_ref,
        tuple((effect.kind, effect.depends_on) for effect in reviewed.interpretation.effects),
        learning,
    )


async def apply_effect_plan(
    principal: Principal,
    feedback_ref: str,
    plan: tuple[tuple[str, tuple[int, ...]], ...],
    learning: FeedbackLearningPort,
    previous: tuple[FeedbackEffectOutcome, ...] = (),
) -> tuple[FeedbackEffectOutcome, ...]:
    """Reconcile independently governed outcomes without repeating semantic interpretation."""
    outcomes: list[FeedbackEffectOutcome] = []
    for position, (kind, dependencies) in enumerate(plan):
        owner = EFFECT_OWNER[kind]
        if position < len(previous) and previous[position].status in {
            "COMMITTED",
            "NO_CHANGE",
            "REJECTED",
            "FAILED",
            "DENIED",
            "STALE",
            "UNSUPPORTED",
            "CLARIFICATION_REQUIRED",
        }:
            result = previous[position]
        elif any(outcomes[dependency].status != "COMMITTED" for dependency in dependencies):
            result = FeedbackEffectOutcome(position, owner, "BLOCKED_DEPENDENCY")
        elif kind == "USER_LEARNING":
            try:
                status, operation = await learning.consider(principal, feedback_ref, position)
            except KnowledgeDenied:
                status, operation = "DENIED", None
            except KnowledgeConflict:
                status, operation = "STALE", None
            except PortError:
                status, operation = "PENDING", None
            if status not in {
                "DISABLED",
                "DENIED",
                "STALE",
                "DISPATCHED",
                "COMMITTED",
                "NO_CHANGE",
                "REJECTED",
                "FAILED",
                "PENDING",
                "UNAVAILABLE",
            }:
                raise ValueError("unknown learning effect outcome")
            result = FeedbackEffectOutcome(position, owner, status, operation)
        else:
            result = FeedbackEffectOutcome(
                position,
                owner,
                "CLARIFICATION_REQUIRED" if kind == "CLARIFICATION" else "UNSUPPORTED",
            )
        outcomes.append(result)
    return tuple(outcomes)
