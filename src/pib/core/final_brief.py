"""Final communication contracts; deterministic gates do not claim semantic entailment."""

import hashlib
import json
from typing import Final, Literal

from pydantic import AwareDatetime, Field

from pib.core.brief_qualifications import (
    catalog,
    catalog_fingerprint,
    deferred_partition_texts,
    mechanical_coverage,
    retained_qualifications,
)
from pib.core.brief_quotation import (
    BriefQuotation,
    DeliveryInstruction,
    QuotationJudgment,
    QuoteRequest,
    validate_quotation_judgments,
)
from pib.core.brief_selection import BriefSelection, validate_selection
from pib.core.canonicalization import CanonicalIntent
from pib.core.communication_meaning import CommunicationMeaning, PublicationSource, validate_meaning
from pib.core.intent import IntentSemanticPayload
from pib.core.research import (
    Briefing,
    BriefingFinding,
    BriefText,
    CanonicalIntentLink,
    EvidenceAssessment,
    ResearchOutcome,
    SourceObservation,
    SupportStatus,
    validate_briefing_references,
)
from pib.core.research_review import ResearchCompletion, validate_publication_review
from pib.core.types import Contract, Reference
from pib.core.world import WorldUpdate

COMPOSER_VERSION: Final = "brief-composer-v0.1"
COMPOSER_PROMPT: Final = "brief-composition-v0.1"
BRIEF_SCHEMA: Final = "final-brief-content-v0.1"
FIDELITY_VERSION: Final = "brief-fidelity-v0.3"
READER_COMPOSER_PROMPT: Final = "brief-composition-v0.13"
READER_FIDELITY_VERSION: Final = "brief-fidelity-v0.15"
READER_COMPOSITION_VERSIONS: Final = {
    "v0.1": (READER_COMPOSER_PROMPT, READER_FIDELITY_VERSION),
    "v0.2": ("brief-composition-v0.14", "brief-fidelity-v0.16"),
    "v0.3": ("brief-composition-v0.15", "brief-fidelity-v0.16"),
}
SELECTED_WRITING_VERSION: Final = "v0.1"
SELECTED_WRITING_PROMPT: Final = "brief-composition-v0.16"
QUOTED_WRITING_PROMPT: Final = "brief-composition-v0.17"
QUOTED_FIDELITY: Final = "brief-fidelity-v0.17"
QUOTED_RENDERING_SCHEMA: Final = "brief-rendering-response-v0.2"
INCREMENTAL_WRITING_VERSION: Final = "v0.3"
INCREMENTAL_WRITING_PROMPT: Final = "brief-composition-v0.18"
INCREMENTAL_FIDELITY: Final = "brief-fidelity-v0.18"


def selected_writing_profile(
    selection: BriefSelection | None, *, qualified_rendering: bool, admitted: str | None
) -> str | None:
    """Only the qualified selected-only contract has an admitted writing extension.

    Semantic meaning (selection v0.4) and historical rendering contracts retain
    their own instructions. Missing durable pins never inherit current defaults.
    """
    if (
        admitted in {SELECTED_WRITING_VERSION, "v0.2", INCREMENTAL_WRITING_VERSION}
        and qualified_rendering
        and selection is not None
        and selection.version in {"brief-selection-v0.2", "brief-selection-v0.3"}
    ):
        assert admitted is not None
        return "brief-selected-writing:" + admitted
    return None


def reader_version_for_prompt(prompt: str) -> str | None:
    return next(
        (pin for pin, pair in READER_COMPOSITION_VERSIONS.items() if pair[0] == prompt), None
    )


def presentation_binding(research_context_fingerprint: str) -> str:
    return fingerprint(["presentation-guidance-v0.1", research_context_fingerprint])


def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


class BriefInput(Contract):
    reviewed_investigation_summary: BriefText | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    delivery_instructions: tuple[DeliveryInstruction, ...] = Field(
        default=(), exclude_if=lambda v: not v, max_length=20
    )
    publication_sources: tuple[PublicationSource, ...] | None = Field(
        default=None, exclude_if=lambda v: v is None, max_length=40
    )
    change_context: tuple[WorldUpdate, ...] | None = Field(
        default=None, exclude_if=lambda value: value is None, max_length=12
    )
    intent: CanonicalIntentLink
    requirements: IntentSemanticPayload
    outcome: ResearchOutcome
    assessments: tuple[EvidenceAssessment, ...] = Field(max_length=600)
    observations: tuple[SourceObservation, ...] = Field(max_length=40)
    research_review_ref: Reference
    research_review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    eligibility: Literal["SUPPORTED", "QUALIFIED"]
    review_caveats: tuple[BriefText, ...] = Field(max_length=20)
    observed_through: AwareDatetime


class BriefBlock(Contract):
    text: BriefText
    finding_refs: tuple[Reference, ...] = Field(max_length=30)


class QualificationRendering(Contract):
    """Proposed expression of one immutable catalog entry, independently judged by Fidelity."""

    qualification_ref: Reference
    text: BriefText


