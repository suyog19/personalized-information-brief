"""Exact qualification provenance and fail-closed scope coverage; no semantic scoring."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING, Literal

from pydantic import Field

from pib.core.types import Contract, Reference

if TYPE_CHECKING:
    from pib.core.final_brief import BriefInput


class Qualification(Contract):
    qualification_ref: Reference
    kind: Literal["UNCERTAINTY", "LIMITATION"]
    text: str = Field(min_length=1, max_length=8000)
    origin_refs: tuple[Reference, ...]
    minimum_finding_refs: tuple[Reference, ...]
    global_required: bool


class QualificationCoverage(Contract):
    """Content-free projection safe for existing immutable selection controls."""

    qualification_ref: Reference
    scope: Literal["FINDINGS", "GLOBAL", "UNKNOWN"]
    finding_refs: tuple[Reference, ...] = Field(max_length=30)


class QualificationJudgment(QualificationCoverage):
    """Private semantic rationale; never copied into publication controls."""

    rationale: str = Field(min_length=1, max_length=1500)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=40)


def catalog(input: BriefInput) -> tuple[Qualification, ...]:
    rows: dict[tuple[str, str], Qualification] = {}

    def add(
        kind: Literal["UNCERTAINTY", "LIMITATION"],
        text: str,
        origin: str,
        refs: set[str],
        globally: bool = False,
    ) -> None:
        if not text:
            return
        key = (kind, text)
        previous = rows.get(key)
        ref = hashlib.sha256(
            json.dumps(
                [input.outcome.run_ref, kind, text], ensure_ascii=False, separators=(",", ":")
            ).encode()
        ).hexdigest()
        rows[key] = Qualification(
            qualification_ref="atq_" + ref[:32],
            kind=kind,
            text=text,
            origin_refs=tuple(
                sorted({origin} | (set(previous.origin_refs) if previous else set()))
            ),
            minimum_finding_refs=tuple(
                sorted(refs | (set(previous.minimum_finding_refs) if previous else set()))
            ),
            global_required=globally or bool(previous and previous.global_required),
        )

    for finding in input.outcome.findings:
        add("UNCERTAINTY", finding.uncertainty or "", finding.finding_ref, {finding.finding_ref})
    for assessment in input.assessments:
        refs = {
            f.finding_ref
            for f in input.outcome.findings
            if assessment.assessment_ref in f.assessment_refs
        }
        for text in assessment.limitations:
            add("LIMITATION", text, assessment.assessment_ref, refs)
    for text in input.outcome.limitations:
        add("LIMITATION", text, input.outcome.outcome_ref, set(), True)
    for text in input.review_caveats:
        add("LIMITATION", text, input.research_review_ref, set(), True)
    for update in input.change_context or ():
        add("UNCERTAINTY", update.uncertainty, update.identity_ref, set())
        for text in (update.applicability, update.temporal.qualification):
            add("LIMITATION", text, update.identity_ref, set())
    if len(rows) > 120:
        raise ValueError("qualification catalog bound exceeded; no clipping")
    return tuple(row for _, row in sorted(rows.items()))


def catalog_fingerprint(input: BriefInput) -> str:
    return hashlib.sha256(
        json.dumps(
            [q.model_dump(mode="json") for q in catalog(input)],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def validate_coverage(
    input: BriefInput,
    coverage: tuple[QualificationCoverage, ...],
    *,
    authorized_context_refs: frozenset[str] = frozenset(),
) -> None:
    qualifications = {q.qualification_ref: q for q in catalog(input)}
    if len(coverage) != len(qualifications) or {c.qualification_ref for c in coverage} != set(
        qualifications
    ):
        raise ValueError("qualification coverage incomplete, duplicate or foreign")
    finding_refs = {f.finding_ref for f in input.outcome.findings}
    for c in coverage:
        q = qualifications[c.qualification_ref]
        if (
            len(c.finding_refs) != len(set(c.finding_refs))
            or not set(c.finding_refs) <= finding_refs
        ):
            raise ValueError("qualification has foreign or duplicate finding scope")
        if c.scope == "FINDINGS":
            if (
                not c.finding_refs
                or q.global_required
                or not set(q.minimum_finding_refs) <= set(c.finding_refs)
            ):
                raise ValueError("qualification narrows protected applicability")
        elif c.finding_refs:
            raise ValueError("global/unknown qualification cannot assert selective scope")
        if isinstance(c, QualificationJudgment):
            known = (
                set(q.origin_refs)
                | set(q.minimum_finding_refs)
                | {q.qualification_ref}
                | finding_refs
                | {o.observation_ref for o in input.observations}
                | {a.assessment_ref for a in input.assessments}
                | {w.identity_ref for w in input.change_context or ()}
                | {input.outcome.outcome_ref, input.outcome.run_ref, input.research_review_ref}
                | {input.intent.canonical_ref}
                | set(qualifications)
                | authorized_context_refs
            )
            if not set(c.basis_refs) <= known:
                raise ValueError("qualification rationale cites foreign basis")


def retained_qualifications(
    input: BriefInput, coverage: tuple[QualificationCoverage, ...], selected: set[str]
) -> tuple[set[str], set[str], set[str]]:
    validate_coverage(input, coverage)
    by_ref = {c.qualification_ref: c for c in coverage}
    retained = [
        q
        for q in catalog(input)
        if by_ref[q.qualification_ref].scope != "FINDINGS"
        or selected.intersection(by_ref[q.qualification_ref].finding_refs)
    ]
    return (
        {q.text for q in retained if q.kind == "UNCERTAINTY"},
        {q.text for q in retained if q.kind == "LIMITATION"},
        set(input.outcome.unmet_requirements),
    )
