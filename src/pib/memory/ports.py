from enum import StrEnum
from typing import Protocol

from pib.core.types import Contract, PositiveInt, Reference, Text
from pib.identity.ports import Principal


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


class ContextResult(Contract):
    evidence: tuple[ContextEvidence, ...]
    truncated: bool


class MemoryPort(Protocol):
    """Must authorize before reading and return only the bounded allowed subset."""

    async def lookup(self, principal: Principal, request: ContextRequest) -> ContextResult: ...
