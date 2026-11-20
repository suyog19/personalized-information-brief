"""Source-bound excerpts in a reviewed brief."""

from collections.abc import Iterable
from typing import Literal

from pydantic import Field

from pib.core.brief_selection import BriefSelection
from pib.core.research import (
    BriefText,
    EvidenceAssessment,
    Finding,
    SourceObservation,
)
from pib.core.types import Contract, Reference

QUOTATION_POLICY = "brief-quotation-india-demo-v0.1"
QUOTATION_DELIVERY_CAPABILITY = "brief-reviewed-quotation-delivery"
QUOTATION_DELIVERY_VERSION = "v0.1"


class DeliveryInstruction(Contract):
    """An independently reviewed instruction tied to factual findings."""

    kind: Literal["WORKING_EXAMPLE", "EXACT_SOURCE_EXAMPLE", "EXACT_QUOTATION"]
    finding_refs: tuple[Reference, ...] = Field(min_length=1, max_length=30)
    requirement_index: int | None = Field(ge=0)


class QuoteRequest(Contract):
    finding_ref: Reference
    assessment_ref: Reference


class BriefQuotation(Contract):
    finding_ref: Reference
    assessment_ref: Reference
    observation_ref: Reference
    text: BriefText
    basis: Literal["DISPLAY_GRANT", "INDIA_DEMO_FAIR_DEALING"]


class QuotationJudgment(Contract):
    assessment_ref: Reference
    verdict: Literal["ACCEPT", "REJECT"]
    purpose: Literal["PRIVATE_RESEARCH", "CRITICISM_OR_REVIEW"] | None
    work_title: BriefText
    work_ref: Reference
    author: BriefText | None
    reason: BriefText
    contains_computer_code: bool


def validate_quotation_judgments(
    quotes: tuple[BriefQuotation, ...],
    judgments: tuple[QuotationJudgment, ...],
    sources: Iterable[SourceObservation],
) -> None:
    """Require a separate decision for each exact proposed excerpt."""
    by_ref = {item.assessment_ref: item for item in judgments}
    if len(by_ref) != len(judgments) or by_ref.keys() != {quote.assessment_ref for quote in quotes}:
        raise ValueError("quotation review does not cover the proposed passages")
    uses: dict[str, list[str]] = {}
    work_by_source: dict[str, str] = {}
    work_by_text: dict[str, str] = {}
    by_source = {source.observation_ref: source for source in sources}
    for quote in quotes:
        judgment = by_ref[quote.assessment_ref]
        source = by_source.get(quote.observation_ref)
        if source is None or source.excerpt is None or quote.text not in source.excerpt:
            raise ValueError("quotation lacks its exact source observation")
        if (
            judgment.work_title not in {source.source_title, str(source.source_url)}
            and judgment.work_title not in source.excerpt
        ) or (
            judgment.author is not None
            and judgment.author not in source.excerpt
            and judgment.author not in (source.source_title or "")
        ):
            raise ValueError("quotation attribution is absent from its inspected source")
        if judgment.verdict != "ACCEPT":
            raise ValueError("independent review rejected a quotation")
        if quote.basis == "INDIA_DEMO_FAIR_DEALING" and (
            judgment.purpose is None or judgment.contains_computer_code
        ):
            raise ValueError("quotation is outside the pilot exception")
        if quote.basis == "INDIA_DEMO_FAIR_DEALING":
            work = judgment.work_ref
            normalized = " ".join(quote.text.casefold().split())
            if (
                work_by_source.setdefault(str(source.source_url), work) != work
                or work_by_text.setdefault(normalized, work) != work
            ):
                raise ValueError("same quotation work was counted more than once")
            uses.setdefault(work, []).append(quote.text)
    for excerpts in uses.values():
        if sum(len(s) for s in excerpts) > 400 or sum(len(s.split()) for s in excerpts) > 40:
            raise ValueError("quotation exceeds the pilot limit for the work")


def quotation_candidates(
    findings: Iterable[Finding],
    selection: BriefSelection,
    assessments: Iterable[EvidenceAssessment],
    sources: Iterable[SourceObservation],
    *,
    display_refs: frozenset[str],
    exception_refs: frozenset[str],
    delivery_instructions: tuple[DeliveryInstruction, ...] | None = None,
) -> tuple[BriefQuotation, ...]:
    """Only selected, supported, inspected passages can be proposed for release."""
    # None is the historical contract. An empty reviewed instruction set permits no quotes.
    selected_refs = set(selection.selected_refs)
    if delivery_instructions is not None:
        selected_refs = {
            ref
            for instruction in delivery_instructions
            if instruction.kind in {"EXACT_QUOTATION", "EXACT_SOURCE_EXAMPLE"}
            and set(instruction.finding_refs).issubset(selection.selected_refs)
            for ref in instruction.finding_refs
        }
    by_assessment = {item.assessment_ref: item for item in assessments}
    by_source = {item.observation_ref: item for item in sources}
    result = []
    for finding in findings:
        if finding.finding_ref not in selected_refs:
            continue
        for ref in finding.assessment_refs:
            item = by_assessment[ref]
            source = by_source[item.observation_ref]
            text = item.supporting_excerpt
            if item.support != "SUPPORTED" or not text or not source.excerpt:
                continue
            if text not in source.excerpt:
                continue
            basis: Literal["DISPLAY_GRANT", "INDIA_DEMO_FAIR_DEALING"]
            if item.observation_ref in display_refs:
                basis = "DISPLAY_GRANT"
            elif (
                item.observation_ref in exception_refs
                and source.snapshot is None
                and len(text) <= 400
                and len(text.split()) <= 40
                and len(text) < len(source.excerpt)
            ):
                basis = "INDIA_DEMO_FAIR_DEALING"
            else:
                continue
            result.append(
                BriefQuotation(
                    finding_ref=finding.finding_ref,
                    assessment_ref=ref,
                    observation_ref=item.observation_ref,
                    text=text,
                    basis=basis,
                )
            )
    return tuple(result)


def resolve_quotations(
    requests: tuple[QuoteRequest, ...], candidates: tuple[BriefQuotation, ...]
) -> tuple[BriefQuotation, ...]:
    by_pair = {(item.finding_ref, item.assessment_ref): item for item in candidates}
    quotes = []
    used: set[str] = set()
    for request in requests:
        quote = by_pair.get((request.finding_ref, request.assessment_ref))
        if quote is None or quote.assessment_ref in used:
            raise ValueError("quotation references an unavailable or repeated passage")
        used.add(quote.assessment_ref)
        quotes.append(quote)
    return tuple(quotes)
