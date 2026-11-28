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


class QualificationPart(Contract):
    text: str = Field(min_length=1, max_length=8000)
    scope: Literal["FINDINGS", "GLOBAL", "UNKNOWN"]
    finding_refs: tuple[Reference, ...] = Field(max_length=30)
    rationale: str = Field(min_length=1, max_length=1500)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=40)


class QualificationPartitionJudgment(Contract):
    qualification_ref: Reference
    scope: Literal["PARTITIONED"]
    parts: tuple[QualificationPart, ...] = Field(min_length=2, max_length=8)


class QualificationSpan(Contract):
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    scope: Literal["FINDINGS", "GLOBAL", "UNKNOWN"]
    finding_refs: tuple[Reference, ...] = Field(max_length=30)


class QualificationPartitionCoverage(Contract):
    qualification_ref: Reference
    scope: Literal["PARTITIONED"]
    parts: tuple[QualificationSpan, ...] = Field(min_length=2, max_length=8)


MECHANICAL_COVERAGE_VERSION: Literal["qualification-mechanical-coverage-v0.1"] = (
    "qualification-mechanical-coverage-v0.1"
)
MECHANICAL_COVERAGE_GUIDANCE = """
Authoritative qualification-mechanical-coverage-v0.1: spans are zero-based,
half-open Python Unicode code-point offsets into the exact qualification source.
Each span preserves the exact source substring, in order, without normalization.
Only gaps composed entirely of ASCII SPACE, TAB, CR or LF are permitted; these
separator characters carry no qualification wording. No other character may be
omitted, rewritten, reordered or duplicated. A validated mechanical_coverage result
establishes only this source coverage and structural provenance, NEVER semantic
independence, correct ownership/applicability, permission or publication eligibility.
Independent reviewers must assess full-source meaning, negation, shared predicates,
uncertainty, misleading clause separation, omitted conditions and user obligations.
Do not repeat established character-coverage checks or reject permitted separator
gaps as lost meaning. Reject any genuine semantic defect even with VALID coverage.
"""
_SEPARATORS = " \t\r\n"


class MechanicalQualificationCoverage(Contract):
    qualification_ref: Reference
    content_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_length: int = Field(ge=1)
    spans: tuple[QualificationSpan, ...]
    separator_gaps: tuple[tuple[int, int], ...]


class MechanicalCoverageResult(Contract):
    version: Literal["qualification-mechanical-coverage-v0.1"] = MECHANICAL_COVERAGE_VERSION
    status: Literal["VALID"] = "VALID"
    qualifications: tuple[MechanicalQualificationCoverage, ...]


def _validate_spans(text: str, parts: tuple[QualificationSpan, ...]) -> tuple[tuple[int, int], ...]:
    cursor = 0
    gaps = []
    for part in parts:
        if (
            not cursor <= part.start < part.end <= len(text)
            or text[cursor : part.start].strip(_SEPARATORS)
            or not text[part.start : part.end].strip(_SEPARATORS)
        ):
            raise ValueError("qualification spans overlap, omit or exceed source")
        if cursor < part.start:
            gaps.append((cursor, part.start))
        cursor = part.end
    if text[cursor:].strip(_SEPARATORS):
        raise ValueError("qualification spans omit source text")
    if cursor < len(text):
        gaps.append((cursor, len(text)))
    return tuple(gaps)


def project_partition(
    qualification: Qualification, judgment: QualificationPartitionJudgment
) -> QualificationPartitionCoverage:
    if judgment.qualification_ref != qualification.qualification_ref:
        raise ValueError("qualification partition has foreign source reference")
    cursor = 0
    spans = []
    for part in judgment.parts:
        while cursor < len(qualification.text) and qualification.text[cursor] in _SEPARATORS:
            cursor += 1
        if part.text != part.text.strip(_SEPARATORS) or not qualification.text.startswith(
            part.text, cursor
        ):
            raise ValueError("qualification parts alter or omit source text")
        spans.append(
            QualificationSpan(
                start=cursor,
                end=cursor + len(part.text),
                scope=part.scope,
                finding_refs=part.finding_refs,
            )
        )
        cursor += len(part.text)
    if qualification.text[cursor:].strip(_SEPARATORS):
        raise ValueError("qualification parts omit source text")
    return QualificationPartitionCoverage(
        qualification_ref=judgment.qualification_ref, scope="PARTITIONED", parts=tuple(spans)
    )


