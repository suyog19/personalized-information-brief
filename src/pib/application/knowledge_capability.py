"""Authenticated Manage/Retrieve seam, with no UI or Agent #1 semantic changes."""

import logging
from dataclasses import dataclass, replace
from typing import Protocol

from pib.application.ports import TrackingRepository
from pib.application.user_knowledge_learning import LearningSignal, SemanticLearningPort
from pib.application.user_understanding import ContextResult, UserUnderstandingService
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeControls, KnowledgeDenied, Narrative
from pib.runtime.policy import fingerprint

logger = logging.getLogger(__name__)


class RestoreFence(Protocol):
    async def verify(self) -> bool: ...


class TaskScope(Protocol):
    async def permitted(self, principal: Principal, task_ref: str) -> bool: ...


class KnowledgeSourceAccess(Protocol):
    async def revalidate_narratives(
        self,
        principal: Principal,
        narratives: tuple[Narrative, ...],
    ) -> None: ...


class TrackingTaskScope:
    def __init__(self, repository: TrackingRepository) -> None:
        self.repository = repository

    async def permitted(self, principal: Principal, task_ref: str) -> bool:
        return await self.repository.get(principal, task_ref) is not None


@dataclass(frozen=True)
class KnowledgeContextRequest:
    task_ref: str
    agent_purpose: str
    candidate_refs: tuple[str, ...] | None = None
    max_items: int = 12
    max_chars: int = 16000


@dataclass(frozen=True)
class DeletionResult:
    logically_revoked: bool
    application_purge: str
    backup_purge: str = "UNVERIFIED"


