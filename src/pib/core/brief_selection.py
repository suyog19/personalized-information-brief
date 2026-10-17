"""Content-free, versioned coverage for attention-selected briefing. Legacy stays intact."""

import hashlib
import json
from typing import Literal

from pydantic import Field

from pib.core.brief_qualifications import QualificationCoverage, QualificationPartitionCoverage
from pib.core.research import ResearchOutcome
from pib.core.types import Contract, Reference


class FindingCoverage(Contract):
    finding_ref: Reference
    action: Literal["SEND", "DEFER", "SUPPRESS", "RESEARCH", "BLOCK"]
    group_ref: Reference | None = Field(default=None, exclude_if=lambda value: value is None)


class BriefSelection(Contract):
    version: Literal[
        "brief-selection-v0.1",
        "brief-selection-v0.2",
        "brief-selection-v0.3",
        "brief-selection-v0.4",
    ] = "brief-selection-v0.1"
    qualification_catalog_version: Literal["qualification-catalog-v0.3"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    decision_ref: Reference
    context_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    outcome_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    communicate: bool
    coverage: tuple[FindingCoverage, ...] = Field(max_length=30)
    protected_finding_refs: tuple[Reference, ...] = Field(max_length=30)
    meaning_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda v: v is None
    )

    qualification_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    qualification_coverage: (
        tuple[QualificationPartitionCoverage | QualificationCoverage, ...] | None
    ) = Field(default=None, max_length=120, exclude_if=lambda value: value is None)

    @property
    def selected_refs(self) -> set[str]:
        return {c.finding_ref for c in self.coverage if c.action == "SEND"}


def validate_selection(outcome: ResearchOutcome, selection: BriefSelection) -> None:
    selection = BriefSelection.model_validate_json(selection.model_dump_json())
    digest = hashlib.sha256(
        json.dumps(
            outcome.model_dump(mode="json"),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    ).hexdigest()
    if (selection.version in {"brief-selection-v0.2", "brief-selection-v0.3"}) != (
        selection.qualification_fingerprint is not None
        and selection.qualification_coverage is not None
    ):
        raise ValueError("selection qualification version differs")
    if selection.version == "brief-selection-v0.1" and (
        selection.qualification_fingerprint is not None
        or selection.qualification_coverage is not None
    ):
        raise ValueError("legacy selection cannot carry new qualification authority")
    if (
        selection.qualification_catalog_version is not None
        and selection.version != "brief-selection-v0.3"
    ):
        raise ValueError("source-scope catalog requires selection v0.3")
    if selection.version != "brief-selection-v0.3" and any(
        isinstance(q, QualificationPartitionCoverage)
        for q in selection.qualification_coverage or ()
    ):
        raise ValueError("lossless qualification partitions require selection v0.3")
    refs = {f.finding_ref for f in outcome.findings}
    if (selection.version == "brief-selection-v0.4") != (selection.meaning_fingerprint is not None):
        raise ValueError("selection communication meaning version differs")
    if selection.version == "brief-selection-v0.4" and (
        selection.qualification_coverage is not None
        or selection.qualification_catalog_version is not None
    ):
        raise ValueError("semantic selection cannot carry fragment authority")
    if selection.outcome_fingerprint != digest:
        raise ValueError("selection evaluated outcome stale")
    if len(selection.coverage) != len(refs) or {c.finding_ref for c in selection.coverage} != refs:
        raise ValueError("selection does not exhaustively cover evaluated findings")
    protected = selection.selected_refs
    if selection.version == "brief-selection-v0.4" and not selection.communicate:
        protected = {c.finding_ref for c in selection.coverage if c.action == "BLOCK"}
    if not set(selection.protected_finding_refs).issubset(protected):
        raise ValueError("selection omits protected finding")
    if not selection.communicate and selection.selected_refs:
        raise ValueError("selection contradicts communication disposition")
