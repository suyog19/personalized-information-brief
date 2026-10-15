"""Final communication contracts; deterministic gates do not claim semantic entailment."""

import hashlib
import json
from typing import Final, Literal

from pydantic import AwareDatetime, Field

from pib.core.canonicalization import CanonicalIntent
from pib.core.intent import IntentSemanticPayload
from pib.core.research import (
    Briefing,
    BriefingFinding,
    BriefText,
    CanonicalIntentLink,
    EvidenceAssessment,
    ResearchOutcome,
    SourceObservation,
    validate_briefing_references,
)
from pib.core.research_review import ResearchCompletion, validate_publication_review
from pib.core.types import Contract, Reference
from pib.core.world import WorldUpdate

COMPOSER_VERSION: Final = "brief-composer-v0.1"
COMPOSER_PROMPT: Final = "brief-composition-v0.1"
BRIEF_SCHEMA: Final = "final-brief-content-v0.1"
FIDELITY_VERSION: Final = "brief-fidelity-v0.3"


def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


class BriefInput(Contract):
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


class FinalBriefContent(Contract):
    title: BriefText
    summary: BriefBlock
    findings: tuple[BriefingFinding, ...] = Field(max_length=30)
    explanation: tuple[BriefBlock, ...] = Field(default=(), max_length=10)
    uncertainties: tuple[BriefText, ...] = Field(default=(), max_length=30)
    limitations: tuple[BriefText, ...] = Field(default=(), max_length=100)
    unresolved_requirements: tuple[BriefText, ...] = Field(default=(), max_length=20)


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


class BriefFidelityReview(FidelityResponse):
    review_ref: Reference
    version: Literal[
        "brief-fidelity-v0.1", "brief-fidelity-v0.2", "brief-fidelity-v0.3", "brief-fidelity-v0.4"
    ] = FIDELITY_VERSION
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    reviewed_at: AwareDatetime
    provider: Reference
    model: Reference


class CompositionAttempt(Contract):
    attempt: Literal[0, 1]
    operation_ref: Reference
    provider: Reference | None = None
    model: Reference | None = None
    content: FinalBriefContent | None = None
    fidelity: BriefFidelityReview | None = None
    withholding_reason: BriefText | None = None


class BriefComposition(Contract):
    composer_version: Literal["brief-composer-v0.1"] = COMPOSER_VERSION
    prompt_version: Literal["brief-composition-v0.1", "brief-composition-v0.2"] = COMPOSER_PROMPT
    schema_version: Literal["final-brief-content-v0.1"] = BRIEF_SCHEMA
    fidelity_version: Literal[
        "brief-fidelity-v0.1", "brief-fidelity-v0.2", "brief-fidelity-v0.3", "brief-fidelity-v0.4"
    ] = FIDELITY_VERSION
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    attempts: tuple[CompositionAttempt, ...] = Field(min_length=1, max_length=2)
    disposition: Literal["PUBLISHED", "WITHHELD"]


def composition_input(
    intent: CanonicalIntent,
    completion: ResearchCompletion,
    observations: tuple[SourceObservation, ...],
) -> BriefInput:
    disposition = validate_publication_review(
        intent, completion.proposal, observations, completion.review
    )
    if disposition == "WITHHELD" or disposition != completion.disposition:
        raise ValueError("research is not publication eligible")
    return BriefInput(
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


def fidelity_fingerprint(input: BriefInput, content: FinalBriefContent) -> str:
    return fingerprint([input.model_dump(mode="json"), content.model_dump(mode="json")])


def validate_fidelity_references(input: BriefInput, response: FidelityResponse) -> None:
    if response.verdict == "REJECT" and not response.objections:
        raise ValueError("fidelity rejection lacks a cited objection")
    known = {input.intent.canonical_ref, input.outcome.outcome_ref}
    known.update(item.finding_ref for item in input.outcome.findings)
    known.update(item.observation_ref for item in input.observations)
    for objection in response.objections:
        if not objection.context_refs or not set(objection.context_refs).issubset(known):
            raise ValueError("fidelity objection lacks known input citations")


def required_qualifications(input: BriefInput) -> tuple[set[str], set[str], set[str]]:
    uncertainty = {item.uncertainty for item in input.outcome.findings if item.uncertainty}
    limitations = set(input.outcome.limitations) | set(input.review_caveats)
    limitations.update(text for item in input.assessments for text in item.limitations)
    for change in input.change_context or ():
        uncertainty.add(change.uncertainty)
        limitations.update((change.applicability, change.temporal.qualification))
    return uncertainty, limitations, set(input.outcome.unmet_requirements)


def validate_content(input: BriefInput, content: FinalBriefContent) -> None:
    input = BriefInput.model_validate_json(input.model_dump_json())
    content = FinalBriefContent.model_validate_json(content.model_dump_json())
    if input.intent != input.outcome.intent:
        raise ValueError("composition intent differs from outcome")
    refs = {item.finding_ref for item in input.outcome.findings}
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
    # Empty refs only for an inconclusive outcome; semantic review verifies no facts invented.
    uncertainty, limitations, unmet = required_qualifications(input)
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
    if composition.input_fingerprint != fingerprint(input.model_dump(mode="json")):
        raise ValueError("composition input is stale")
    if [item.attempt for item in composition.attempts] != list(range(len(composition.attempts))):
        raise ValueError("composition attempts are not contiguous")
    last = composition.attempts[-1]
    if composition.disposition != "PUBLISHED" or last.content is None or last.fidelity is None:
        raise ValueError("composition withheld")
    validate_content(input, last.content)
    review = last.fidelity
    active_fidelity = (
        "brief-fidelity-v0.4" if input.change_context is not None else FIDELITY_VERSION
    )
    active_prompt = (
        "brief-composition-v0.2" if input.change_context is not None else COMPOSER_PROMPT
    )
    if composition.prompt_version != active_prompt:
        raise ValueError("composition prompt version is not active for this input")
    if composition.fidelity_version != active_fidelity or review.version != active_fidelity:
        raise ValueError("fidelity version is not active for new publication")
    validate_fidelity_references(input, review)
    if (
        review.input_fingerprint != fidelity_fingerprint(input, last.content)
        or review.reviewed_at < input.outcome.evaluated_at
        or review.verdict != "ACCEPT"
        or any(item.severity != "MINOR" for item in review.objections)
        or last.withholding_reason is not None
    ):
        raise ValueError("fidelity review veto or mismatch")
    return last.content