class FinalBriefContent(Contract):
    title: BriefText
    summary: BriefBlock
    findings: tuple[BriefingFinding, ...] = Field(max_length=30)
    explanation: tuple[BriefBlock, ...] = Field(default=(), max_length=10)
    uncertainties: tuple[BriefText, ...] = Field(default=(), max_length=30)
    limitations: tuple[BriefText, ...] = Field(default=(), max_length=100)
    unresolved_requirements: tuple[BriefText, ...] = Field(default=(), max_length=20)


class QualifiedBriefContent(Contract):
    """New wire schema; legacy content/rendering schemas remain byte-for-byte stable."""

    content: FinalBriefContent
    qualification_renderings: tuple[QualificationRendering, ...] = Field(max_length=120)


class RenderingConflict(Contract):
    outcome: Literal["UNRENDERABLE"]
    package_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    affected_refs: tuple[Reference, ...] = Field(min_length=1, max_length=40)
    conflict: BriefText


class RenderedBrief(Contract):
    outcome: Literal["RENDERED"]
    package_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    content: FinalBriefContent


class RenderingResponse(Contract):
    result: RenderedBrief | RenderingConflict = Field(discriminator="outcome")


class QuotedRenderedBrief(RenderedBrief):
    quotations: tuple[QuoteRequest, ...] = Field(max_length=12)


class QuotedRenderingResponse(Contract):
    result: QuotedRenderedBrief | RenderingConflict = Field(discriminator="outcome")


def rendering_package(
    input: BriefInput,
    selection: BriefSelection,
    *,
    version: str = "brief-rendering-package-v0.1",
    quotes: tuple[BriefQuotation, ...] = (),
) -> dict[str, object]:
    """One immutable factual projection; private Attention reasons are not needed."""
    input = BriefInput.model_validate_json(input.model_dump_json())
    selection = BriefSelection.model_validate_json(selection.model_dump_json())
    if input.intent != input.outcome.intent:
        raise ValueError("rendering package intent differs from outcome")
    validate_selection(input.outcome, selection)
    if not selection.communicate or (
        not selection.selected_refs and input.outcome.findings and selection.incremental is None
    ):
        raise ValueError("rendering package requires selected communication")
    if selection.qualification_coverage is None:
        raise ValueError("rendering package requires reviewed qualification coverage")
    uncertainties, limitations, unmet = required_qualifications(input, selection)
    payload: dict[str, object] = {
        "version": "brief-rendering-package-v0.1",
        "approved_research": input.model_dump(mode="json"),
        "selection_coverage": selection.model_dump(mode="json"),
        "qualification_catalog": [
            q.model_dump(mode="json")
            for q in catalog(
                input,
                version=selection.qualification_catalog_version or "qualification-catalog-v0.2",
            )
        ],
        "mechanical_coverage": mechanical_coverage(
            input,
            selection.qualification_coverage,
            catalog_version=selection.qualification_catalog_version or "qualification-catalog-v0.2",
        ).model_dump(mode="json"),
        "required_uncertainties": sorted(uncertainties),
        "required_limitations": sorted(limitations),
        "unresolved_requirements": sorted(unmet),
    }
    if version in {
        "brief-rendering-package-v0.2",
        "brief-rendering-package-v0.4",
        "brief-rendering-package-v0.5",
    }:
        payload["version"] = version
        selected = [f for f in input.outcome.findings if f.finding_ref in selection.selected_refs]
        assessments = {a.assessment_ref: a for a in input.assessments}
        payload["authorized_rendering_context"] = {
            "intent": input.intent.model_dump(mode="json"),
            "outcome_ref": input.outcome.outcome_ref,
            "run_ref": input.outcome.run_ref,
            "selected_findings": [
                {
                    "finding_ref": f.finding_ref,
                    "claim": f.claim,
                    "citation_observation_refs": sorted(
                        {
                            assessments[a].observation_ref
                            for a in f.assessment_refs
                            if assessments[a].support == SupportStatus.SUPPORTED
                        }
                    ),
                }
                for f in selected
            ],
            "required_uncertainties": sorted(uncertainties),
            "required_limitations": sorted(limitations),
            "unresolved_requirements": sorted(unmet),
        }
        if version in {"brief-rendering-package-v0.4", "brief-rendering-package-v0.5"}:
            context = payload["authorized_rendering_context"]
            assert isinstance(context, dict)
            context["communication_scope"] = (
                "reviewed-selected-findings-with-approved-qualifications-v0.1"
            )
            if selection.incremental is not None:
                context["incremental_outcome"] = selection.incremental.kind
            if version == "brief-rendering-package-v0.5":
                context["quotation_candidates"] = [
                    {
                        "finding_ref": q.finding_ref,
                        "assessment_ref": q.assessment_ref,
                        "observation_ref": q.observation_ref,
                        "basis": q.basis,
                    }
                    for q in quotes
                ]
                context["delivery_instructions"] = selected_delivery_instructions(input, selection)
    elif version != "brief-rendering-package-v0.1":
        raise ValueError("unknown rendering package version")
    return {**payload, "package_fingerprint": fingerprint(payload)}


