from typing import Protocol

from pib.core.types import Reference
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence


class ConversationRepository(Protocol):
    """Authorize owner access and preserve original evidence; no Runtime tables.

    Append is idempotent by evidence_ref; mismatched reuse fails without overwrite.
    """

    async def append(self, principal: Principal, evidence: ConversationEvidence) -> None: ...
    async def get(
        self, principal: Principal, evidence_ref: Reference
    ) -> ConversationEvidence | None: ...
