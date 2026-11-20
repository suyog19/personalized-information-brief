"""Independent assessment records and a conservative, non-semantic publication gate."""

import hashlib
import json
from typing import Literal

from pydantic import AwareDatetime, Field, model_validator

from pib.core.brief_quotation import DeliveryInstruction
from pib.core.canonicalization import CanonicalIntent
from pib.core.conversation import FocusedInvestigationScope
from pib.core.fulfilment import HistoricalResearchContext
from pib.core.research import (
    BriefText,
    ResearchAssessment,
    ResearchPublication,
    SourceObservation,
    SupportStatus,
    validate_briefing_references,
)
from pib.core.research_sufficiency import (
    SUFFICIENCY_VERSION,
    SufficiencyReview,
    sufficiency_concerns,
    validate_sufficiency_review,
)
from pib.core.types import Contract, Reference
from pib.core.world import validate_world_proposal

PublicationDisposition = Literal["SUPPORTED", "QUALIFIED", "WITHHELD"]


class ResearchReviewIssue(Contract):
    severity: Literal["MINOR", "MATERIAL", "CRITICAL"]
    category: BriefText
    summary: BriefText
    finding_refs: tuple[Reference, ...] = Field(default=(), max_length=30)
    observation_refs: tuple[Reference, ...] = Field(default=(), max_length=40)


class ResearchCheckpointReview(Contract):
    action_ref: Reference
    assessment: Literal["SATISFACTORY", "CONCERN", "UNASSESSABLE"]
    summary: BriefText


class ResearchReviewResponse(Contract):
    verdict: Literal["ACCEPT", "QUALIFY", "REJECT"]
    summary: BriefText
    issues: tuple[ResearchReviewIssue, ...] = Field(default=(), max_length=30)
    checkpoints: tuple[ResearchCheckpointReview, ...] = Field(default=(), max_length=40)
    caveats: tuple[BriefText, ...] = Field(default=(), max_length=20)


class ContinuityCheck(Contract):
    candidate_ref: Reference
    candidate_version: int = Field(ge=1)
    judgment: Literal["CONTINUES", "DISTINCT", "DUPLICATE", "UNRESOLVED", "NO_UPDATE_NEEDED"]
    proposed_signal_refs: tuple[Reference, ...] = Field(max_length=12)
    rationale: BriefText


class WorldResearchReviewResponse(ResearchReviewResponse):
    continuity_checks: tuple[ContinuityCheck, ...] = Field(max_length=24)


class ContinuityCheckV06(Contract):
    candidate_ref: Reference
    candidate_version: int = Field(ge=1)
    judgment: Literal[
        "CONTINUES",
        "DISTINCT",
        "DUPLICATE",
        "UNRESOLVED",
        "NO_UPDATE_NEEDED",
        "ACKNOWLEDGED_DUPLICATE",
    ]
    proposed_signal_refs: tuple[Reference, ...] = Field(max_length=12)
    rationale: BriefText


class HistoricalSignalDuplicate(Contract):
    """Independent, revisable judgment about two retained identities; no merge authority."""

    duplicate_ref: Reference
    duplicate_version: int = Field(ge=1)
    original_ref: Reference
    original_version: int = Field(ge=1)
    rationale: BriefText


class WorldResearchReviewResponseV06(ResearchReviewResponse):
    continuity_checks: tuple[ContinuityCheckV06, ...] = Field(max_length=24)
    historical_duplicates: tuple[HistoricalSignalDuplicate, ...] = Field(max_length=12)


class SufficiencyResearchReviewResponse(ResearchReviewResponse):
    sufficiency: SufficiencyReview


class SufficiencyWorldReviewResponse(WorldResearchReviewResponse):
    sufficiency: SufficiencyReview


class SufficiencyWorldReviewResponseV06(WorldResearchReviewResponseV06):
    sufficiency: SufficiencyReview


