"""Agent-owned feedback from bounded context use, not evidence about the world."""

from enum import StrEnum

from pib.core.types import Contract, Reference
from pib.memory.models import ContextRequest


class ContextLookupOutcome(StrEnum):
    EVIDENCE_RETURNED = "EVIDENCE_RETURNED"
    NO_RELEVANT_EVIDENCE = "NO_RELEVANT_EVIDENCE"
    NO_NEW_EVIDENCE = "NO_NEW_EVIDENCE"
    REPEATED_LOOKUP_SUPPRESSED = "REPEATED_LOOKUP_SUPPRESSED"


class ContextLookupFeedback(Contract):
    feedback_ref: Reference
    request: ContextRequest
    outcome: ContextLookupOutcome
    returned_evidence_refs: tuple[Reference, ...] = ()
    available_basis_refs: tuple[Reference, ...] = ()
    truncated: bool = False
