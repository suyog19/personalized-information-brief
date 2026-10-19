"""Conditional answer assurance; no persistence, dispatch or publication authority.

All free generated text, including factual premises hidden in clarification and
thanks, goes through the independent reviewer. Only application-owned fixed forms
can avoid a model review. Callers must persist attribution under lifecycle fences.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime

from pib.agents.conversation.semantic import SelectedContext, review_answer
from pib.core.conversation import (
    SAFE_RESPONSES,
    AnswerReview,
    AnswerReviewInput,
    ContextManifest,
    ConversationOutcome,
)
from pib.model.ports import ModelPort


@dataclass(frozen=True)
class AssuredResponse:
    """In-memory candidate only; trusted release still needs serialized storage fences."""

    state: str
    text: str | None
    review: AnswerReview | None
    input_fingerprint: str
    dependencies: frozenset[str]
    expires_at: datetime


async def assure_generated_response(
    model: ModelPort,
    original_question: str,
    outcome: ConversationOutcome,
    context: SelectedContext,
    *,
    receipt_fingerprints: tuple[str, ...],
    operation_ref: str,
    revalidate: Callable[[], Awaitable[None]],
    now: Callable[[], datetime],
) -> AssuredResponse:
    target = AnswerReviewInput(
        original_question=original_question,
        manifest=context.manifest,
        outcome=outcome,
        receipt_fingerprints=receipt_fingerprints,
    )
    # No textual capability status may substitute for a real capability owner receipt.
    if outcome.kind == "CAPABILITY_REQUEST" or outcome.text is None:
        raise ValueError("capability proposals are not generated factual answers")
    if context.manifest.deadline <= now():
        raise ValueError("conversation dependencies expired")
    review = await review_answer(
        model,
        target,
        context,
        operation_ref=operation_ref,
        revalidate=revalidate,
    )
    await revalidate()
    if context.manifest.deadline <= now():
        raise ValueError("conversation dependencies expired during review")
    accepted = target.accepted(review)
    return AssuredResponse(
        "ASSURED" if accepted else "WITHHELD",
        outcome.text if accepted else None,
        review,
        target.digest,
        context.manifest.dependencies,
        context.manifest.deadline,
    )


async def fixed_response(
    code: str,
    manifest: ContextManifest,
    *,
    revalidate: Callable[[], Awaitable[None]],
    now: Callable[[], datetime],
) -> str:
    """No generator-selected bypass; callers choose from exact application templates."""
    if code not in SAFE_RESPONSES:
        raise ValueError("unknown application response form")
    await revalidate()
    if manifest.deadline <= now():
        raise ValueError("conversation dependencies expired")
    return SAFE_RESPONSES[code]