def composer_rendering_context(package: dict[str, object]) -> dict[str, object]:
    """Selected message only; full evidence is independently available to Fidelity.

    v0.4 explicitly includes reviewed applicable qualifications in that message.
    Neither their storage nor applicability permits unrelated/excluded claims;
    their support and compatibility still require independent review.
    """
    if package["version"] == "brief-rendering-package-v0.1":
        return package
    return {
        "version": package["version"],
        "package_fingerprint": package["package_fingerprint"],
        "authorized_rendering_context": package["authorized_rendering_context"],
    }


def selected_delivery_instructions(
    input: BriefInput, selection: BriefSelection
) -> list[dict[str, object]]:
    """Disclose instruction kinds and exact wording already present in the SEND set."""
    claims = {finding.finding_ref: finding.claim for finding in input.outcome.findings}
    result = []
    for instruction in input.delivery_instructions:
        refs = set(instruction.finding_refs)
        if not refs.issubset(selection.selected_refs):
            continue
        meaning = (
            input.requirements.requirements[instruction.requirement_index].meaning
            if instruction.requirement_index is not None
            else input.requirements.goal
        )
        item: dict[str, object] = {"kind": instruction.kind, "finding_refs": sorted(refs)}
        if meaning and any(meaning.text in claims[ref] for ref in refs):
            item["accepted_wording"] = meaning.text
        result.append(item)
    return result


def validate_rendering_conflict(
    input: BriefInput,
    selection: BriefSelection,
    conflict: RenderingConflict,
    *,
    version: str = "brief-rendering-package-v0.1",
    quotes: tuple[BriefQuotation, ...] = (),
) -> None:
    if (
        conflict.package_fingerprint
        != rendering_package(input, selection, version=version, quotes=quotes)[
            "package_fingerprint"
        ]
    ):
        raise ValueError("rendering conflict package mismatch")
    known = {input.intent.canonical_ref, input.outcome.outcome_ref}
    known.update(f.finding_ref for f in input.outcome.findings)
    known.update(o.observation_ref for o in input.observations)
    known.update(a.assessment_ref for a in input.assessments)
    known.update(
        q.qualification_ref
        for q in catalog(
            input, version=selection.qualification_catalog_version or "qualification-catalog-v0.2"
        )
    )
    if (
        len(set(conflict.affected_refs)) != len(conflict.affected_refs)
        or not set(conflict.affected_refs) <= known
    ):
        raise ValueError("rendering conflict has foreign or duplicate evidence references")
    if not conflict.conflict.strip():
        raise ValueError("rendering conflict requires specific explanation")


class FidelityObjection(Contract):
    severity: Literal["MINOR", "MATERIAL", "CRITICAL"]
    category: Literal["INVENTION", "OMISSION", "CITATION", "CERTAINTY", "PRESENTATION"]
    message: BriefText
    # Empty only when reading a historic v0.1 artifact. New reviews require citations.
    context_refs: tuple[Reference, ...] = Field(default=(), max_length=40)


class FidelityResponse(Contract):
    verdict: Literal["ACCEPT", "REJECT"]
    summary: BriefText
    objections: tuple[FidelityObjection, ...] = Field(default=(), max_length=30)


class QuotedFidelityResponse(FidelityResponse):
    quotation_judgments: tuple[QuotationJudgment, ...] = Field(max_length=12)


class BriefFidelityReview(FidelityResponse):
    review_ref: Reference
    version: Literal[
        "brief-fidelity-v0.1",
        "brief-fidelity-v0.2",
        "brief-fidelity-v0.3",
        "brief-fidelity-v0.4",
        "brief-fidelity-v0.5",
        "brief-fidelity-v0.6",
        "brief-fidelity-v0.7",
        "brief-fidelity-v0.8",
        "brief-fidelity-v0.9",
        "brief-fidelity-v0.10",
        "brief-fidelity-v0.11",
        "brief-fidelity-v0.12",
        "brief-fidelity-v0.13",
        "brief-fidelity-v0.14",
        "brief-fidelity-v0.15",
        "brief-fidelity-v0.16",
        "brief-fidelity-v0.17",
        "brief-fidelity-v0.18",
    ] = FIDELITY_VERSION
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    reviewed_at: AwareDatetime
    provider: Reference
    model: Reference


