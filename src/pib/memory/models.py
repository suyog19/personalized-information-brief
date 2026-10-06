from enum import StrEnum
from typing import Literal

from pib.core.types import Contract, PositiveInt, Reference, Text


class ContextKind(StrEnum):
    CONVERSATION = "CONVERSATION"
    PERSONAL_STATE = "PERSONAL_STATE"
    PRIOR_INTENT = "PRIOR_INTENT"


class ContextRequest(Contract):
    kind: ContextKind
    semantic_need: Text
    reason: Text
    candidate_refs: tuple[Reference, ...] = ()
    max_items: PositiveInt = 5


class ContextEvidence(Contract):
    evidence_ref: Reference
    kind: ContextKind
    original_expression: Text
    inferred: bool
    source_refs: tuple[Reference, ...]
    conversation_role: Literal["user", "assistant"] | None = None


class ContextResult(Contract):
    evidence: tuple[ContextEvidence, ...]
    truncated: bool
