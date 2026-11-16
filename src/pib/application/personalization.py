"""Lean consumption adapter over the existing authorized knowledge capability."""

import json

from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    KnowledgeContextRequest,
)
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext, PersonalizationPort
from pib.runtime.policy import fail


async def presentation_context(
    port: PersonalizationPort, principal: Principal, admitted: AdvisoryContext
) -> AdvisoryContext | None:
    """Same complete admitted dependency; purpose grants no refresh or new authority."""
    if (
        admitted.purpose != "research"
        or admitted.outcome != "AVAILABLE"
        or not admitted.narratives
        or admitted.generation is None
        or admitted.snapshot_ref is None
        or not await port.revalidate(principal, admitted)
    ):
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PERSONALIZATION_STALE")
    context = await port.retrieve(principal, admitted.task_ref, "presentation")
    # Optional unavailability is safe only while the original run remains authorized.
    if not await port.revalidate(principal, admitted):
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PERSONALIZATION_STALE")
    if context.outcome in {"UNAVAILABLE", "EMPTY", "DISABLED"} and not context.narratives:
        return None
    payload = context.model_payload()
    payload["purpose"] = "research"
    if (
        context.task_ref != admitted.task_ref
        or context.purpose != "presentation"
        or payload != admitted.model_payload()
        or not await port.revalidate(principal, context)
    ):
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PERSONALIZATION_STALE")
    return context


class AuthorizedPersonalization:
    def __init__(
        self,
        knowledge: AuthorizedKnowledgeCapability,
        *,
        max_items: int = 12,
        max_chars: int = 16000,
    ) -> None:
        if not 1 <= max_items <= 20 or not 1 <= max_chars <= 32000:
            raise ValueError("Invalid personalization budget")
        self.knowledge = knowledge
        self.max_items = max_items
        self.max_chars = max_chars

    async def retrieve(self, principal: Principal, task_ref: str, purpose: str) -> AdvisoryContext:
        result = await self.knowledge.retrieve(
            principal,
            KnowledgeContextRequest(
                task_ref, purpose, max_items=self.max_items, max_chars=self.max_chars
            ),
        )
        context = AdvisoryContext(
            task_ref,
            purpose,
            result.outcome,
            result.narratives,
            result.generation,
            result.snapshot_ref,
            self.max_items,
            self.max_chars,
        )
        # Include projected provenance/metadata; do not clip narrative meaning.
        if (
            len(json.dumps(context.model_payload()["narratives"], ensure_ascii=False))
            > self.max_chars
        ):
            return AdvisoryContext(
                task_ref, purpose, "UNAVAILABLE", max_items=self.max_items, max_chars=self.max_chars
            )
        return context

    async def revalidate(self, principal: Principal, context: AdvisoryContext) -> bool:
        if context.generation is None or context.snapshot_ref is None:
            return not context.narratives
        return await self.knowledge.revalidate(
            principal, context.task_ref, context.generation, context.snapshot_ref
        )
