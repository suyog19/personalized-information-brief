"""Bounded communication meaning, not a second factual research outcome.

Support and permission are independently judged; code validates lineage only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import AwareDatetime, Field

from pib.core.snapshots import SnapshotProvenance
from pib.core.types import Contract, Reference

if TYPE_CHECKING:
    from pib.core.final_brief import BriefInput


class CommunicationStatement(Contract):
    finding_ref: Reference
    meaning: str = Field(min_length=1, max_length=8000)
    essential_qualifications: tuple[str, ...] = Field(max_length=20)
    assessment_refs: tuple[Reference, ...] = Field(min_length=1, max_length=20)


class PublicationSource(Contract):
    snapshot: SnapshotProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    observation_ref: Reference
    source_url: str
    source_title: str | None
    retrieved_at: AwareDatetime
    attribution_notice: str | None
    license_url: str | None
    source_mapping_url: str | None


class CommunicationMeaning(Contract):
    version: Literal["communication-meaning-v0.1"] = "communication-meaning-v0.1"
    need_ref: Reference
    status: Literal["READY", "SILENT", "BLOCKED"]
    statements: tuple[CommunicationStatement, ...] = Field(max_length=30)
    essential_qualifications: tuple[str, ...] = Field(max_length=40)
    unresolved_requirements: tuple[str, ...] = Field(max_length=20)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=40)
    # Private explanation; never part of the Composer projection or public output.
    blocked_reason: str | None = Field(default=None, min_length=1, max_length=2000)


def validate_meaning(input: BriefInput, meaning: CommunicationMeaning, selected: set[str]) -> None:
    """Exact lineage/completeness, never substring-based semantic equivalence."""
    meaning = CommunicationMeaning.model_validate_json(meaning.model_dump_json())
    refs = [s.finding_ref for s in meaning.statements]
    if len(refs) != len(set(refs)) or set(refs) != selected:
        raise ValueError("communication meaning must cover exactly complete SEND findings")
    if meaning.status != "READY" and (selected or meaning.statements):
        raise ValueError("noncommunicable meaning cannot send findings")
    if (meaning.status == "BLOCKED") != (meaning.blocked_reason is not None):
        raise ValueError("semantic blockage requires a private reason")
    findings = {f.finding_ref: f for f in input.outcome.findings}
    assessments = {a.assessment_ref: a for a in input.assessments}
    for statement in meaning.statements:
        finding = findings[statement.finding_ref]
        if (
            len(set(statement.assessment_refs)) != len(statement.assessment_refs)
            or not set(statement.assessment_refs) <= set(finding.assessment_refs)
            or not any(assessments[r].support == "SUPPORTED" for r in statement.assessment_refs)
        ):
            raise ValueError("communication statement lacks original supported assessment lineage")


def rendering_meaning(meaning: CommunicationMeaning) -> dict[str, object]:
    if meaning.status != "READY":
        raise ValueError("communication meaning is not renderable")
    return meaning.model_dump(mode="json", exclude={"basis_refs", "blocked_reason"})


def validate_research_gap_presence(input: BriefInput, meaning: CommunicationMeaning) -> None:
    """Requirement semantics v0.1: unanswered research is distinct from unsent communication.

    This enforces presence only. Independent review checks the actual meaning of
    paraphrases, completeness, permission and the referenced blocked obligation.
    """
    if bool(input.outcome.unmet_requirements) != bool(meaning.unresolved_requirements):
        raise ValueError(
            "communication meaning changes presence of unanswered research requirements"
        )
