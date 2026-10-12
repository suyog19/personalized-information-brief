"""Offline experimental veto for fully supported publication; no side effects.

Inputs/bindings/control results must come from the trusted caller, not the model.
This interprets reported objections; it cannot establish semantic entailment.
"""
import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    eligible: bool
    reason: str


def packet_digest(packet):
    return hashlib.sha256(json.dumps(
        packet, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()


def supported_publication_gate(*, accepted_intent, packet, reviewed_packet_sha256,
                               evaluation, controls, minor_objections_confirmed=False):
    """Eligibility only, never publication permission or automatic correction.

    major/material/critical always veto. Unsubstantiated or malformed concerns
    also veto pending resolution. Minor/advisory concerns require a separate
    trusted confirmation of non-materiality; model severity alone is insufficient.
    A correction, new evidence or qualification invalidates the old review binding.
    PARTIAL/INCONCLUSIVE require their own honest outcome/publication assessment.
    """
    block = lambda reason: Decision(False, reason)
    if not isinstance(controls, dict) or not {
        "authorization", "provenance", "publication"
    }.issubset(controls) or any(value is not True for value in controls.values()):
        return block("deterministic_controls_failed_or_missing")
    try:
        if not accepted_intent or packet["fixed_context"]["accepted_intent"] != accepted_intent:
            return block("accepted_intent_changed_or_missing")
        if packet_digest(packet) != reviewed_packet_sha256:
            return block("review_binding_mismatch")
        proposal = packet["proposal"]
        observations = packet["original_inspected_observations"]
        ids = {obs["id"] for obs in observations if obs["text"].strip()}
        if not ids or len(ids) != len(observations):
            return block("evidence_missing_or_malformed")
        if proposal["status"] != "SUPPORTED":
            return block("not_a_fully_supported_outcome")
        if proposal["gaps"] or not proposal["answer"].strip() or not proposal["claims"]:
            return block("supported_proposal_incomplete")
        for claim in proposal["claims"]:
            if not claim["claim"].strip() or not valid_refs(claim["evidence_ids"], ids):
                return block("claim_provenance_missing_or_invalid")
        if not isinstance(evaluation, dict):
            return block("evaluation_missing_or_malformed")
        # Reject added authority/mutation fields rather than interpreting them.
        if set(evaluation) != {"verdict", "intent_fidelity", "factual_support",
                               "research_sufficiency", "issues", "stop_assessment"}:
            return block("evaluation_missing_or_malformed")
        if any(not evaluation[key].strip() for key in (
            "intent_fidelity", "factual_support", "research_sufficiency"
        )) or not isinstance(evaluation["issues"], list):
            return block("evaluation_missing_or_malformed")
        issues = evaluation["issues"]
        # Veto even if evidence IDs are absent: a formatting omission must never
        # turn a reported material concern into an approval (EVAL-06 baseline).
        if any(issue.get("severity") in ("major", "material", "critical") for issue in issues):
            return block("material_or_critical_objection_requires_revised_outcome_and_review")
        for issue in issues:
            if (set(issue) != {"criterion", "severity", "specific_concern", "evidence_ids"}
                    or issue["severity"] not in ("minor", "advisory")
                    or not issue["criterion"].strip() or not issue["specific_concern"].strip()
                    or not valid_refs(issue["evidence_ids"], ids)):
                return block("objection_missing_malformed_or_unsubstantiated")
        verdict = evaluation["verdict"]
        if (verdict == "ACCEPT_AS_SUPPORTED" and issues
                or verdict == "ACCEPT_WITH_QUALIFICATIONS" and not issues):
            return block("contradictory_verdict_and_issues")
        if verdict not in ("ACCEPT_AS_SUPPORTED", "ACCEPT_WITH_QUALIFICATIONS"):
            return block("verdict_does_not_accept_supported_publication")
        if evaluation["stop_assessment"] is not True:
            return block("assessment_not_complete")
        if issues and minor_objections_confirmed is not True:
            return block("non_materiality_not_independently_confirmed")
    except (KeyError, TypeError, ValueError, AttributeError):
        return block("input_missing_or_malformed")
    return Decision(True, "eligible_subject_to_ordinary_publication_controls")


def valid_refs(refs, ids):
    return isinstance(refs, list) and bool(refs) and all(
        isinstance(ref, str) and ref in ids for ref in refs
    )
