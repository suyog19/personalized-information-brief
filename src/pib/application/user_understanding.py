"""User Understanding application boundary, with injected semantic/privacy authority.

No LLM SDK, heuristic semantic classifier or extra workflow engine is embedded.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeControls, KnowledgeDenied, Narrative


class PrivacyReview(Protocol):
    async def permit_narrative(self, principal: Principal, prose: str) -> bool: ...


@runtime_checkable
class TaskPrivacyReview(Protocol):
    async def permit_task_output(self, principal: Principal, text: str) -> bool: ...


class KnowledgeRepository(Protocol):
    async def controls(self, principal: Principal) -> KnowledgeControls: ...
    async def generation(self, principal: Principal) -> int: ...
    async def list_active(
        self, principal: Principal, *, for_personalization: bool = False
    ) -> tuple[Narrative, ...]: ...
    async def commit(
        self,
        principal: Principal,
        *,
        narrative_id: str,
        prose: str,
        expected_version: int | None,
        idempotency_key: str,
        basis: str = "EXPLICIT",
        expected_generation: int | None = None,
    ) -> Narrative: ...
    async def delete(
        self,
        principal: Principal,
        narrative_id: str,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> bool: ...
    async def clear_all(
        self,
        principal: Principal,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> None: ...
    async def commit_batch(
        self,
        principal: Principal,
        *,
        changes: tuple[KnowledgeChange, ...],
        expected_generation: int,
        idempotency_key: str,
        explicit_authority: bool = False,
        reflection_checkpoint_ref: str | None = None,
        reflection_cursor_ref: str | None = None,
    ) -> tuple[Narrative, ...]: ...
    async def batch_status(self, principal: Principal, key: str) -> str | None: ...
    async def register_management(
        self, principal: Principal, key: str, digest: str, expected_generation: int
    ) -> int: ...
    async def batch_result(
        self, principal: Principal, key: str
    ) -> tuple[Narrative, ...] | None: ...
    async def set_controls(
        self,
        principal: Principal,
        *,
        learning: bool,
        personalization: bool,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> KnowledgeControls: ...


class PrivacyReviewUnavailable(KnowledgeDenied):
    """No permitted privacy adjudication was available; write is denied."""


@dataclass(frozen=True)
class ContextResult:
    outcome: str
    narratives: tuple[Narrative, ...]
    generation: int | None
    snapshot_ref: str | None = None


class UserUnderstandingService:
    def __init__(
        self, repository: KnowledgeRepository, privacy_review: PrivacyReview | None = None
    ) -> None:
        self.repository = repository
        self.privacy_review = privacy_review

    async def accept_batch(
        self,
        principal: Principal,
        *,
        changes: tuple[KnowledgeChange, ...],
        expected_generation: int,
        idempotency_key: str,
        explicit_authority: bool = False,
        reflection_checkpoint_ref: str | None = None,
        reflection_cursor_ref: str | None = None,
    ) -> tuple[Narrative, ...]:
        if (
            not explicit_authority
            and not (await self.repository.controls(principal)).learning_enabled
        ):
            raise KnowledgeDenied("Learning not enabled")
        if self.privacy_review is None:
            raise PrivacyReviewUnavailable("Privacy review unavailable")
        for change in changes:
            for narrative in change.proposed:
                text = narrative.prose + " " + narrative.applicability
                if contains_obvious_secret_or_payment_data(text):
                    raise KnowledgeDenied("Sensitive credential or payment pattern")
                try:
                    permitted = await self.privacy_review.permit_narrative(principal, text)
                except Exception:
                    raise PrivacyReviewUnavailable("Privacy review unavailable") from None
                if not permitted:
                    raise KnowledgeDenied("Narrative not permitted")
        return await self.repository.commit_batch(
            principal,
            changes=changes,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
            explicit_authority=explicit_authority,
            reflection_checkpoint_ref=reflection_checkpoint_ref,
            reflection_cursor_ref=reflection_cursor_ref,
        )

    async def accept_proposal(
        self,
        principal: Principal,
        *,
        narrative_id: str,
        prose: str,
        expected_version: int | None,
        expected_generation: int,
        idempotency_key: str,
        basis: str = "EXPLICIT",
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
        try:
            permitted = await self.privacy_review.permit_narrative(principal, prose)
        except Exception:
            raise PrivacyReviewUnavailable("Privacy review unavailable") from None
        if not permitted:
            raise KnowledgeDenied("Narrative not permitted")
        return await self.repository.commit(
            principal,
            narrative_id=narrative_id,
            prose=prose,
            expected_version=expected_version,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
            basis=basis,
        )

    async def retrieve(
        self,
        principal: Principal,
        *,
        max_items: int = 12,
        max_chars: int = 16000,
        candidate_refs: tuple[str, ...] | None = None,
    ) -> ContextResult:
        """Return original narratives, no mandatory semantic-selection model call.

        The consuming agent applies semantic relevance for small bounded sets.
        Refuse unbounded reads; larger stores need a separate relevance port.
        """
        if max_items < 1 or max_items > 20:
            raise ValueError("Context bound out of range")
        if not 1 <= max_chars <= 32000:
            raise ValueError("Context budget out of range")
        try:
            return await self._retrieve(principal, max_items, max_chars, candidate_refs)
        except PortError as error:
            logging.getLogger(__name__).warning(
                "knowledge.context.unavailable: %s", error.error.code
            )
            return ContextResult("UNAVAILABLE", (), None)

    async def _retrieve(
        self,
        principal: Principal,
        max_items: int,
        max_chars: int,
        candidate_refs: tuple[str, ...] | None,
    ) -> ContextResult:
        controls = await self.repository.controls(principal)
        if not controls.personalization_enabled:
            return ContextResult("DISABLED", (), None)
        before = await self.repository.generation(principal)
        narratives = await self.repository.list_active(principal, for_personalization=True)
        if candidate_refs is not None:
            narratives = tuple(n for n in narratives if n.id in candidate_refs)
        if len(narratives) > max_items:
            return ContextResult("UNAVAILABLE", (), None)
        if sum(len(n.prose) + len(n.applicability) for n in narratives) > max_chars:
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
        try:
            # Also validate source-dependent knowledge whose expiry need not change generation.
            await self.repository.list_active(principal, for_personalization=True)
        except KnowledgeDenied:
            return False
        current = await self.repository.generation(principal)
        return controls.personalization_enabled and generation == current

    async def delete(
        self,
        principal: Principal,
        narrative_id: str,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        return await self.repository.delete(
            principal,
            narrative_id,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
        )

    async def clear_all(
        self,
        principal: Principal,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> None:
        await self.repository.clear_all(
            principal, expected_generation=expected_generation, idempotency_key=idempotency_key
        )