class IndependentResearchReview(ResearchReviewResponse):
    delivery_instructions: tuple[DeliveryInstruction, ...] = Field(
        default=(), exclude_if=lambda v: not v, max_length=20
    )
    evidence_isolation_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    quote_reconciliation_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    sufficiency: SufficiencyReview | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    sufficiency_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    investigation_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    focused_scope_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    personalization_context_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    assessment_ref: Reference
    assessment_version: Literal[
        "independent-research-review-v0.1",
        "independent-research-review-v0.2",
        "independent-research-review-v0.3",
        "independent-research-review-v0.4",
        "independent-research-review-v0.5",
        "independent-research-review-v0.6",
        "independent-research-review-v0.7",
        "independent-focused-research-review-v0.1",
    ]
    continuity_checks: tuple[ContinuityCheckV06, ...] | None = Field(
        default=None, max_length=24, exclude_if=lambda value: value is None
    )
    historical_duplicates: tuple[HistoricalSignalDuplicate, ...] | None = Field(
        default=None, max_length=12, exclude_if=lambda value: value is None
    )
    historical_context_fingerprint: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$", exclude_if=lambda value: value is None
    )
    input_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    assessed_at: AwareDatetime
    publication_disposition: PublicationDisposition

    @model_validator(mode="after")
    def historical_binding(self) -> "IndependentResearchReview":
        if (self.sufficiency_version is not None) != (self.sufficiency is not None) or (
            (self.sufficiency_version is not None) != (self.investigation_fingerprint is not None)
        ):
            raise ValueError("sufficiency version differs from review/context binding")
        if (self.assessment_version == "independent-focused-research-review-v0.1") != (
            self.focused_scope_fingerprint is not None
        ):
            raise ValueError("focused scope/review version binding differs")
        legacy = self.assessment_version == "independent-research-review-v0.1"
        if legacy != (self.historical_context_fingerprint is None):
            raise ValueError("review version differs from historical-context binding")
        if (
            self.assessment_version
            in {
                "independent-research-review-v0.5",
                "independent-research-review-v0.6",
                "independent-research-review-v0.7",
            }
        ) != (self.continuity_checks is not None):
            raise ValueError("review version differs from continuity binding")
        v06 = self.assessment_version in {
            "independent-research-review-v0.6",
            "independent-research-review-v0.7",
        }
        if v06 != (self.historical_duplicates is not None):
            raise ValueError("review version differs from historical-duplicate binding")
        if not v06 and any(
            c.judgment == "ACKNOWLEDGED_DUPLICATE" for c in self.continuity_checks or ()
        ):
            raise ValueError("legacy review cannot acknowledge historical duplicates")
        return self


# Explicit semantic categories; unknown or safety/integrity concerns fail closed.
RESEARCH_REVISION_VERSION = "v0.1"
REPAIRABLE_RESEARCH_ISSUES = frozenset(
    {
        "missing_reconciliation",
        "missing_factual_change",
        "missing_recognition",
        "coverage",
        "support",
        "unsupported_inference",
    }
)


def research_revision_allowed(
    review: IndependentResearchReview, *, revisions: int, remaining_actions: int
) -> bool:
    """One semantic correction, never an approval or a retry of a failed operation."""
    return (
        review.publication_disposition == "WITHHELD"
        and revisions == 0
        and remaining_actions > 1
        and bool(review.issues)
        and any(issue.severity == "MATERIAL" for issue in review.issues)
        and all(
            issue.severity != "CRITICAL" and issue.category in REPAIRABLE_RESEARCH_ISSUES
            for issue in review.issues
        )
        and not any(
            check.judgment in {"DUPLICATE", "UNRESOLVED"}
            for check in review.continuity_checks or ()
        )
    )


