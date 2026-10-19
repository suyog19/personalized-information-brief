"""Public independent sufficiency judgments, not private reasoning or new authority."""

from typing import Literal

from pydantic import Field

from pib.core.research import BriefText, ResearchPublication, SourceObservation
from pib.core.types import Contract, Reference

SUFFICIENCY_VERSION = "v0.1"


class RequirementCoverage(Contract):
    requirement: BriefText
    status: Literal[
        "ESTABLISHED",
        "REPORTING_OMISSION_ESTABLISHED",
        "UNANSWERED",
        "UNINSPECTED",
        "UNAVAILABLE",
        "CONFLICTED",
    ]
    material: bool
    reported_faithfully: bool
    observation_refs: tuple[Reference, ...] = Field(max_length=40)
    explanation: BriefText


class ClaimSupportReview(Contract):
    finding_ref: Reference
    supported: bool
    observation_refs: tuple[Reference, ...] = Field(max_length=40)
    explanation: BriefText


class SourceOriginReview(Contract):
    observation_refs: tuple[Reference, ...] = Field(min_length=1, max_length=40)
    common_origin: BriefText


class SufficiencyReview(Contract):
    """Reviewer independently reconstructs coverage; researcher declarations are not an oracle."""

    target: BriefText
    requirements: tuple[RequirementCoverage, ...] = Field(min_length=1, max_length=40)
    claims: tuple[ClaimSupportReview, ...] = Field(max_length=30)
    source_origins: tuple[SourceOriginReview, ...] = Field(max_length=40)
    summary_supported: bool
    qualifications_preserved: bool
    stopping: Literal["JUSTIFIED", "LIMITED", "PREMATURE", "UNASSESSABLE"]
    stopping_reason: BriefText


def validate_sufficiency_review(
    audit: SufficiencyReview,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
) -> None:
    """Check identity, inspected support and review completeness, never infer entailment."""
    audit = SufficiencyReview.model_validate_json(audit.model_dump_json())
    claims = [c.finding_ref for c in audit.claims]
    if len(set(claims)) != len(claims) or set(claims) != {
        f.finding_ref for f in proposal.outcome.findings
    }:
        raise ValueError("sufficiency review must assess every exact finding once")
    requirements = [r.requirement for r in audit.requirements]
    if len(set(requirements)) != len(requirements):
        raise ValueError("duplicate sufficiency requirement")
    sources = {o.observation_ref: o for o in observations}
    grouped = [ref for g in audit.source_origins for ref in g.observation_refs]
    if len(grouped) != len(set(grouped)):
        raise ValueError("observation cannot be counted in multiple source origins")
    if set(grouped) != {ref for ref, source in sources.items() if source.excerpt}:
        raise ValueError("sufficiency review must account for every inspected source origin")
    for refs in (
        *(r.observation_refs for r in audit.requirements),
        *(c.observation_refs for c in audit.claims),
        *(g.observation_refs for g in audit.source_origins),
    ):
        if not set(refs).issubset(sources):
            raise ValueError("sufficiency review has unknown observation references")
    for requirement in audit.requirements:
        if requirement.status in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"} and (
            not requirement.observation_refs
            or any(not sources[ref].excerpt for ref in requirement.observation_refs)
        ):
            raise ValueError("established coverage needs inspected evidence")
    for claim in audit.claims:
        if claim.supported and (
            not claim.observation_refs
            or any(not sources[ref].excerpt for ref in claim.observation_refs)
        ):
            raise ValueError("supported claim review needs inspected evidence")


def sufficiency_concerns(
    audit: SufficiencyReview, proposal: ResearchPublication
) -> tuple[str, ...]:
    """A contradictory ACCEPT label cannot override the reviewer's material judgments."""
    concerns = []
    for requirement in audit.requirements:
        if not requirement.material:
            continue
        if not requirement.reported_faithfully or (
            proposal.outcome.assessment == "SUFFICIENT"
            and requirement.status not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
        ):
            concerns.append(requirement.requirement + ": " + requirement.explanation)
    concerns.extend(c.explanation for c in audit.claims if not c.supported)
    if not audit.summary_supported:
        concerns.append("The independent review found the summary unsupported.")
    if not audit.qualifications_preserved:
        concerns.append("The independent review found material qualifications lost or distorted.")
    if audit.stopping == "PREMATURE":
        concerns.append(audit.stopping_reason)
    return tuple(concerns)