CatalogVersion = Literal["qualification-catalog-v0.2", "qualification-catalog-v0.3"]


def catalog(
    input: BriefInput, *, version: CatalogVersion = "qualification-catalog-v0.2"
) -> tuple[Qualification, ...]:
    if version not in {"qualification-catalog-v0.2", "qualification-catalog-v0.3"}:
        raise ValueError("unsupported qualification catalog version")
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
        add(
            "LIMITATION",
            text,
            input.outcome.outcome_ref,
            set(),
            version == "qualification-catalog-v0.2",
        )
    for text in input.review_caveats:
        add(
            "LIMITATION",
            text,
            input.research_review_ref,
            set(),
            version == "qualification-catalog-v0.2",
        )
    for update in input.change_context or ():
        add("UNCERTAINTY", update.uncertainty, update.identity_ref, set())
        for text in (update.applicability, update.temporal.qualification):
            add("LIMITATION", text, update.identity_ref, set())
    if len(rows) > 120:
        raise ValueError("qualification catalog bound exceeded; no clipping")
    return tuple(row for _, row in sorted(rows.items()))


def catalog_fingerprint(
    input: BriefInput, *, version: CatalogVersion = "qualification-catalog-v0.2"
) -> str:
    return hashlib.sha256(
        json.dumps(
            [q.model_dump(mode="json") for q in catalog(input, version=version)],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def validate_coverage(
    input: BriefInput,
    coverage: tuple[
        QualificationCoverage | QualificationPartitionCoverage | QualificationPartitionJudgment, ...
    ],
    *,
    authorized_context_refs: frozenset[str] = frozenset(),
    catalog_version: CatalogVersion = "qualification-catalog-v0.2",
) -> None:
    qualifications = {q.qualification_ref: q for q in catalog(input, version=catalog_version)}
    if len(coverage) != len(qualifications) or {c.qualification_ref for c in coverage} != set(
        qualifications
    ):
        raise ValueError("qualification coverage incomplete, duplicate or foreign")
    finding_refs = {f.finding_ref for f in input.outcome.findings}
    checks: list[tuple[Qualification, QualificationCoverage]] = []
    for c in coverage:
        q = qualifications[c.qualification_ref]
        if isinstance(c, (QualificationPartitionJudgment, QualificationPartitionCoverage)):
            projected = (
                project_partition(q, c) if isinstance(c, QualificationPartitionJudgment) else c
            )
            _validate_spans(q.text, projected.parts)
            # Reuse the same applicability and provenance checks for every part.
            for index, part in enumerate(projected.parts):
                fields = dict(
                    qualification_ref=c.qualification_ref,
                    scope=part.scope,
                    finding_refs=part.finding_refs,
                )
                replacement: QualificationCoverage
                if isinstance(c, QualificationPartitionJudgment):
                    original = c.parts[index]
                    replacement = QualificationJudgment.model_validate(
                        {
                            **fields,
                            "rationale": original.rationale,
                            "basis_refs": original.basis_refs,
                        }
                    )
                else:
                    replacement = QualificationCoverage.model_validate(fields)
                checks.append((q, replacement))
            continue
        checks.append((q, c))
    for q, item in checks:
        if (
            len(item.finding_refs) != len(set(item.finding_refs))
            or not set(item.finding_refs) <= finding_refs
        ):
            raise ValueError("qualification has foreign or duplicate finding scope")
        if item.scope == "FINDINGS":
            if (
                not item.finding_refs
                or q.global_required
                or not set(q.minimum_finding_refs) <= set(item.finding_refs)
            ):
                raise ValueError("qualification narrows protected applicability")
        elif item.finding_refs:
            raise ValueError("global/unknown qualification cannot assert selective scope")
        if isinstance(item, QualificationJudgment):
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
            if not set(item.basis_refs) <= known:
                raise ValueError("qualification rationale cites foreign basis")


def mechanical_coverage(
    input: BriefInput,
    coverage: tuple[
        QualificationCoverage | QualificationPartitionCoverage | QualificationPartitionJudgment, ...
    ],
    *,
    authorized_context_refs: frozenset[str] = frozenset(),
    catalog_version: CatalogVersion = "qualification-catalog-v0.2",
) -> MechanicalCoverageResult:
    """Trusted code produces this result before independent semantic judgment."""
    validate_coverage(
        input,
        coverage,
        authorized_context_refs=authorized_context_refs,
        catalog_version=catalog_version,
    )
    rows = {q.qualification_ref: q for q in catalog(input, version=catalog_version)}
    results = []
    for item in coverage:
        q = rows[item.qualification_ref]
        if isinstance(item, QualificationPartitionJudgment):
            spans = project_partition(q, item).parts
        elif isinstance(item, QualificationPartitionCoverage):
            spans = item.parts
        else:
            spans = (
                QualificationSpan(
                    start=0, end=len(q.text), scope=item.scope, finding_refs=item.finding_refs
                ),
            )
        results.append(
            MechanicalQualificationCoverage(
                qualification_ref=q.qualification_ref,
                content_sha256=hashlib.sha256(q.text.encode("utf-8")).hexdigest(),
                source_length=len(q.text),
                spans=spans,
                separator_gaps=_validate_spans(q.text, spans),
            )
        )
    return MechanicalCoverageResult(qualifications=tuple(results))


def retained_qualifications(
    input: BriefInput,
    coverage: tuple[QualificationCoverage | QualificationPartitionCoverage, ...],
    selected: set[str],
    *,
    catalog_version: CatalogVersion = "qualification-catalog-v0.2",
    omitted_historical_parts: frozenset[tuple[str, int]] = frozenset(),
) -> tuple[set[str], set[str], set[str]]:
    validate_coverage(input, coverage, catalog_version=catalog_version)
    by_ref = {c.qualification_ref: c for c in coverage}
    retained = []
    checked_omissions: set[tuple[str, int]] = set()
    for q in catalog(input, version=catalog_version):
        row = by_ref[q.qualification_ref]
        if isinstance(row, QualificationPartitionCoverage):
            omitted = {
                index for ref, index in omitted_historical_parts if ref == q.qualification_ref
            }
            if omitted:
                if (
                    q.global_required
                    or q.minimum_finding_refs
                    or not omitted < set(range(len(row.parts)))
                    or any(row.parts[index].scope == "FINDINGS" for index in omitted)
                ):
                    raise ValueError("historical omission narrows protected qualification coverage")
                checked_omissions.update((q.qualification_ref, index) for index in omitted)
            parts = [
                p
                for index, p in enumerate(row.parts)
                if index not in omitted
                and (p.scope != "FINDINGS" or selected.intersection(p.finding_refs))
            ]
            if omitted and not parts:
                raise ValueError("historical omission needs a retained qualification")
            if len(parts) == len(row.parts):
                retained.append((q.kind, q.text))
            else:
                retained.extend((q.kind, q.text[p.start : p.end]) for p in parts)
        elif row.scope != "FINDINGS" or selected.intersection(row.finding_refs):
            retained.append((q.kind, q.text))
    if checked_omissions != omitted_historical_parts:
        raise ValueError("historical omission lacks exact partition coverage")
    return (
        {text for kind, text in retained if kind == "UNCERTAINTY"},
        {text for kind, text in retained if kind == "LIMITATION"},
        set(input.outcome.unmet_requirements),
    )


def deferred_partition_texts(
    input: BriefInput,
    coverage: tuple[QualificationCoverage | QualificationPartitionCoverage, ...],
    selected: set[str],
    *,
    omitted_historical_parts: frozenset[tuple[str, int]] = frozenset(),
) -> set[str]:
    by_ref = {q.qualification_ref: q for q in catalog(input)}
    return {
        by_ref[row.qualification_ref].text[p.start : p.end]
        for row in coverage
        if isinstance(row, QualificationPartitionCoverage)
        for index, p in enumerate(row.parts)
        if (row.qualification_ref, index) in omitted_historical_parts
        or (p.scope == "FINDINGS" and not selected.intersection(p.finding_refs))
    }
