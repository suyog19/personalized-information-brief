"""Optional reviewer-remedy classification; never source or publication authority."""

import hashlib
import json
from typing import Literal

from pydantic import Field

from pib.core.research import SourceObservation
from pib.core.research_correction import research_correction_eligible
from pib.core.research_review import REPAIRABLE_RESEARCH_ISSUES, ResearchCompletion
from pib.core.types import Contract, Reference

REVIEW_REMEDY_VERSION: Literal["v0.1"] = "v0.1"
RemedyRoute = Literal["BLOCKED", "RETAINED_ONLY", "ACQUISITION_CANDIDATE"]
RemedyReason = Literal[
    "NOT_WITHHELD",
    "OPPORTUNITY_EXHAUSTED",
    "FOCUSED_SCOPE",
    "HARD_VETO",
    "NO_SUFFICIENCY",
    "NO_USEFUL_FINDING",
    "AMBIGUOUS_REMEDY",
    "RETAINED_REPRESENTATION",
    "MISSING_MATERIAL_EVIDENCE",
]


def remedy_fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


class ReviewRemedyDecision(Contract):
    version: Literal["v0.1"] = REVIEW_REMEDY_VERSION
    route: RemedyRoute
    reason: RemedyReason
    review_ref: Reference
    review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    requirement_refs: tuple[Reference, ...] = Field(default=(), max_length=40)


class ReviewRemedyCheckpoint(Contract):
    """Bind the existing original-completion store without duplicating its content."""

    decision: ReviewRemedyDecision
    original_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    observations_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    observation_refs: tuple[Reference, ...] = Field(max_length=40)
    revisions: int = Field(ge=0)
    gap_used: bool
    focused: bool
    model_calls: int = Field(ge=0)
    tool_calls: int = Field(ge=0)


def acquisition_requirement_refs(
    original: ResearchCompletion, decision: ReviewRemedyDecision
) -> tuple[str | None, ...]:
    """Exact aligned targets for this classified review, never legacy veto removal."""
    if (
        decision.route != "ACQUISITION_CANDIDATE"
        or decision.review_ref != original.review.assessment_ref
        or decision.review_fingerprint
        != remedy_fingerprint(original.review.model_dump(mode="json"))
        or original.review.sufficiency is None
    ):
        raise ValueError("acquisition targets lack original review binding")
    letters = decision.review_fingerprint.translate(
        str.maketrans("0123456789abcdef", "abcdefghijklmnop")
    )
    refs = tuple(
        f"gap:{letters}:{index}" for index, _ in enumerate(original.review.sufficiency.requirements)
    )
    eligible = {
        ref
        for ref, requirement in zip(refs, original.review.sufficiency.requirements, strict=True)
        if requirement.material and requirement.status in {"UNANSWERED", "UNINSPECTED"}
    }
    if (
        not decision.requirement_refs
        or len(set(decision.requirement_refs)) != len(decision.requirement_refs)
        or not set(decision.requirement_refs) <= eligible
    ):
        raise ValueError("acquisition target is not a retained review row")
    return tuple(ref if ref in decision.requirement_refs else None for ref in refs)


