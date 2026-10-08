"""PII-owned learning inputs/proposals and replaceable semantic capability."""

from dataclasses import dataclass
from typing import Protocol

from pib.identity.models import Principal
from pib.memory.knowledge_changes import NarrativeRef
from pib.memory.user_knowledge import Narrative


@dataclass(frozen=True)
class EvidenceContext:
    source_ref: str
    occurred_at: str | None = None


@dataclass(frozen=True)
class LearningSignal:
    event_ref: str
    evidence_refs: tuple[str, ...]
    mode: str
    expected_generation: int
    sanitized_excerpts: tuple[str, ...] = ()
    current_narratives: tuple[Narrative, ...] = ()
    reflection_checkpoint_ref: str | None = None
    reflection_cursor_ref: str | None = None
    evidence_context: tuple[EvidenceContext, ...] = ()
    reflection_as_of: str | None = None


@dataclass(frozen=True)
class NarrativeProposal:
    narrative_id: str
    prose: str
    expected_version: int | None
    basis: str = "EXPLICIT"
    fidelity_accepted: bool = False
    operation: str | None = None
    affected: tuple[NarrativeRef, ...] = ()
    applicability: str = ""
    evidence_refs: tuple[str, ...] = ()
    additional_narratives: tuple[Narrative, ...] = ()
    review_outcome: str = "PASS"


class SemanticLearningPort(Protocol):
    async def evaluate(
        self, principal: Principal, signal: LearningSignal
    ) -> tuple[NarrativeProposal, ...]: ...
