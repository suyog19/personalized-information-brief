from typing import Protocol

from pib.core.canonicalization import CanonicalCommit, CanonicalIntent, CanonicalizationResult
from pib.core.types import Reference
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence, EvidenceMetadata


class ConversationRepository(Protocol):
    """Authorize owner access and preserve original evidence; no Runtime tables.

    Append is idempotent by evidence_ref; mismatched reuse fails without overwrite.
    """

    async def append(self, principal: Principal, evidence: ConversationEvidence) -> None: ...
    async def get(
        self, principal: Principal, evidence_ref: Reference
    ) -> ConversationEvidence | None: ...


class EvidenceMetadataPort(Protocol):
    """Resolve immutable source metadata under authenticated access.

    Unauthorized references may return None to conceal existence. Adapters may
    instead raise bounded PortError where policy permits distinct denials.
    Context sources must retain their source_refs; conversation bodies stay in
    ConversationRepository. This port does not perform semantic retrieval.
    """

    async def resolve(
        self, principal: Principal, evidence_ref: Reference
    ) -> EvidenceMetadata | None: ...


class CanonicalIntentRepository(Protocol):
    """Only validated acceptance commands may reach commit_next.

    In one atomic transaction: replay/conflict check BEFORE version comparison,
    compare expected version, allocate immutable next version, publish it together
    with fingerprint and receipt. Idempotency scope is tenant/user/conversation/key.
    Adapters translate failures to ControlError/PortError; no technical retries.
    Read methods must enforce the same owner/tenant isolation.
    """

    async def lookup_operation(
        self,
        principal: Principal,
        conversation_id: Reference,
        idempotency_key: Reference,
        request_fingerprint: str,
    ) -> CanonicalizationResult | None:
        """Look up a committed acceptance in the authenticated caller's scope.

        None means not found; a match returns the recorded receipt with replayed=True;
        a different fingerprint raises PortError with IDEMPOTENCY_CONFLICT. Never
        expose the conflicting receipt or another owner/tenant/conversation's record.
        The service must authorize before lookup. This read cannot reserve a key;
        commit_next must still atomically recheck replay/conflict and expected version.
        """
        ...

    async def commit_next(self, command: CanonicalCommit) -> CanonicalizationResult: ...
    async def current(
        self, principal: Principal, conversation_id: Reference
    ) -> CanonicalIntent | None: ...
    async def get_version(
        self, principal: Principal, conversation_id: Reference, version: int
    ) -> CanonicalIntent | None: ...
