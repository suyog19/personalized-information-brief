from typing import Protocol

from pib.core.types import Contract, Reference, Text
from pib.identity.ports import Principal


class ConversationEvidence(Contract):
    evidence_ref: Reference
    conversation_id: Reference
    original_expression: Text
    role: Text
    derived_from_refs: tuple[Reference, ...] = ()


class ConversationRepository(Protocol):
    """Authorize owner access and preserve original evidence; no Runtime tables.

    Append is idempotent by evidence_ref; mismatched reuse fails without overwrite.
    """

    async def append(self, principal: Principal, evidence: ConversationEvidence) -> None: ...
    async def get(
        self, principal: Principal, evidence_ref: Reference
    ) -> ConversationEvidence | None: ...