def classify_review_remedy(
    completion: ResearchCompletion,
    observations: tuple[SourceObservation, ...],
    *,
    revisions: int,
    gap_used: bool,
    focused: bool = False,
    qualified_gap: bool = False,
) -> ReviewRemedyDecision:
    """Classify validated reviewer fields; no prose classifier or new evidence claim.

    Current source/lifecycle/financial authority is checked by application guards.
    Cited identities prove a binding, not semantic entailment or repair success.
    """
    completion = ResearchCompletion.model_validate_json(completion.model_dump_json())
    review, proposal = completion.review, completion.proposal
    digest = remedy_fingerprint(review.model_dump(mode="json"))

    def decision(
        route: RemedyRoute, reason: RemedyReason, refs: tuple[str, ...] = ()
    ) -> ReviewRemedyDecision:
        return ReviewRemedyDecision(
            route=route,
            reason=reason,
            review_ref=review.assessment_ref,
            review_fingerprint=digest,
            requirement_refs=refs,
        )

    qualified = (
        qualified_gap
        and completion.disposition == review.publication_disposition == "QUALIFIED"
        and proposal.outcome.assessment == "PARTIAL"
        and review.verdict != "REJECT"
        and not any(i.severity in {"MATERIAL", "CRITICAL"} for i in review.issues)
    )
    if not qualified and (
        completion.disposition != "WITHHELD" or review.publication_disposition != "WITHHELD"
    ):
        return decision("BLOCKED", "NOT_WITHHELD")
    if revisions != 0 or gap_used:
        return decision("BLOCKED", "OPPORTUNITY_EXHAUSTED")
    if focused:
        return decision("BLOCKED", "FOCUSED_SCOPE")
    if any(
        i.severity == "CRITICAL" or i.category not in REPAIRABLE_RESEARCH_ISSUES
        for i in review.issues
    ) or any(c.judgment in {"DUPLICATE", "UNRESOLVED"} for c in review.continuity_checks or ()):
        return decision("BLOCKED", "HARD_VETO")
    audit = review.sufficiency
    if audit is None:
        return decision("BLOCKED", "NO_SUFFICIENCY")
    if audit.stopping == "UNASSESSABLE":
        return decision("BLOCKED", "AMBIGUOUS_REMEDY")
    if not proposal.outcome.findings:
        return decision("BLOCKED", "NO_USEFUL_FINDING")
    established = {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
    material = tuple(r for r in audit.requirements if r.material)
    missing = tuple(r for r in material if r.status not in established)
    if missing:
        if (
            (
                audit.stopping in {"LIMITED", "JUSTIFIED"}
                if qualified
                else audit.stopping == "PREMATURE"
            )
            and all(r.status in {"UNANSWERED", "UNINSPECTED"} for r in missing)
            and all(i.category == "coverage" for i in review.issues)
            and all(c.supported for c in audit.claims)
            and audit.summary_supported
            and audit.qualifications_preserved
            and all(r.reported_faithfully for r in material)
        ):
            # Review-bound identities are isolated from legacy gap projection.
            letters = digest.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
            refs = tuple(
                f"gap:{letters}:{index}"
                for index, r in enumerate(audit.requirements)
                if r.material and r.status not in established
            )
            return decision("ACQUISITION_CANDIDATE", "MISSING_MATERIAL_EVIDENCE", refs)
        return decision("BLOCKED", "AMBIGUOUS_REMEDY")
    if qualified:
        return decision("BLOCKED", "AMBIGUOUS_REMEDY")
    inspected = {o.observation_ref for o in observations if o.excerpt}
    findings = {f.finding_ref for f in proposal.outcome.findings}
    material_issues = tuple(i for i in review.issues if i.severity == "MATERIAL")
    audit_refs = {ref for r in material for ref in r.observation_refs}
    if (
        research_correction_eligible(review, revisions=revisions)
        and all(
            (
                (i.observation_refs and set(i.observation_refs) <= inspected)
                # Coverage objections can be carried by the structured audit. In
                # particular the reviewer adds an uncited coverage issue for a
                # PREMATURE audit. Never identify it by prose or drop the objection.
                or (
                    i.category == "coverage"
                    and not i.observation_refs
                    and bool(audit_refs)
                    and audit_refs <= inspected
                )
            )
            and set(i.finding_refs) <= findings
            for i in material_issues
        )
        and any(i.observation_refs for i in material_issues)
    ):
        return decision("RETAINED_ONLY", "RETAINED_REPRESENTATION")
    return decision("BLOCKED", "AMBIGUOUS_REMEDY")


def remedy_checkpoint(
    decision: ReviewRemedyDecision,
    original: ResearchCompletion,
    observations: tuple[SourceObservation, ...],
    *,
    revisions: int,
    gap_used: bool,
    focused: bool,
    model_calls: int,
    tool_calls: int,
) -> ReviewRemedyCheckpoint:
    return ReviewRemedyCheckpoint(
        decision=decision,
        original_fingerprint=remedy_fingerprint(original.model_dump(mode="json")),
        observations_fingerprint=remedy_fingerprint(
            [
                o.model_dump(mode="json")
                for o in sorted(observations, key=lambda o: o.observation_ref)
            ]
        ),
        observation_refs=tuple(o.observation_ref for o in observations),
        revisions=revisions,
        gap_used=gap_used,
        focused=focused,
        model_calls=model_calls,
        tool_calls=tool_calls,
    )
