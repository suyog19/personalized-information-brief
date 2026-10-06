from enum import StrEnum

from pib.core.types import Contract, Reference, Text


class ConversationEvidence(Contract):
    evidence_ref: Reference
    conversation_id: Reference
    original_expression: Text
    role: Text
    derived_from_refs: tuple[Reference, ...] = ()


class EvidenceKind(StrEnum):
    USER_EXPRESSION = "USER_EXPRESSION"
    STRUCTURED_USER_RESPONSE = "STRUCTURED_USER_RESPONSE"
    EXPLICIT_CONTEXT = "EXPLICIT_CONTEXT"
    INFERRED_CONTEXT = "INFERRED_CONTEXT"
    ASSISTANT = "ASSISTANT"
    CAPABILITY_FEEDBACK = "CAPABILITY_FEEDBACK"


class EvidenceMetadata(Contract):
    """Trusted stored attribution, not model claims or semantic entailment."""

    evidence_ref: Reference
    owner_user_id: Text
    tenant_id: Text | None = None
    conversation_id: Reference | None = None
    kind: EvidenceKind
    immutable: bool
    source_refs: tuple[Reference, ...] = ()
