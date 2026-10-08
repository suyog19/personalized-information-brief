"""Atomic application coordinator; semantic interpretation is a replaceable port.

Queue entries carry authorized references, not raw evidence. The injected learner
may use ModelPort; the coordinator never implements semantic algorithms.
"""

from __future__ import annotations

from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef
from pib.memory.learning import LearningSignal as LearningSignal
from pib.memory.learning import NarrativeProposal as NarrativeProposal
from pib.memory.learning import SemanticLearningPort as SemanticLearningPort
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied, Narrative


class LearningCoordinator:
    """Invoked by an existing durable worker; no second workflow engine.

    The semantic port judges the complete batch; infrastructure commits atomically.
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
        previous = await self.service.repository.batch_status(principal, signal.event_ref)
        if previous:
            return previous
        # Fences async work before the semantic call and after it, so
        # deletion/correction/consent changes prevent stale publication.
        if signal.expected_generation != await self.service.repository.generation(principal):
            return "STALE"
        proposals = await self.semantics.evaluate(principal, signal)
        if not proposals:
            try:
                await self.service.accept_batch(
                    principal,
                    changes=(),
                    expected_generation=signal.expected_generation,
                    idempotency_key=signal.event_ref,
                    reflection_checkpoint_ref=signal.reflection_checkpoint_ref,
                    reflection_cursor_ref=signal.reflection_cursor_ref,
                )
            except KnowledgeConflict:
                return "STALE"
            except KnowledgeDenied:
                return "DENIED"
            return "NO_CHANGE"
        if any(proposal.review_outcome == "REVISE" for proposal in proposals):
            return "FIDELITY_REVISION_REQUIRED"
        if not all(
            proposal.fidelity_accepted and proposal.review_outcome == "PASS"
            for proposal in proposals
        ):
            return "FIDELITY_REJECTED"
        changes = tuple(
            KnowledgeChange(
                proposal.operation or ("REFINE" if proposal.expected_version else "CREATE"),
                proposal.affected
                or (
                    (NarrativeRef(proposal.narrative_id, proposal.expected_version),)
                    if proposal.expected_version
                    else ()
                ),
                ()
                if proposal.operation == "RETIRE"
                else (
                    Narrative(
                        proposal.narrative_id,
                        1,
                        proposal.prose,
                        proposal.basis,
                        proposal.applicability,
                        proposal.evidence_refs or signal.evidence_refs,
                    ),
                    *proposal.additional_narratives,
                ),
            )
            for proposal in proposals
        )
        try:
            await self.service.accept_batch(
                principal,
                changes=changes,
                expected_generation=signal.expected_generation,
                idempotency_key=signal.event_ref,
                reflection_checkpoint_ref=signal.reflection_checkpoint_ref,
                reflection_cursor_ref=signal.reflection_cursor_ref,
            )
        except KnowledgeConflict:
            return "STALE"
        except KnowledgeDenied:
            return "DENIED"
        except ValueError:
            return "INVALID_PROPOSAL"
        return "COMMITTED"
