"""User Understanding application boundary, with injected semantic/privacy authority.

No LLM SDK, heuristic semantic classifier or extra workflow engine is embedded.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied, Narrative
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data


class PrivacyReview(Protocol):
    async def permit_narrative(self, principal: Principal, prose: str) -> bool: ...


class KnowledgeRepository(Protocol):
    async def controls(self, principal: Principal): ...
    async def generation(self, principal: Principal) -> int: ...
    async def list_active(
        self, principal: Principal, *, for_personalization: bool = False
    ) -> tuple[Narrative, ...]: ...
    async def commit(self, principal: Principal, *, narrative_id: str, prose: str,
                     expected_version: int | None, idempotency_key: str,
                     basis: str = "EXPLICIT", expected_generation: int | None = None,
    ) -> Narrative: ...
    async def delete(self, principal: Principal, narrative_id: str) -> bool: ...
    async def clear_all(self, principal: Principal) -> None: ...


class PrivacyReviewUnavailable(KnowledgeDenied):
    """No permitted privacy adjudication was available; write is denied."""


@dataclass(frozen=True)
class ContextResult:
    outcome: str
    narratives: tuple[Narrative, ...]
    generation: int | None


class UserUnderstandingService:
    def __init__(
        self, repository: KnowledgeRepository, privacy_review: PrivacyReview | None = None
    ) -> None:
        self.repository = repository
        self.privacy_review = privacy_review

    async def accept_proposal(
        self, principal: Principal, *, narrative_id: str, prose: str,
        expected_version: int | None, expected_generation: int,
        idempotency_key: str, basis: str = "EXPLICIT",
    ) -> Narrative:
        """Trusted service entry for a semantically reviewed proposal.

        Fail closed when privacy review is absent or denies. The caller must
        authenticate principal and supply a current generation. This method
        does not decide whether the prose is relevant or semantically correct.
        """
        controls = await self.repository.controls(principal)
        if not controls.learning_enabled:
            raise KnowledgeDenied("Learning not enabled")
        if contains_obvious_secret_or_payment_data(prose):
            raise KnowledgeDenied("Sensitive credential or payment pattern")
        if self.privacy_review is None:
            raise PrivacyReviewUnavailable("Privacy review unavailable")
        if not await self.privacy_review.permit_narrative(principal, prose):
            raise KnowledgeDenied("Narrative not permitted")
        return await self.repository.commit(
            principal, narrative_id=narrative_id, prose=prose,
            expected_version=expected_version, expected_generation=expected_generation,
            idempotency_key=idempotency_key, basis=basis,
        )

    async def retrieve(self, principal: Principal, *, max_items: int = 12) -> ContextResult:
        """Return original narratives, no mandatory semantic-selection model call.

        The consuming agent applies semantic relevance for small bounded sets.
        Refuse unbounded reads; larger stores need a separate relevance port.
        """
        if max_items < 1 or max_items > 20:
            raise ValueError("Context bound out of range")
        controls = await self.repository.controls(principal)
        if not controls.personalization_enabled:
            return ContextResult("DISABLED", (), None)
        before = await self.repository.generation(principal)
        narratives = await self.repository.list_active(principal, for_personalization=True)
        if len(narratives) > max_items:
            return ContextResult("UNAVAILABLE", (), None)
        generation = await self.repository.generation(principal)
        # Revalidate after read; concurrent correction/deletion must not
        # publish a stale snapshot as a valid reusable context.
        current_controls = await self.repository.controls(principal)
        if before != generation or not current_controls.personalization_enabled:
            return ContextResult("UNAVAILABLE", (), None)
        return ContextResult("AVAILABLE" if narratives else "EMPTY", narratives, generation)

    async def context_still_current(self, principal: Principal, generation: int) -> bool:
        controls = await self.repository.controls(principal)
        current = await self.repository.generation(principal)
        return controls.personalization_enabled and generation == current

    async def delete(self, principal: Principal, narrative_id: str) -> bool:
        return await self.repository.delete(principal, narrative_id)

    async def clear_all(self, principal: Principal) -> None:
        await self.repository.clear_all(principal)