class AuthorizedKnowledgeCapability:
    """Principal originates in authenticated ingress. Model output has no authority.

    Candidate refs may be selected by the consuming agent in existing semantic
    work. Without refs, only a small bounded original set is admissible; the
    consumer judges relevance. This seam makes no retrieval model call.
    All supplied narratives remain advisory to current explicit user meaning.
    """

    def __init__(
        self,
        service: UserUnderstandingService,
        authorization: AuthorizationPort,
        restore_fence: RestoreFence,
        task_scope: TaskScope,
        semantics: SemanticLearningPort | None = None,
        source_access: KnowledgeSourceAccess | None = None,
    ) -> None:
        self.service = service
        self.authorization = authorization
        self.restore_fence = restore_fence
        self.task_scope = task_scope
        self.semantics = semantics
        self.source_access = source_access

    async def _authorize(self, principal: Principal, action: str, resource: str) -> None:
        if not await self.restore_fence.verify():
            raise KnowledgeDenied("Restore reconciliation required")
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action=action,
                resource_ref=resource,
            )
        )
        if not decision.allowed:
            raise KnowledgeDenied("Knowledge authorization denied")

    async def _sources(self, principal: Principal, narratives: tuple[Narrative, ...]) -> None:
        if self.source_access:
            await self.source_access.revalidate_narratives(principal, narratives)
        elif any(r.startswith("feedback-learning:") for n in narratives for r in n.evidence_refs):
            raise KnowledgeDenied("Knowledge origin access capability unavailable")

    async def list_active(self, principal: Principal) -> tuple[Narrative, ...]:
        await self._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        narratives = await self.service.repository.list_active(principal)
        await self._sources(principal, narratives)
        return narratives

    async def set_controls(
        self,
        principal: Principal,
        *,
        learning: bool,
        personalization: bool,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> KnowledgeControls:
        await self._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        return await self.service.repository.set_controls(
            principal,
            learning=learning,
            personalization=personalization,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
        )

    async def correct(
        self,
        principal: Principal,
        *,
        statement: str,
        expected_generation: int,
        idempotency_key: str,
    ) -> tuple[Narrative, ...]:
        """Only a complete semantically reviewed explicit management proposal."""
        await self._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        idempotency_key = "management:" + fingerprint(idempotency_key)
        if self.semantics is None:
            raise KnowledgeDenied("Semantic management unavailable")
        if (
            not statement.strip()
            or len(statement) > 16000
            or contains_obvious_secret_or_payment_data(statement)
        ):
            raise KnowledgeDenied("Management statement not admissible")
        expected_generation = await self.service.repository.register_management(
            principal,
            idempotency_key,
            fingerprint([statement, expected_generation]),
            expected_generation,
        )
        replay = await self.service.repository.batch_result(principal, idempotency_key)
        if replay is not None:
            return replay
        if await self.service.repository.generation(principal) != expected_generation:
            from pib.memory.user_knowledge import KnowledgeConflict

            raise KnowledgeConflict("Stale knowledge generation")
        proposals = await self.semantics.evaluate(
            principal,
            LearningSignal(
                idempotency_key,
                (),
                "CORRECTION",
                expected_generation,
                (statement,),
                tuple(
                    replace(n, evidence_refs=())
                    for n in await self.service.repository.list_active(principal)
                ),
            ),
        )
        if not all(p.fidelity_accepted and p.review_outcome == "PASS" for p in proposals):
            raise KnowledgeDenied("Management fidelity not accepted")
        changes = tuple(
            KnowledgeChange(
                p.operation or ("REFINE" if p.expected_version else "CREATE"),
                p.affected
                or (
                    (NarrativeRef(p.narrative_id, p.expected_version),)
                    if p.expected_version
                    else ()
                ),
                ()
                if p.operation == "RETIRE"
                else (
                    Narrative(
                        p.narrative_id,
                        1,
                        p.prose,
                        p.basis,
                        p.applicability,
                        p.evidence_refs,
                    ),
                    *p.additional_narratives,
                ),
            )
            for p in proposals
        )
        return await self.service.accept_batch(
            principal,
            changes=changes,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
            explicit_authority=True,
        )

    async def delete(
        self,
        principal: Principal,
        narrative_id: str,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> DeletionResult:
        await self._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        await self.service.delete(
            principal,
            narrative_id,
            expected_generation=expected_generation,
            idempotency_key=idempotency_key,
        )
        return DeletionResult(True, "EVIDENCE_AND_RUNTIME_PURGE_PENDING")

    async def clear_all(
        self,
        principal: Principal,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> DeletionResult:
        await self._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        await self.service.clear_all(
            principal, expected_generation=expected_generation, idempotency_key=idempotency_key
        )
        return DeletionResult(True, "EVIDENCE_AND_RUNTIME_PURGE_PENDING")

    async def retrieve(
        self, principal: Principal, request: KnowledgeContextRequest
    ) -> ContextResult:
        if (
            request.agent_purpose
            not in {
                "intent_formation",
                "fulfilment_planning",
                "research",
                "change",
                "relevance",
                "adaptation",
                "presentation",
            }
            or not request.task_ref.strip()
            or (request.candidate_refs is not None and len(request.candidate_refs) > 20)
        ):
            raise ValueError("Invalid task context request")
        try:
            await self._authorize(principal, "pii.knowledge.retrieve", request.task_ref)
            if not await self.task_scope.permitted(principal, request.task_ref):
                raise KnowledgeDenied("Task scope denied")
            result = await self.service.retrieve(
                principal,
                max_items=request.max_items,
                max_chars=request.max_chars,
                candidate_refs=request.candidate_refs,
            )
            await self._sources(principal, result.narratives)
            return replace(
                result,
                snapshot_ref=(
                    fingerprint([principal.model_dump(), request.task_ref, result.generation])
                    if result.generation is not None
                    else None
                ),
            )
        except KnowledgeDenied:
            logger.warning("knowledge.retrieve.denied")
            return ContextResult("UNAVAILABLE", (), None)
        except PortError as error:
            logger.warning("knowledge.retrieve.unavailable: %s", error.error.code)
            return ContextResult("UNAVAILABLE", (), None)

    async def revalidate(
        self,
        principal: Principal,
        task_ref: str,
        generation: int,
        snapshot_ref: str,
    ) -> bool:
        try:
            if snapshot_ref != fingerprint([principal.model_dump(), task_ref, generation]):
                logger.warning("knowledge.revalidate.snapshot_mismatch")
                return False
            await self._authorize(principal, "pii.knowledge.retrieve", task_ref)
            if not await self.task_scope.permitted(principal, task_ref):
                logger.warning("knowledge.revalidate.task_denied")
                return False
            await self._sources(
                principal,
                await self.service.repository.list_active(
                    principal,
                    for_personalization=True,
                ),
            )
            return await self.service.context_still_current(principal, generation)
        except KnowledgeDenied:
            logger.warning("knowledge.revalidate.denied")
            return False
        except PortError as error:
            logger.warning("knowledge.revalidate.unavailable: %s", error.error.code)
            return False