class CompositionAttempt(Contract):
    quotations: tuple[BriefQuotation, ...] = Field(
        default=(), exclude_if=lambda v: not v, max_length=12
    )
    quotation_judgments: tuple[QuotationJudgment, ...] = Field(
        default=(), exclude_if=lambda v: not v, max_length=12
    )
    qualification_renderings: tuple[QualificationRendering, ...] = Field(
        default=(), max_length=120, exclude_if=lambda value: not value
    )
    attempt: Literal[0, 1]
    operation_ref: Reference
    provider: Reference | None = None
    model: Reference | None = None
    content: FinalBriefContent | None = None
    fidelity: BriefFidelityReview | None = None
    withholding_reason: BriefText | None = None
    rendering_conflict: RenderingConflict | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class BriefComposition(Contract):
    presentation_binding_fingerprint: str | None = Field(
        default=None, exclude_if=lambda value: value is None, pattern=r"^[a-f0-9]{64}$"
    )
    application_veto: Literal["source-passage-release-v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    communication_meaning: CommunicationMeaning | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    selection: BriefSelection | None = Field(default=None, exclude_if=lambda value: value is None)
    composer_version: Literal["brief-composer-v0.1"] = COMPOSER_VERSION
    prompt_version: Literal[
        "brief-composition-v0.1",
        "brief-composition-v0.2",
        "brief-composition-v0.3",
        "brief-composition-v0.4",
        "brief-composition-v0.5",
        "brief-composition-v0.6",
        "brief-composition-v0.7",
        "brief-composition-v0.8",
        "brief-composition-v0.9",
        "brief-composition-v0.10",
        "brief-composition-v0.11",
        "brief-composition-v0.12",
        "brief-composition-v0.13",
        "brief-composition-v0.14",
        "brief-composition-v0.15",
        "brief-composition-v0.16",
        "brief-composition-v0.17",
        "brief-composition-v0.18",
    ] = COMPOSER_PROMPT
    schema_version: Literal[
        "final-brief-content-v0.1",
        "final-brief-content-v0.2",
        "selected-brief-content-v0.1",
        "selected-brief-content-v0.2",
        "selected-brief-content-v0.3",
        "brief-rendering-response-v0.1",
        "brief-rendering-response-v0.2",
    ] = BRIEF_SCHEMA
    fidelity_version: Literal[
        "brief-fidelity-v0.1",
        "brief-fidelity-v0.2",
        "brief-fidelity-v0.3",
        "brief-fidelity-v0.4",
        "brief-fidelity-v0.5",
        "brief-fidelity-v0.6",
        "brief-fidelity-v0.7",
        "brief-fidelity-v0.8",
        "brief-fidelity-v0.9",
        "brief-fidelity-v0.10",
        "brief-fidelity-v0.11",
        "brief-fidelity-v0.12",
        "brief-fidelity-v0.13",
        "brief-fidelity-v0.14",
        "brief-fidelity-v0.15",
        "brief-fidelity-v0.16",
        "brief-fidelity-v0.17",
        "brief-fidelity-v0.18",
    ] = FIDELITY_VERSION
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    attempts: tuple[CompositionAttempt, ...] = Field(min_length=1, max_length=2)
    disposition: Literal["PUBLISHED", "WITHHELD"]


def composition_input(
    intent: CanonicalIntent,
    completion: ResearchCompletion,
    observations: tuple[SourceObservation, ...],
    *,
    publication_sources: tuple[PublicationSource, ...] | None = None,
    include_delivery_instructions: bool = False,
    include_investigation_summary: bool = False,
) -> BriefInput:
    disposition = validate_publication_review(
        intent, completion.proposal, observations, completion.review
    )
    if disposition == "WITHHELD" or disposition != completion.disposition:
        raise ValueError("research is not publication eligible")
    return BriefInput(
        reviewed_investigation_summary=completion.review.summary
        if include_investigation_summary
        else None,
        delivery_instructions=(
            completion.review.delivery_instructions if include_delivery_instructions else ()
        ),
        publication_sources=publication_sources,
        change_context=(
            completion.proposal.world_knowledge.updates
            if completion.proposal.world_knowledge
            else None
        ),
        intent=completion.proposal.outcome.intent,
        requirements=intent.semantic_payload,
        outcome=completion.proposal.outcome,
        assessments=completion.proposal.assessments,
        observations=observations,
        research_review_ref=completion.review.assessment_ref,
        research_review_fingerprint=completion.review.input_fingerprint,
        eligibility=disposition,
        review_caveats=completion.review.caveats,
        observed_through=completion.proposal.briefing.observed_through,
    )


def fidelity_fingerprint(
    input: BriefInput,
    content: FinalBriefContent,
    selection: BriefSelection | None = None,
    *,
    qualification_renderings: tuple[QualificationRendering, ...] | None = None,
    presentation_binding_fingerprint: str | None = None,
    quotations: tuple[BriefQuotation, ...] = (),
) -> str:
    values: list[object] = [input.model_dump(mode="json"), content.model_dump(mode="json")]
    if selection is not None:
        values.append(selection.model_dump(mode="json"))
    if qualification_renderings is not None:
        values.append([r.model_dump(mode="json") for r in qualification_renderings])
    if presentation_binding_fingerprint is not None:
        values.append({"presentation_binding_fingerprint": presentation_binding_fingerprint})
    if quotations:
        values.append({"quotations": [quote.model_dump(mode="json") for quote in quotations]})
    return fingerprint(values)


def composition_fingerprint(
    input: BriefInput,
    selection: BriefSelection | None = None,
    *,
    presentation_binding_fingerprint: str | None = None,
) -> str:
    original = (
        fingerprint(input.model_dump(mode="json"))
        if selection is None
        else fingerprint([input.model_dump(mode="json"), selection.model_dump(mode="json")])
    )
    return (
        fingerprint([original, presentation_binding_fingerprint])
        if presentation_binding_fingerprint is not None
        else original
    )


def semantic_publication_sources(
    input: BriefInput, selection: BriefSelection
) -> tuple[PublicationSource, ...]:
    if input.publication_sources is None:
        raise ValueError("semantic publication requires exact source metadata")
    by_ref = {s.observation_ref: s for s in input.publication_sources}
    if len(by_ref) != len(input.publication_sources) or set(by_ref) != {
        o.observation_ref for o in input.observations
    }:
        raise ValueError("publication source metadata closure differs")
    for observation in input.observations:
        source = by_ref[observation.observation_ref]
        if (
            source.source_url != str(observation.source_url)
            or source.source_title != observation.source_title
            or source.retrieved_at != observation.retrieved_at
        ):
            raise ValueError("publication source metadata differs from observation")
    assessments = {a.assessment_ref: a for a in input.assessments}
    refs = {
        assessments[a].observation_ref
        for f in input.outcome.findings
        if f.finding_ref in selection.selected_refs
        for a in f.assessment_refs
        if assessments[a].support == SupportStatus.SUPPORTED
    }
    return tuple(by_ref[r] for r in sorted(refs))


def semantic_rendering_package(
    input: BriefInput, selection: BriefSelection, meaning: CommunicationMeaning
) -> dict[str, object]:
    validate_selection(input.outcome, selection)
    if selection.version != "brief-selection-v0.4" or not selection.communicate:
        raise ValueError("semantic rendering requires communicable selection v0.4")
    if fingerprint(meaning.model_dump(mode="json")) != selection.meaning_fingerprint:
        raise ValueError("reviewed communication meaning fingerprint differs")
    validate_meaning(input, meaning, selection.selected_refs)
    if meaning.status != "READY":
        raise ValueError("reviewed meaning is not READY")
    sources = semantic_publication_sources(input, selection)
    payload = {
        "version": "brief-rendering-package-v0.3",
        "approved_research": input.model_dump(mode="json"),
        "selection_coverage": selection.model_dump(mode="json"),
        "reviewed_communication_meaning": meaning.model_dump(mode="json"),
        "publication_sources": [s.model_dump(mode="json") for s in sources],
    }
    return {**payload, "package_fingerprint": fingerprint(payload)}


def validate_selected_content(
    input: BriefInput, content: FinalBriefContent, selection: BriefSelection
) -> None:
    validate_selection(input.outcome, selection)
    if not selection.communicate:
        raise ValueError("selection does not permit communication")
    # This is a separate versioned coverage path. The legacy validator remains
    # unchanged and still requires all findings of its entire evaluated input.
    selected = (
        input
        if selection.incremental is not None
        else BriefInput.model_validate(
            {
                **input.model_dump(),
                "outcome": {
                    **input.outcome.model_dump(),
                    "findings": tuple(
                        f
                        for f in input.outcome.findings
                        if f.finding_ref in selection.selected_refs
                    ),
                },
            }
        )
    )
    if selection.version == "brief-selection-v0.4":
        # New semantic path: reviewers establish preserved meaning, not exact strings.
        # Keep finding identity, complete SEND coverage and supported citation closure.
        _validate_content(selected, content, (set(), set(), set(content.unresolved_requirements)))
        return
    if selection.version in {"brief-selection-v0.2", "brief-selection-v0.3"}:
        qualifications = required_qualifications(input, selection)
        _validate_content(
            selected,
            content,
            qualifications,
            selected_refs=selection.selected_refs if selection.incremental is not None else None,
        )
        kept = qualifications[0] | qualifications[1]
        deferred = {q.text for q in catalog(input)} - kept
        if selection.qualification_coverage is not None:
            deferred.update(
                deferred_partition_texts(
                    input,
                    selection.qualification_coverage,
                    selection.selected_refs,
                    omitted_historical_parts=historical_omissions(selection),
                )
                - kept
            )
        if deferred.intersection((*content.uncertainties, *content.limitations)):
            raise ValueError("selected brief communicates a deferred qualification")
        return
    validate_content(selected, content)
    # Even omitted candidates cannot erase material qualifications/unmet needs.
    uncertainties, limitations, unmet = required_qualifications(input)
    if (
        not uncertainties.issubset(content.uncertainties)
        or not limitations.issubset(content.limitations)
        or set(content.unresolved_requirements) != unmet
    ):
        raise ValueError("selected brief omits complete-input qualifications")


def brief_basis_refs(brief: BriefInput, *, qualifications: bool = False) -> set[str]:
    """References explicitly supplied by authorized research/requirements, not semantic proof."""
    result: set[str] = set()

    def world_refs(update: WorldUpdate) -> None:
        result.add(update.identity_ref)
        result.update(update.evidence_refs)
        result.update(link.target_ref for link in update.links)

    result.update(
        (
            brief.intent.canonical_ref,
            brief.outcome.outcome_ref,
            brief.outcome.run_ref,
            brief.research_review_ref,
        )
    )
    result.update(f.finding_ref for f in brief.outcome.findings)
    for assessment in brief.assessments:
        result.update((assessment.assessment_ref, assessment.observation_ref))
        result.update(assessment.competing_observation_refs)
    for observation in brief.observations:
        result.update(
            (
                observation.observation_ref,
                observation.tool_operation_ref,
                str(observation.source_url),
            )
        )
        if observation.source_origin_ref:
            result.add(observation.source_origin_ref)
    for update in brief.change_context or ():
        world_refs(update)
    pending: list[object] = [brief.requirements.model_dump(mode="json")]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            result.update(ref for ref in value.get("evidence_refs", []) if isinstance(ref, str))
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    if qualifications:
        result.update(q.qualification_ref for q in catalog(brief))
    return result


def validate_fidelity_references(
    input: BriefInput,
    response: FidelityResponse,
    selection: BriefSelection | None = None,
    *,
    meaning: CommunicationMeaning | None = None,
    qualification_rendering: bool = False,
) -> None:
    if response.verdict == "REJECT" and not response.objections:
        raise ValueError("fidelity rejection lacks a cited objection")
    known = (
        {q.qualification_ref for q in catalog(input)}
        if selection
        and selection.version
        in {"brief-selection-v0.2", "brief-selection-v0.3", "brief-selection-v0.4"}
        else set()
    )
    known.update({input.intent.canonical_ref, input.outcome.outcome_ref})
    known.update(item.finding_ref for item in input.outcome.findings)
    known.update(item.observation_ref for item in input.observations)
    if qualification_rendering:
        known.update(q.qualification_ref for q in catalog(input))
    if meaning is not None:
        # A known policy/assessment citation is not permission or factual support.
        known.add(meaning.need_ref)
        known.update(brief_basis_refs(input, qualifications=True))
        if selection is not None and selection.version == "brief-selection-v0.4":
            known.add(selection.decision_ref)
    if selection is not None and selection.incremental is not None:
        known.update((selection.incremental.baseline_brief_ref, input.research_review_ref))
    for objection in response.objections:
        if not objection.context_refs or not set(objection.context_refs).issubset(known):
            raise ValueError("fidelity objection lacks known input citations")


def historical_omissions(selection: BriefSelection) -> frozenset[tuple[str, int]]:
    return frozenset(
        (part.qualification_ref, part.part_index)
        for part in (
            selection.incremental.omitted_historical_parts if selection.incremental else ()
        )
    )


def required_qualifications(
    input: BriefInput, selection: BriefSelection | None = None
) -> tuple[set[str], set[str], set[str]]:
    if selection and selection.version in {"brief-selection-v0.2", "brief-selection-v0.3"}:
        validate_selection(input.outcome, selection)
        if selection.incremental is not None:
            inspected = {o.observation_ref for o in input.observations if o.excerpt}
            if not set(selection.incremental.observation_refs) <= inspected:
                raise ValueError("incremental communication cites uninspected evidence")
            if not input.reviewed_investigation_summary:
                raise ValueError("incremental communication lacks independent research review")
        if selection.qualification_fingerprint != catalog_fingerprint(
            input, version=selection.qualification_catalog_version or "qualification-catalog-v0.2"
        ):
            raise ValueError("selection qualification catalog stale")
        assert selection.qualification_coverage is not None
        return retained_qualifications(
            input,
            selection.qualification_coverage,
            selection.selected_refs,
            catalog_version=selection.qualification_catalog_version or "qualification-catalog-v0.2",
            omitted_historical_parts=historical_omissions(selection),
        )
    uncertainty = {item.uncertainty for item in input.outcome.findings if item.uncertainty}
    limitations = set(input.outcome.limitations) | set(input.review_caveats)
    limitations.update(text for item in input.assessments for text in item.limitations)
    for change in input.change_context or ():
        uncertainty.add(change.uncertainty)
        limitations.update((change.applicability, change.temporal.qualification))
    return uncertainty, limitations, set(input.outcome.unmet_requirements)


def validate_content(
    input: BriefInput,
    content: FinalBriefContent,
    *,
    qualification_rendering: bool = False,
    renderings: tuple[QualificationRendering, ...] = (),
) -> None:
    required = required_qualifications(input)
    if qualification_rendering:
        rows = {q.qualification_ref: q for q in catalog(input)}
        rendered = {r.qualification_ref: r.text for r in renderings}
        if len(rendered) != len(renderings) or not set(rendered) <= rows.keys():
            raise ValueError("duplicate or foreign qualification rendering")
        replacements = {(rows[ref].kind, rows[ref].text): text for ref, text in rendered.items()}
        required = (
            {replacements.get(("UNCERTAINTY", text), text) for text in required[0]},
            {replacements.get(("LIMITATION", text), text) for text in required[1]},
            required[2],
        )
    elif renderings:
        raise ValueError("qualification rendering requires versioned independent Fidelity")
    _validate_content(input, content, required)


def _validate_content(
    input: BriefInput,
    content: FinalBriefContent,
    qualifications: tuple[set[str], set[str], set[str]],
    *,
    selected_refs: set[str] | None = None,
) -> None:
    input = BriefInput.model_validate_json(input.model_dump_json())
    content = FinalBriefContent.model_validate_json(content.model_dump_json())
    if input.intent != input.outcome.intent:
        raise ValueError("composition intent differs from outcome")
    refs = (
        {item.finding_ref for item in input.outcome.findings}
        if selected_refs is None
        else selected_refs
    )
    if {item.finding_ref for item in content.findings} != refs:
        raise ValueError("brief omits or invents findings")
    # Reuse passage and citation closure without relaxing the original research gate.
    validate_briefing_references(
        Briefing(
            briefing_ref="validation-only",
            outcome_ref=input.outcome.outcome_ref,
            run_ref=input.outcome.run_ref,
            intent=input.intent,
            title=content.title,
            summary=content.summary.text,
            findings=content.findings,
            observed_through=input.observed_through,
        ),
        input.outcome,
        input.assessments,
        input.observations,
    )
    if len(set(content.summary.finding_refs)) != len(content.summary.finding_refs):
        raise ValueError("duplicate summary finding reference")
    for block in (content.summary, *content.explanation):
        if not set(block.finding_refs).issubset(refs) or (refs and not block.finding_refs):
            raise ValueError("narrative lacks approved finding references")
    # When no findings are selected, independent review checks the outcome statement.
    uncertainty, limitations, unmet = qualifications
    if not uncertainty.issubset(content.uncertainties):
        raise ValueError("brief omits finding uncertainty")
    if not limitations.issubset(content.limitations):
        raise ValueError("brief omits material limitations")
    if set(content.unresolved_requirements) != unmet:
        raise ValueError("brief changes unresolved requirements")
    if input.observed_through < max(
        (item.retrieved_at for item in input.observations), default=input.observed_through
    ):
        raise ValueError("evidence cutoff predates sources")


def validate_composition(input: BriefInput, composition: BriefComposition) -> FinalBriefContent:
    composition = BriefComposition.model_validate_json(composition.model_dump_json())
    reader_version = reader_version_for_prompt(composition.prompt_version)
    if composition.input_fingerprint != composition_fingerprint(
        input,
        composition.selection,
        presentation_binding_fingerprint=composition.presentation_binding_fingerprint,
    ):
        raise ValueError("composition input is stale")
    if composition.presentation_binding_fingerprint is not None and (
        composition.selection is not None or reader_version is None
    ):
        raise ValueError("presentation binding requires the reader composition contract")
    if [item.attempt for item in composition.attempts] != list(range(len(composition.attempts))):
        raise ValueError("composition attempts are not contiguous")
    last = composition.attempts[-1]
    if any(attempt.rendering_conflict is not None for attempt in composition.attempts):
        raise ValueError("rendering conflict cannot authorize publication")
    if (
        composition.application_veto is not None
        or composition.disposition != "PUBLISHED"
        or last.content is None
        or last.fidelity is None
    ):
        raise ValueError("composition withheld")
    if composition.selection is None:
        validate_content(
            input,
            last.content,
            qualification_rendering=composition.prompt_version == "brief-composition-v0.12"
            or reader_version is not None,
            renderings=last.qualification_renderings,
        )
    else:
        if last.qualification_renderings:
            raise ValueError("selected rendering requires its existing reviewed coverage contract")
        if (
            composition.selection.incremental
            and composition.prompt_version != INCREMENTAL_WRITING_PROMPT
        ):
            raise ValueError("incremental selection requires incremental fidelity")
        validate_selected_content(input, last.content, composition.selection)
    review = last.fidelity
    if (
        composition.selection is not None
        and composition.selection.version == "brief-selection-v0.4"
    ):
        if composition.communication_meaning is None:
            raise ValueError("semantic composition lacks reviewed meaning")
        semantic_rendering_package(input, composition.selection, composition.communication_meaning)
        if (
            composition.prompt_version != "brief-composition-v0.10"
            or composition.schema_version != "brief-rendering-response-v0.1"
            or composition.fidelity_version != "brief-fidelity-v0.12"
            or review.version != "brief-fidelity-v0.12"
        ):
            raise ValueError("semantic composition versions differ")
        validate_fidelity_references(
            input, review, composition.selection, meaning=composition.communication_meaning
        )
        if (
            review.input_fingerprint
            != fidelity_fingerprint(input, last.content, composition.selection)
            or review.reviewed_at < input.outcome.evaluated_at
            or review.verdict != "ACCEPT"
            or any(o.severity != "MINOR" for o in review.objections)
            or last.withholding_reason is not None
        ):
            raise ValueError("independent semantic fidelity veto or mismatch")
        return last.content
    if composition.communication_meaning is not None:
        raise ValueError("legacy composition cannot carry semantic authority")
    qualified = composition.selection is not None and composition.selection.version in {
        "brief-selection-v0.2",
        "brief-selection-v0.3",
    }
    partitioned = (
        composition.selection is not None
        and composition.selection.version == "brief-selection-v0.3"
    )
    active_fidelity = (
        "brief-fidelity-v0.8"
        if composition.selection and composition.selection.qualification_catalog_version
        else "brief-fidelity-v0.7"
        if partitioned
        else "brief-fidelity-v0.6"
        if qualified
        else "brief-fidelity-v0.5"
        if composition.selection is not None
        else "brief-fidelity-v0.4"
        if input.change_context is not None
        else FIDELITY_VERSION
    )
    active_prompt = (
        "brief-composition-v0.6"
        if composition.selection and composition.selection.qualification_catalog_version
        else "brief-composition-v0.5"
        if partitioned
        else "brief-composition-v0.4"
        if qualified
        else "brief-composition-v0.3"
        if composition.selection is not None
        else "brief-composition-v0.2"
        if input.change_context is not None
        else COMPOSER_PROMPT
    )
    if partitioned and composition.prompt_version == "brief-composition-v0.7":
        active_prompt = "brief-composition-v0.7"
        active_fidelity = "brief-fidelity-v0.9"
    if qualified and composition.prompt_version == "brief-composition-v0.8":
        active_prompt = "brief-composition-v0.8"
        active_fidelity = "brief-fidelity-v0.10"
    if qualified and composition.prompt_version == "brief-composition-v0.9":
        active_prompt = "brief-composition-v0.9"
        active_fidelity = "brief-fidelity-v0.11"
    if qualified and composition.prompt_version in {
        "brief-composition-v0.11",
        SELECTED_WRITING_PROMPT,
        QUOTED_WRITING_PROMPT,
        INCREMENTAL_WRITING_PROMPT,
    }:
        active_prompt = composition.prompt_version
        active_fidelity = (
            QUOTED_FIDELITY
            if active_prompt == QUOTED_WRITING_PROMPT
            else INCREMENTAL_FIDELITY
            if active_prompt == INCREMENTAL_WRITING_PROMPT
            else "brief-fidelity-v0.13"
        )
    if composition.selection is None and composition.prompt_version == "brief-composition-v0.12":
        active_prompt = "brief-composition-v0.12"
        active_fidelity = "brief-fidelity-v0.14"
    if composition.selection is None and reader_version is not None:
        active_prompt, active_fidelity = READER_COMPOSITION_VERSIONS[reader_version]
    if composition.prompt_version != active_prompt:
        raise ValueError("composition prompt version is not active for this input")
    if composition.schema_version != (
        "final-brief-content-v0.2"
        if active_prompt == "brief-composition-v0.12" or reader_version is not None
        else QUOTED_RENDERING_SCHEMA
        if active_prompt == QUOTED_WRITING_PROMPT
        else "brief-rendering-response-v0.1"
        if active_prompt
        in {
            "brief-composition-v0.8",
            "brief-composition-v0.9",
            "brief-composition-v0.11",
            SELECTED_WRITING_PROMPT,
            INCREMENTAL_WRITING_PROMPT,
        }
        else "selected-brief-content-v0.3"
        if partitioned
        else "selected-brief-content-v0.2"
        if qualified
        else "selected-brief-content-v0.1"
        if composition.selection
        else BRIEF_SCHEMA
    ):
        raise ValueError("composition schema version does not match selection path")
    if composition.fidelity_version != active_fidelity or review.version != active_fidelity:
        raise ValueError("fidelity version is not active for new publication")
    if active_prompt == QUOTED_WRITING_PROMPT:
        validate_quotation_judgments(last.quotations, last.quotation_judgments, input.observations)
        cited = {
            item.finding_ref: set(item.citation_observation_refs) for item in last.content.findings
        }
        if any(q.observation_ref not in cited.get(q.finding_ref, set()) for q in last.quotations):
            raise ValueError("quotation lacks its finding's exact citation")
    elif last.quotations or last.quotation_judgments:
        raise ValueError("quotations require the admitted quotation profile")
    validate_fidelity_references(
        input,
        review,
        composition.selection,
        qualification_rendering=active_fidelity == "brief-fidelity-v0.14"
        or reader_version is not None,
    )
    if (
        review.input_fingerprint
        != fidelity_fingerprint(
            input,
            last.content,
            composition.selection,
            qualification_renderings=last.qualification_renderings
            if composition.prompt_version == "brief-composition-v0.12" or reader_version is not None
            else None,
            presentation_binding_fingerprint=composition.presentation_binding_fingerprint,
            quotations=last.quotations,
        )
        or review.reviewed_at < input.outcome.evaluated_at
        or review.verdict != "ACCEPT"
        or any(item.severity != "MINOR" for item in review.objections)
        or last.withholding_reason is not None
    ):
        raise ValueError("fidelity review veto or mismatch")
    return last.content
