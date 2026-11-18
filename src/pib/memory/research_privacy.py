"""Research record guard that distinguishes typed opaque IDs from narrative text.

This does not change Agent #1's guard or claim semantic privacy classification.
Only known reference/hash fields can mask long hexadecimal segments. A literal
card, URL, query, excerpt, summary or credential assignment remains scanned.
"""

import math
import re
from typing import Any

from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data

_HEX_SEGMENT = re.compile(r"(?<![a-zA-Z0-9])[a-f0-9]{32,64}(?![a-zA-Z0-9])")
_SHA256 = re.compile(r"[a-f0-9]{64}")
_SELECTION_OPERATION_REFERENCE = re.compile(r"specialization:[a-f0-9]{64}")
_BRIEF_REFERENCE = re.compile(r"brf_[a-f0-9]{32}")
_OBSERVATION_REFERENCE = re.compile(r"(?:obs_[a-f0-9]{32}|source:[a-f0-9]{64})")
_ORIGINAL_REVIEW_REFERENCE = re.compile(
    r"res_[a-f0-9]{32}:research-action:[0-9]{1,3}(?::gap-baseline)?:review"
)
# These fields are software-computed integrity digests, not prose or
# model-authored instructions. Malformed values retain the ordinary strict scan.
_REVIEW_DIGESTS = frozenset(
    {
        "investigation_fingerprint",
        "personalization_context_fingerprint",
        "presentation_binding_fingerprint",
        "source_scope_fingerprints",
        "source_scopes_fingerprint",
        "policy_digest",
        # Application-computed, typed snapshot integrity fields; never prose.
        "release_sha256",
        "asset_sha256",
        # RemainingSequence and OutputCapacityPolicy produce these integrity
        # digests in application-owned resource events. Only a complete SHA256
        # is structural; cards, malformed values and narrative remain scanned.
        "scope_fingerprint",
        "plan_fingerprint",
        "funding_fingerprint",
        "capacity_policy_ref",
    }
)
_IDENTITIES = frozenset(
    {
        "operation_ref",
        "action_ref",
        "tool_operation_ref",
        "event_ref",
        "assessment_ref",
        "canonical_ref",
        "observation_ref",
        "finding_ref",
        "outcome_ref",
        "proposal_ref",
        "briefing_ref",
        "run_ref",
        "provider_response_ref",
        "content_sha256",
        "input_fingerprint",
        "affected_refs",
        "package_fingerprint",
        "research_review_fingerprint",
        "historical_context_fingerprint",
        "research_review_ref",
        "brief_ref",
        "review_ref",
        "review_refs",
        "context_refs",
        "evidence_refs",
        "basis_refs",
        "dialogue_fingerprint",
        "record_fingerprint",
        "assessment_refs",
        "observation_refs",
        "finding_refs",
        "citation_observation_refs",
        "identity_ref",
        "identity_refs",
        "candidate_ref",
        "duplicate_ref",
        "original_ref",
        "qualification_ref",
        "qualification_fingerprint",
        "origin_refs",
        "minimum_finding_refs",
        "checked_qualification_refs",
        "expected_qualification_refs",
        "proposed_signal_refs",
        "target_ref",
        "source_run_refs",
        "new_world_identity_refs",
        "origin_ref",
        # Attention typed references use the same opaque-hex rule. Literal cards,
        # credential assignments and narrative text remain scanned.
        "decision_ref",
        "need_ref",
        "commitment_ref",
        "feedback_ref",
        "tracking_ref",
        "edit_token",
        "context_fingerprint",
        "review_fingerprint",
        "request_fingerprint",
        "outcome_fingerprint",
        "operation_refs",
        "checked_refs",
        "protected_finding_refs",
        "personalization_refs",
        "policy_basis_refs",
        "correction_of",
        "replacement_candidate_ref",
        "snapshot_ref",
        "source_provenance_refs",
        "user_knowledge_refs",
        "group_ref",
        # C6 typed, integrity-checked references; narrative content is still scanned.
        "thread_ref",
        "turn_ref",
        "original_turn_ref",
        "child_ref",
        "focused_scope_ref",
        "focused_scope_fingerprint",
        "evaluator_fingerprint",
        "entry_ref",
        "source_ref",
        "dependency_refs",
        "receipt_fingerprints",
        "counterevidence_refs",
        "owner_scope",
        "interpretation_basis_refs",
    }
)


def _opaque_candidate(value: str, field: str) -> str:
    # This event value is copied from the retained original review. Recognize
    # only the complete application-issued operation shape, never free text.
    if field == "original_review_ref" and _ORIGINAL_REVIEW_REFERENCE.fullmatch(value):
        return "opaque-identity"
    # Competing evidence uses the same application-issued observation identities
    # as observation_ref. Only a whole generated reference is structural here;
    # malformed references, literal cards and reference-like prose remain strict.
    # Runtime generates this complete reference from the admitted selection context.
    # Prose, malformed references and literal credentials retain the strict scan.
    if field == "selection_operation_ref" and _SELECTION_OPERATION_REFERENCE.fullmatch(value):
        return "opaque-identity"
    if field == "competing_observation_refs" and _OBSERVATION_REFERENCE.fullmatch(value):
        return "opaque-identity"
    if field in _REVIEW_DIGESTS and _SHA256.fullmatch(value):
        return "opaque-identity"
    return _HEX_SEGMENT.sub("opaque-identity", value) if field in _IDENTITIES else value


def contains_research_secret_or_payment_data(value: Any, *, field: str = "") -> bool:
    if isinstance(value, str):
        # Historical brief lists come from authorized published records. Only
        # the complete generated identity is opaque; reference-like prose and
        # malformed values retain the ordinary conservative content scan.
        if field == "brief_refs" and _BRIEF_REFERENCE.fullmatch(value):
            return False
        candidate = _opaque_candidate(value, field)
        return contains_obvious_secret_or_payment_data(candidate)
    if isinstance(value, dict):
        return any(
            contains_obvious_secret_or_payment_data(str(key))
            or contains_research_secret_or_payment_data(item, field=str(key))
            for key, item in value.items()
        )
    if isinstance(value, (tuple, list)):
        return any(contains_research_secret_or_payment_data(item, field=field) for item in value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # Calculated telemetry decimals can contain a Luhn-valid fractional
        # digit sequence. Only typed numerical metrics get this treatment;
        # narrative strings and whole numeric card values remain scanned.
        if (
            isinstance(value, float)
            and math.isfinite(value)
            and field in {"cost_usd", "cost_reservation_usd", "latency_ms"}
        ):
            return contains_obvious_secret_or_payment_data(str(int(value)))
        return contains_obvious_secret_or_payment_data(str(value))
    return False


def mask_research_opaque_identities(value: Any, *, field: str = "") -> Any:
    """Keep typed ID context when rendering a bounded JSON-as-text preview.

    Call the guard on the full structure first. The original fingerprint and
    durable records retain exact identity; this preview explicitly abbreviates it.
    """
    if isinstance(value, str):
        return _opaque_candidate(value, field)
    if isinstance(value, dict):
        return {
            key: mask_research_opaque_identities(item, field=str(key))
            for key, item in value.items()
        }
    if isinstance(value, (tuple, list)):
        return [mask_research_opaque_identities(item, field=field) for item in value]
    return value
