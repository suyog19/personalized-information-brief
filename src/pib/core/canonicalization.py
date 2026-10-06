"""Deterministic authority result: separate from proposals and persistence mechanics."""

from enum import StrEnum
from typing import Literal

from pib.core.intent import IntentSemanticPayload
from pib.core.types import Contract, NonNegativeInt, PositiveInt, Reference, Text


class CanonicalReceipt(Contract):
    canonical_ref: Reference
    version: PositiveInt
    operation_ref: Reference


class CanonicalizationCode(StrEnum):
    UNSUPPORTED_SEMANTICS_VERSION = "UNSUPPORTED_SEMANTICS_VERSION"
    UNSUPPORTED_SCHEMA_VERSION = "UNSUPPORTED_SCHEMA_VERSION"
    INVALID_PROPOSAL = "INVALID_PROPOSAL"
    FIDELITY_REVIEW_NOT_PASS = "FIDELITY_REVIEW_NOT_PASS"
    FIDELITY_REVISION_MISMATCH = "FIDELITY_REVISION_MISMATCH"
    INVALID_SEMANTIC_COMBINATION = "INVALID_SEMANTIC_COMBINATION"
    BLOCKING_UNRESOLVED_ITEM = "BLOCKING_UNRESOLVED_ITEM"
    EVIDENCE_NOT_FOUND = "EVIDENCE_NOT_FOUND"
    EVIDENCE_NOT_AUTHORIZED = "EVIDENCE_NOT_AUTHORIZED"
    EVIDENCE_SCOPE_MISMATCH = "EVIDENCE_SCOPE_MISMATCH"
    SEMANTIC_AUTHORITY_INVALID = "SEMANTIC_AUTHORITY_INVALID"
    AUTHORIZATION_DENIED = "AUTHORIZATION_DENIED"
    STALE_CANONICAL_VERSION = "STALE_CANONICAL_VERSION"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    PERSISTENCE_UNAVAILABLE = "PERSISTENCE_UNAVAILABLE"


class FormationAttribution(Contract):
    agent_definition_version: Text
    agent_contract_version: Text
    prompt_version: Text
    schema_version: Text
    semantic_policy_version: Text
    proposal_revision: NonNegativeInt
    fidelity_reviewed_revision: NonNegativeInt


class Committer(Contract):
    user_id: Text
    tenant_id: Text | None = None


class AcceptedIntent(Contract):
    """Validator-produced candidate, supplied only to the acceptance repository."""

    conversation_id: Reference
    intent_semantics_version: Literal["v0.1"]
    semantic_payload: IntentSemanticPayload
    provenance_refs: tuple[Reference, ...]
    formation_attribution: FormationAttribution
    committed_by: Committer
    operation_ref: Reference
    authorization_policy_version: Text


class CanonicalIntent(AcceptedIntent):
    canonical_schema_version: Literal["v0.1"] = "v0.1"
    canonical_ref: Reference
    version: PositiveInt


class CanonicalCommit(Contract):
    """Single atomic acceptance command; not a generic persistence write."""

    accepted: AcceptedIntent
    expected_current_version: PositiveInt | None
    idempotency_key: Reference
    request_fingerprint: Text


class CanonicalizationResult(Contract):
    receipt: CanonicalReceipt
    replayed: bool
