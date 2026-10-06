from pib.core.types import Contract, Reference, Text


class ConversationEvidence(Contract):
    evidence_ref: Reference
    conversation_id: Reference
    original_expression: Text
    role: Text
    derived_from_refs: tuple[Reference, ...] = ()
