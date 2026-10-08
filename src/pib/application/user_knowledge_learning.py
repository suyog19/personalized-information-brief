"""Bounded mocked-learning seam; semantic interpretation is a replaceable port.

This module does not make paid model calls. It never records raw user evidence
in the queue, only pre-authorized references supplied by its trusted caller.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied


@dataclass(frozen=True)
class LearningSignal:
    event_ref: str
    evidence_refs: tuple[str, ...]
    mode: str
    expected_generation: int


@dataclass(frozen=True)
class NarrativeProposal:
    narrative_id: str
    prose: str
    expected_version: int | None
    basis: str = "EXPLICIT"
    fidelity_accepted: bool = False


class SemanticLearningPort(Protocol):
    async def evaluate(
        self, principal: Principal, signal: LearningSignal
    ) -> tuple[NarrativeProposal, ...]: ...


class LearningCoordinator:
    """Invoked by an existing durable worker; no second workflow engine.

    Multi-proposal atomicity is not implied: until batch transactional commits
    exist, refuse multi-item proposals instead of partially publishing them.
    """

    def __init__(self, service: UserUnderstandingService, semantics: SemanticLearningPort):
        self.service = service
        self.semantics = semantics

    async def execute(self, principal: Principal, signal: LearningSignal) -> str:
        if signal.mode not in ("IMMEDIATE", "REFLECTIVE") or not signal.event_ref.strip():
            raise ValueError("Invalid learning signal")
        if not signal.evidence_refs:
            return "NO_CHANGE"
        controls = await self.service.repository.controls(principal)
        if not controls.learning_enabled:
            return "DISABLED"
        # Fences async work before the semantic call and after it, so
        # deletion/correction/consent changes prevent stale publication.
        if signal.expected_generation != await self.service.repository.generation(principal):
            return "STALE"
        proposals = await self.semantics.evaluate(principal, signal)
        if not proposals:
            return "NO_CHANGE"
        if len(proposals) > 1:
            return "DEFERRED_BATCH_COMMIT"
        proposal = proposals[0]
        if not proposal.fidelity_accepted:
            return "FIDELITY_REJECTED"
        try:
            await self.service.accept_proposal(
                principal, narrative_id=proposal.narrative_id,
                prose=proposal.prose,
                expected_version=proposal.expected_version,
                expected_generation=signal.expected_generation,
                basis=proposal.basis, idempotency_key=signal.event_ref,
            )
        except KnowledgeConflict:
            return "STALE"
        except KnowledgeDenied:
            return "DENIED"
        return "COMMITTED"