def review_history_fingerprint(context: tuple[HistoricalResearchContext, ...]) -> str:
    if len(context) > 3:
        raise ValueError("independent historical review context exceeds bounds")
    values = tuple(
        HistoricalResearchContext.model_validate_json(v.model_dump_json()) for v in context
    )
    if len({v.run_ref for v in values}) != len(values) or any(
        len(v.model_dump_json().encode("utf-8")) > 24000 for v in values
    ):
        raise ValueError("independent historical review context exceeds bounds")
    return hashlib.sha256(
        json.dumps(
            [v.model_dump(mode="json") for v in values],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()


class ResearchCompletion(Contract):
    """Evaluated domain outcome; storage and execution authority remain separate."""

    proposal: ResearchPublication
    review: IndependentResearchReview
    disposition: PublicationDisposition


def review_fingerprint(
    intent: CanonicalIntent,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
    *,
    historical_context_fingerprint: str | None = None,
    world_knowledge_available: bool = False,
    continuity_review: bool = False,
    continuity_review_version: Literal["v0.5", "v0.6", "v0.7"] = "v0.5",
    personalization_context_fingerprint: str | None = None,
    focused_scope: FocusedInvestigationScope | None = None,
    investigation_fingerprint: str | None = None,
    quote_reconciliation_fingerprint: str | None = None,
    evidence_isolation_fingerprint: str | None = None,
) -> str:
    payload = {
        "intent": intent.model_dump(mode="json"),
        "proposal": proposal.model_dump(mode="json"),
        "observations": [item.model_dump(mode="json") for item in observations],
    }
    if focused_scope is not None:
        payload["focused_scope"] = focused_scope.model_dump(mode="json")
    if investigation_fingerprint is not None:
        payload["sufficiency_version"] = SUFFICIENCY_VERSION
        payload["investigation_fingerprint"] = investigation_fingerprint
    if quote_reconciliation_fingerprint is not None:
        payload["quote_reconciliation_fingerprint"] = quote_reconciliation_fingerprint
    if evidence_isolation_fingerprint is not None:
        payload["evidence_isolation_fingerprint"] = evidence_isolation_fingerprint
    if historical_context_fingerprint is not None:
        payload["historical_context_fingerprint"] = historical_context_fingerprint
    if personalization_context_fingerprint is not None:
        payload["personalization_context_fingerprint"] = personalization_context_fingerprint
    if continuity_review:
        payload["world_review_capability"] = continuity_review_version
    elif world_knowledge_available:
        payload["world_review_capability"] = "v0.4"
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate_research_proposal(
    intent: CanonicalIntent,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
) -> None:
    # Revalidate values at ingress even when callers constructed a copied model.
    proposal = ResearchPublication.model_validate_json(proposal.model_dump_json())
    intent = CanonicalIntent.model_validate_json(intent.model_dump_json())
    observations = tuple(
        SourceObservation.model_validate_json(item.model_dump_json()) for item in observations
    )
    if (
        proposal.outcome.intent.canonical_ref != intent.canonical_ref
        or proposal.outcome.intent.canonical_version != intent.version
    ):
        raise ValueError("proposal differs from accepted intent")
    validate_briefing_references(
        proposal.briefing, proposal.outcome, proposal.assessments, observations
    )
    if proposal.world_knowledge is not None:
        validate_world_proposal(
            proposal.world_knowledge,
            {x.observation_ref for x in observations if x.excerpt},
            proposal.world_knowledge.context,
        )
    assessments = {item.assessment_ref: item for item in proposal.assessments}
    displayed = {item.finding_ref: item for item in proposal.briefing.findings}
    for finding in proposal.outcome.findings:
        item = displayed.get(finding.finding_ref)
        if item is None or item.text != finding.claim:
            raise ValueError("briefing must preserve every exact finding claim")
        if not any(
            assessments[ref].claim == finding.claim
            and assessments[ref].support == SupportStatus.SUPPORTED
            for ref in finding.assessment_refs
        ):
            raise ValueError("finding lacks supported assessment of exact claim")
        if any(assessments[ref].claim != finding.claim for ref in finding.assessment_refs):
            raise ValueError("finding assessment claims differ")
    limitations = set(proposal.outcome.limitations) | set(proposal.outcome.unmet_requirements)
    limitations.update(
        finding.uncertainty for finding in proposal.outcome.findings if finding.uncertainty
    )
    if not limitations.issubset(set(proposal.briefing.limitations)):
        raise ValueError("briefing omits material outcome limitations")


def review_disposition(
    proposal: ResearchPublication, review: ResearchReviewResponse
) -> PublicationDisposition:
    audit = getattr(review, "sufficiency", None)
    if audit is not None and sufficiency_concerns(audit, proposal):
        return "WITHHELD"
    if any(
        c.judgment in {"DUPLICATE", "UNRESOLVED"}
        for c in getattr(review, "continuity_checks", None) or ()
    ):
        return "WITHHELD"
    if review.verdict == "REJECT" or any(
        issue.severity in {"MATERIAL", "CRITICAL"} for issue in review.issues
    ):
        return "WITHHELD"
    if proposal.outcome.assessment == ResearchAssessment.SUFFICIENT:
        return "SUPPORTED" if review.verdict == "ACCEPT" else "WITHHELD"
    return "QUALIFIED"


def validate_publication_review(
    intent: CanonicalIntent,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
    review: IndependentResearchReview,
    *,
    historical_context: tuple[HistoricalResearchContext, ...] | None = None,
    world_knowledge_available: bool = False,
    continuity_review: bool = False,
    continuity_review_version: Literal["v0.5", "v0.6", "v0.7"] = "v0.5",
    focused_scope: FocusedInvestigationScope | None = None,
    investigation_fingerprint: str | None = None,
) -> PublicationDisposition:
    if focused_scope is not None:
        if (
            review.focused_scope_fingerprint != focused_scope.evaluator_fingerprint
            or review.assessment_version != "independent-focused-research-review-v0.1"
            or proposal.world_knowledge is not None
            or world_knowledge_available
            or continuity_review
            or focused_scope.fence.parent_intent != proposal.outcome.intent
        ):
            raise ValueError("focused research scope/authority differs")
    elif review.focused_scope_fingerprint is not None:
        raise ValueError("focused child review cannot approve parent research")
    validate_research_proposal(intent, proposal, observations)
    if (
        world_knowledge_available
        and not continuity_review
        and review.assessment_version != "independent-research-review-v0.4"
    ):
        raise ValueError("admitted knowledge capability needs independent omission review")
    if (
        continuity_review
        and review.assessment_version != f"independent-research-review-{continuity_review_version}"
    ):
        raise ValueError("admitted continuity capability needs independent continuity review")
    if proposal.world_knowledge and review.assessment_version not in {
        "independent-research-review-v0.3",
        "independent-research-review-v0.4",
        "independent-research-review-v0.5",
        "independent-research-review-v0.6",
        "independent-research-review-v0.7",
    }:
        raise ValueError("knowledge proposal needs independent knowledge criteria")
    review = IndependentResearchReview.model_validate_json(review.model_dump_json())
    if investigation_fingerprint is not None and (
        review.investigation_fingerprint != investigation_fingerprint
    ):
        raise ValueError("independent investigation context is stale or mismatched")
    if review.sufficiency is not None:
        validate_sufficiency_review(review.sufficiency, proposal, observations)
    if historical_context is not None and review.historical_context_fingerprint != (
        review_history_fingerprint(historical_context)
    ):
        raise ValueError("independent historical review context is stale or mismatched")
    if review.input_fingerprint != review_fingerprint(
        intent,
        proposal,
        observations,
        historical_context_fingerprint=review.historical_context_fingerprint,
        personalization_context_fingerprint=review.personalization_context_fingerprint,
        world_knowledge_available=review.assessment_version == "independent-research-review-v0.4",
        continuity_review=review.assessment_version
        in {
            "independent-research-review-v0.5",
            "independent-research-review-v0.6",
            "independent-research-review-v0.7",
        },
        continuity_review_version="v0.7"
        if review.assessment_version == "independent-research-review-v0.7"
        else "v0.6"
        if review.assessment_version == "independent-research-review-v0.6"
        else "v0.5",
        focused_scope=focused_scope,
        investigation_fingerprint=review.investigation_fingerprint,
        quote_reconciliation_fingerprint=review.quote_reconciliation_fingerprint,
        evidence_isolation_fingerprint=review.evidence_isolation_fingerprint,
    ):
        raise ValueError("independent review is stale or mismatched")
    if review.assessed_at < proposal.outcome.evaluated_at:
        raise ValueError("independent review predates proposal")
    if review.assessment_version in {
        "independent-research-review-v0.5",
        "independent-research-review-v0.6",
        "independent-research-review-v0.7",
    }:
        validate_continuity_checks(proposal, review)
    known_findings = {item.finding_ref for item in proposal.outcome.findings}
    known_observations = {item.observation_ref for item in observations}
    for issue in review.issues:
        if not set(issue.finding_refs).issubset(known_findings) or not set(
            issue.observation_refs
        ).issubset(known_observations):
            raise ValueError("review has unknown evidence references")
    disposition = review_disposition(proposal, review)
    finding_refs = {finding.finding_ref for finding in proposal.outcome.findings}
    for delivery in review.delivery_instructions:
        if (
            len(set(delivery.finding_refs)) != len(delivery.finding_refs)
            or not set(delivery.finding_refs).issubset(finding_refs)
            or (
                delivery.requirement_index is not None
                and delivery.requirement_index >= len(intent.semantic_payload.requirements)
            )
        ):
            raise ValueError(
                "delivery instruction does not bind to accepted requirements and findings"
            )
    if review.publication_disposition != disposition:
        raise ValueError("review disposition differs from deterministic gate")
    return disposition


def validate_continuity_checks(
    proposal: ResearchPublication, review: IndependentResearchReview
) -> None:
    """Require evaluated coverage, never infer whether two narratives are identical."""
    world = proposal.world_knowledge
    candidates = (
        {(c.update.identity_ref, c.revision) for c in world.context if c.update.kind == "SIGNAL"}
        if world
        else set()
    )
    signals = {u.identity_ref for u in world.updates if u.kind == "SIGNAL"} if world else set()
    checks = review.continuity_checks or ()
    reviewed = {(c.candidate_ref, c.candidate_version) for c in checks}
    if reviewed != candidates:
        raise ValueError("independent continuity candidate coverage missing or mismatched")
    # A relationship can only acknowledge retained Signal revisions, never a newly
    # allocated identity. No chains, cycles, competing originals or automatic rewrites.
    duplicates = {}
    for relation in review.historical_duplicates or ():
        duplicate = (relation.duplicate_ref, relation.duplicate_version)
        original = (relation.original_ref, relation.original_version)
        if duplicate not in candidates or original not in candidates or duplicate[0] == original[0]:
            raise ValueError("historical duplicate needs two distinct exact retained Signals")
        if duplicate in duplicates:
            raise ValueError("duplicate historical relationship")
        duplicates[duplicate] = original
    if {key[0] for key in duplicates} & {value[0] for value in duplicates.values()}:
        raise ValueError("historical duplicate chains or cycles are unresolved")
    for duplicate, original in duplicates.items():
        for check in checks:
            is_duplicate = (check.candidate_ref, check.candidate_version) == duplicate
            if is_duplicate and original[0] in check.proposed_signal_refs:
                if check.judgment not in {"ACKNOWLEDGED_DUPLICATE", "UNRESOLVED", "DUPLICATE"}:
                    raise ValueError("historical duplicate contradicts continuity comparison")
    compared: dict[tuple[str, int], set[str]] = {}
    groups = set()
    for check in checks:
        refs = set(check.proposed_signal_refs)
        candidate = (check.candidate_ref, check.candidate_version)
        group = (*candidate, tuple(sorted(refs)))
        if group in groups or refs & compared.get(candidate, set()):
            raise ValueError("duplicate or contradictory continuity comparisons")
        groups.add(group)
        if not refs.issubset(signals):
            raise ValueError("continuity review references unknown proposed Signal")
        if check.judgment == "ACKNOWLEDGED_DUPLICATE":
            acknowledged_original = duplicates.get(candidate)
            if acknowledged_original is None or refs != {acknowledged_original[0]}:
                raise ValueError("duplicate acknowledgment needs its exact historical relationship")
            if world is None or not any(
                u.identity_ref == acknowledged_original[0]
                and u.expected_version == acknowledged_original[1]
                for u in world.updates
            ):
                raise ValueError("duplicate acknowledgment needs exact original predecessor")
            if not any(
                (c.candidate_ref, c.candidate_version) == acknowledged_original
                and c.judgment == "CONTINUES"
                and set(c.proposed_signal_refs) == {acknowledged_original[0]}
                for c in checks
            ):
                raise ValueError("duplicate acknowledgment requires original Signal continuation")
        if check.judgment == "CONTINUES" and refs != {check.candidate_ref}:
            raise ValueError("continuity judgment does not preserve exact Signal identity")
        if check.judgment == "NO_UPDATE_NEEDED" and refs:
            raise ValueError("no-update judgment contradicts proposed Signal comparison")
        if check.judgment == "DISTINCT" and check.candidate_ref in refs:
            raise ValueError("exact Signal identity cannot be distinct from itself")
        compared.setdefault(candidate, set()).update(refs)
    if any(signals != compared.get(candidate, set()) for candidate in candidates):
        raise ValueError("independent continuity review omitted proposed Signal")
