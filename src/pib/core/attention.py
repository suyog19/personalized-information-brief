"""Attention v0.1: semantic judgments are proposals, never publication authority."""

from datetime import datetime
from typing import Final, Literal

from pydantic import (
    AwareDatetime,
    Field,
    JsonValue,
    ValidationInfo,
    field_validator,
    model_validator,
)

from pib.core.brief_qualifications import (
    QualificationCoverage,
    QualificationJudgment,
    QualificationPartitionJudgment,
    catalog,
    catalog_fingerprint,
    project_partition,
    validate_coverage,
)
from pib.core.brief_selection import (
    BriefSelection,
    FindingCoverage,
    IncrementalCommunication,
)
from pib.core.communication_meaning import (
    CommunicationMeaning,
    validate_meaning,
    validate_research_gap_presence,
)
from pib.core.final_brief import BriefInput, brief_basis_refs, required_qualifications
from pib.core.final_brief import fingerprint as fingerprint
from pib.core.fulfilment import HistoricalResearchContext
from pib.core.types import Contract, Reference
from pib.core.world import WorldRevision, WorldUpdate

ATTENTION_VERSION: Final = "attention-v0.1"
ATTENTION_REVIEW_VERSION: Final = "attention-review-v0.1"
Action = Literal["SEND", "DEFER", "SUPPRESS", "RESEARCH", "BLOCK"]
Novelty = Literal["NEW", "KNOWN", "CHANGED", "UNKNOWN"]

PERSONALIZATION_REFERENCE_AUTHORITY = (
    "Only IDs from this need's currently authorized advisory.narratives. "
    "Scoped feedback IDs are not narrative IDs; cite feedback in basis_refs. "
    "If no authorized narratives are supplied, personalization_refs must be empty."
)
USER_KNOWLEDGE_REFERENCE_AUTHORITY = (
    "Only currently authorized advisory narrative IDs supporting the user-novelty judgment; "
    "never scoped feedback IDs or publication/exposure IDs."
)
REFERENCE_OWNERSHIP_GUIDANCE = (
    "\nattention-reference-ownership-v0.1: personalization_refs: "
    + PERSONALIZATION_REFERENCE_AUTHORITY
    + " user_knowledge_refs: "
    + USER_KNOWLEDGE_REFERENCE_AUTHORITY
    + " Feedback retains its supplied brief/intent scope and exact feedback_ref in general "
    "basis_refs. It can support immediate scoped reassessment, never durable preference "
    "learning, factual evidence or proof of user knowledge. A feedback influence explanation "
    "does not require or permit a personalization_refs entry. Independently check each "
    "reference against its permitted source and reject a wrong authority kind with a cited "
    "material objection. Accept valid feedback-only reasoning with empty personal-reference "
    "fields and faithful alternative wording. Current authorization/retention governs "
    "narrative availability; never reconstruct unavailable, obsolete or revoked context.\n"
)


def candidate_ref(run_ref: str, finding_ref: str) -> str:
    return "atc_" + fingerprint([run_ref, finding_ref])[:32]


class AttentionNeed(Contract):
    """Only trusted application admission supplies policy, never model output.

    Missing accepted communication policy uses conservative legacy protection.
    The semantic need and all qualifications remain available to independent review.
    """

    tracking_ref: Reference
    edit_token: Reference
    brief: BriefInput
    occurrence_ref: Reference | None = None
    communication: Literal["REQUIRED", "OPTIONAL", "UNRESOLVED"] = "UNRESOLVED"
    permitted: bool = True
    protected_finding_refs: tuple[Reference, ...] | None = None
    advisory: dict[str, JsonValue] | None = None

    @property
    def need_ref(self) -> str:
        return "atn_" + fingerprint([self.brief.outcome.run_ref, self.tracking_ref])[:32]

    @property
    def protected(self) -> set[str]:
        findings = {f.finding_ref for f in self.brief.outcome.findings}
        return findings if self.protected_finding_refs is None else set(self.protected_finding_refs)

    @model_validator(mode="after")
    def coherent(self) -> "AttentionNeed":
        if not self.protected.issubset({f.finding_ref for f in self.brief.outcome.findings}):
            raise ValueError("attention protection references unknown finding")
        if self.communication == "UNRESOLVED" and self.protected_finding_refs is not None:
            raise ValueError("unresolved communication policy cannot relax legacy coverage")
        if self.advisory and self.advisory.get("authority") != "ADVISORY_ONLY":
            raise ValueError("personal context must be advisory")
        return self


class Exposure(Contract):
    brief_ref: Reference
    run_ref: Reference
    finding_refs: tuple[Reference, ...] = Field(max_length=30)
    published_at: AwareDatetime
    same_intent_version: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    # Opaque candidate associations; never model-authored finding prose or reading/comprehension.


class AttentionCommitment(Contract):
    commitment_ref: Reference
    tracking_ref: Reference
    canonical_ref: Reference
    canonical_version: int = Field(ge=1)
    edit_token: Reference
    candidate_ref: Reference
    decision_ref: Reference
    version: int = Field(ge=1)
    state: Literal["OPEN", "BLOCKED", "FULFILLED", "CANCELLED", "SUPERSEDED", "EXPIRED"]
    reconsider_at: AwareDatetime
    expires_at: AwareDatetime
    resolution: Literal[
        "PENDING", "PUBLISHED", "USER_CANCELLED", "VERSION_CHANGED", "RIGHTS_LOST", "EXPIRED"
    ] = "PENDING"
    publication_ref: Reference | None = None


class AttentionFeedback(Contract):
    feedback_ref: Reference
    brief_ref: Reference
    kind: Literal["RELEVANCE", "USEFULNESS", "CORRECTNESS"]
    expression: str = Field(min_length=1, max_length=2000)
    scope: Literal["BRIEF", "INTENT"] = "BRIEF"
    recorded_at: AwareDatetime


class AttentionContext(Contract):
    # Reuse the authorized history contract; absent on historical executions.
    historical_context: tuple[HistoricalResearchContext, ...] = Field(
        default=(), max_length=9, exclude_if=lambda value: not value
    )
    qualification_catalog_version: Literal["qualification-catalog-v0.3"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    version: Literal["attention-v0.1"] = ATTENTION_VERSION
    needs: tuple[AttentionNeed, ...] = Field(min_length=1, max_length=3)
    committed_world: tuple[WorldRevision, ...] = Field(default=(), max_length=12)
    exposures: tuple[Exposure, ...] = Field(default=(), max_length=60)
    exposure_complete: bool = False
    commitments: tuple[AttentionCommitment, ...] = Field(default=(), max_length=20)
    feedback: tuple[AttentionFeedback, ...] = Field(default=(), max_length=20)
    complete: bool = True
    epoch: int = Field(ge=0)
    assembled_at: AwareDatetime
    expires_at: AwareDatetime

    @model_validator(mode="after")
    def bounded(self) -> "AttentionContext":
        refs = [need.need_ref for need in self.needs]
        if len(refs) != len(set(refs)):
            raise ValueError("duplicate attention need")
        if sum(len(n.brief.outcome.findings) for n in self.needs) > 30:
            raise ValueError("attention candidate bound exceeded")
        if self.expires_at <= self.assembled_at:
            raise ValueError("attention context expired")
        if any(w.expires_at < self.expires_at for w in self.committed_world):
            raise ValueError("attention outlives committed world context")
        if len(self.model_dump_json().encode()) > 192000:
            raise ValueError("attention input exceeds byte bound")
        return self

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.model_dump(mode="json"))

    @property
    def candidates(self) -> dict[str, tuple[AttentionNeed, str]]:
        return {
            candidate_ref(n.brief.outcome.run_ref, f.finding_ref): (n, f.finding_ref)
            for n in self.needs
            for f in n.brief.outcome.findings
        }


class NeedAttention(Contract):
    need_ref: Reference
    communication: Literal["SEND", "SILENT", "BLOCKED"]
    importance: str = Field(min_length=1, max_length=2000)
    urgency: str = Field(min_length=1, max_length=2000)
    priority: str = Field(min_length=1, max_length=2000)
    rationale: str = Field(min_length=1, max_length=2000)
    personalization_influence: str = Field(min_length=1, max_length=2000)
    # Reference ownership is explicit in the versioned shared guidance. Keep the
    # historical wire schema unchanged for durable operation fingerprint replay.
    personalization_refs: tuple[Reference, ...] = Field(default=(), max_length=20)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=30)
    reconsider_at: AwareDatetime | None = None
    policy_status: Literal["UNCHANGED", "ASSESSED"] = "UNCHANGED"
    communication_obligation: Literal["REQUIRED", "OPTIONAL", "UNRESOLVED"] = "UNRESOLVED"
    protected_finding_refs: tuple[Reference, ...] = Field(default=(), max_length=30)
    policy_basis_refs: tuple[Reference, ...] = Field(default=(), max_length=30)


class CandidateAttention(Contract):
    candidate_ref: Reference
    action: Action
    world_novelty: Novelty
    knowledge_novelty: Novelty
    user_novelty: Novelty
    rationale: str = Field(min_length=1, max_length=2000)
    basis_refs: tuple[Reference, ...] = Field(min_length=1, max_length=30)
    group_ref: Reference | None = None
    reconsider_at: AwareDatetime | None = None
    correction_of: Reference | None = None
    user_knowledge_refs: tuple[Reference, ...] = Field(default=(), max_length=20)


class CommitmentResolution(Contract):
    commitment_ref: Reference
    action: Literal["RECONSIDER", "CANCEL", "SUPERSEDE"]
    rationale: str = Field(min_length=1, max_length=2000)
    replacement_candidate_ref: Reference | None = None
    reconsider_at: AwareDatetime


class AttentionProposal(Contract):
    summary: str = Field(min_length=1, max_length=4000)
    needs: tuple[NeedAttention, ...] = Field(min_length=1, max_length=3)
    candidates: tuple[CandidateAttention, ...] = Field(max_length=30)
    commitments: tuple[CommitmentResolution, ...] = Field(max_length=20)


class AttentionProposalV02(AttentionProposal):
    qualification_coverage: tuple[QualificationJudgment, ...] = Field(max_length=120)


class AttentionProposalV03(AttentionProposal):
    qualification_coverage: tuple[QualificationPartitionJudgment | QualificationJudgment, ...] = (
        Field(max_length=120)
    )


class IncrementalNeedAttention(NeedAttention):
    incremental: IncrementalCommunication | None


class IncrementalAttentionProposal(AttentionProposalV03):
    needs: tuple[IncrementalNeedAttention, ...] = Field(min_length=1, max_length=3)


class AttentionProposalV04(AttentionProposal):
    communication_meanings: tuple[CommunicationMeaning, ...] = Field(min_length=1, max_length=3)


class AttentionObjection(Contract):
    severity: Literal["MINOR", "MATERIAL", "CRITICAL"]
    category: Literal[
        "OBLIGATION",
        "OMISSION",
        "NOVELTY",
        "URGENCY",
        "CONSOLIDATION",
        "PRIVACY",
        "DEFERRAL",
        "CONTEXT",
        "RELEVANCE",
    ]
    message: str = Field(min_length=1, max_length=2000)
    context_refs: tuple[Reference, ...] = Field(min_length=1, max_length=30)


class AttentionReview(Contract):
    verdict: Literal["ACCEPT", "REJECT"]
    summary: str = Field(min_length=1, max_length=4000)
    checked_refs: tuple[Reference, ...] = Field(max_length=80)
    objections: tuple[AttentionObjection, ...] = Field(max_length=30)


class AttentionReviewV02(AttentionReview):
    checked_qualification_refs: tuple[Reference, ...] = Field(max_length=120)


class AttentionReviewV03(AttentionReviewV02):
    pass


class AttentionReviewV04(AttentionReviewV02):
    checked_meaning_refs: tuple[Reference, ...] = Field(min_length=1, max_length=3)


class AttentionDecision(Contract):
    qualification_catalog_version: Literal["qualification-catalog-v0.3"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    version: Literal["attention-v0.1", "attention-v0.2", "attention-v0.3", "attention-v0.4"] = (
        ATTENTION_VERSION
    )
    review_version: Literal[
        "attention-review-v0.1",
        "attention-review-v0.2",
        "attention-review-v0.3",
        "attention-review-v0.4",
        "attention-review-v0.5",
        "attention-review-v0.6",
    ] = ATTENTION_REVIEW_VERSION
    decision_ref: Reference
    context_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    proposal: (
        AttentionProposalV04
        | IncrementalAttentionProposal
        | AttentionProposalV03
        | AttentionProposalV02
        | AttentionProposal
    )
    review: AttentionReviewV04 | AttentionReviewV03 | AttentionReviewV02 | AttentionReview
    operation_refs: tuple[Reference, Reference]
    provider_models: tuple[Reference, Reference]
    decided_at: AwareDatetime
    personalized: bool = False

    @field_validator("proposal", mode="before")
    @classmethod
    def parse_versioned_proposal(cls, value: object, info: ValidationInfo) -> AttentionProposal:
        version = info.data.get("version", ATTENTION_VERSION)
        if isinstance(value, AttentionProposal):
            value = value.model_dump(mode="json")
        needs = value.get("needs") if isinstance(value, dict) else None
        kind = (
            AttentionProposalV04
            if version == "attention-v0.4"
            else IncrementalAttentionProposal
            if version == "attention-v0.3"
            and isinstance(needs, (list, tuple))
            and any(isinstance(need, dict) and "incremental" in need for need in needs)
            else AttentionProposalV03
            if version == "attention-v0.3"
            else AttentionProposalV02
            if version == "attention-v0.2"
            else AttentionProposal
        )
        return kind.model_validate(value)

    @field_validator("review", mode="before")
    @classmethod
    def parse_versioned_review(cls, value: object, info: ValidationInfo) -> AttentionReview:
        version = info.data.get("review_version", ATTENTION_REVIEW_VERSION)
        kind = (
            AttentionReviewV04
            if version
            in {"attention-review-v0.4", "attention-review-v0.5", "attention-review-v0.6"}
            else AttentionReviewV03
            if version == "attention-review-v0.3"
            else AttentionReviewV02
            if version == "attention-review-v0.2"
            else AttentionReview
        )
        if isinstance(value, AttentionReview):
            value = value.model_dump(mode="json")
        return kind.model_validate(value)


def attention_refs(context: AttentionContext) -> set[str]:
    return {
        *(n.need_ref for n in context.needs),
        *context.candidates,
        *(c.commitment_ref for c in context.commitments),
    }


def effective_attention_policy(
    need: AttentionNeed, judgment: NeedAttention
) -> tuple[str, set[str]]:
    """Reviewed operational interpretation cannot relax already accepted controls.

    Natural-language interpretation is semantic work, not keyword policy code.
    Missing/unresolved assessment retains conservative legacy protection.
    """
    if judgment.policy_status == "ASSESSED":
        if not judgment.policy_basis_refs or set(judgment.policy_basis_refs) != {
            need.brief.intent.canonical_ref
        }:
            raise ValueError("attention policy lacks exact canonical basis")
        findings = {f.finding_ref for f in need.brief.outcome.findings}
        if not set(judgment.protected_finding_refs).issubset(findings):
            raise ValueError("attention policy protects unknown finding")
        if judgment.communication_obligation != "UNRESOLVED" and need.communication == "UNRESOLVED":
            return judgment.communication_obligation, set(judgment.protected_finding_refs)
        return need.communication, need.protected | set(judgment.protected_finding_refs)
    if (
        judgment.policy_basis_refs
        or judgment.protected_finding_refs
        or judgment.communication_obligation != "UNRESOLVED"
    ):
        raise ValueError("unchanged attention policy contains a new assessment")
    return need.communication, need.protected


def attention_basis_refs(context: AttentionContext, *, qualifications: bool = False) -> set[str]:
    """Exact visible context identities, never evidence or publication authority.

    All judgment lanes share this set. Personal narrative IDs have dedicated
    influence fields and are deliberately excluded; owner/edit controls are hidden.
    """
    result = attention_refs(context)

    def world_refs(update: WorldUpdate) -> None:
        result.add(update.identity_ref)
        result.update(update.evidence_refs)
        result.update(link.target_ref for link in update.links)

    for need in context.needs:
        result.update(brief_basis_refs(need.brief, qualifications=qualifications))
    for revision in context.committed_world:
        world_refs(revision.update)
        result.update((revision.run_ref, revision.review_ref))
        result.update(revision.source_run_refs)
        for source in revision.sources:
            result.update((source.observation_ref, source.origin_ref, str(source.source_url)))
    for exposure in context.exposures:
        result.update((exposure.brief_ref, exposure.run_ref))
        result.update(exposure.finding_refs)
    for commitment in context.commitments:
        result.update(
            (
                commitment.commitment_ref,
                commitment.candidate_ref,
                commitment.decision_ref,
                commitment.canonical_ref,
            )
        )
        if commitment.publication_ref:
            result.add(commitment.publication_ref)
    for feedback in context.feedback:
        result.update((feedback.feedback_ref, feedback.brief_ref))
    return result


def validate_attention(
    context: AttentionContext,
    proposal: AttentionProposal,
    review: AttentionReview,
    now: datetime,
    *,
    requirement_semantics: bool = False,
) -> None:
    """Enforce policy/coverage; do not pretend to decide contextual semantic truth."""
    context = AttentionContext.model_validate_json(context.model_dump_json())
    proposal_type = (
        AttentionProposalV04
        if isinstance(proposal, AttentionProposalV04)
        else IncrementalAttentionProposal
        if isinstance(proposal, IncrementalAttentionProposal)
        else AttentionProposalV03
        if isinstance(proposal, AttentionProposalV03)
        else AttentionProposalV02
        if isinstance(proposal, AttentionProposalV02)
        else AttentionProposal
    )
    proposal = proposal_type.model_validate_json(proposal.model_dump_json())
    review_type = (
        AttentionReviewV04
        if isinstance(review, AttentionReviewV04)
        else AttentionReviewV03
        if isinstance(review, AttentionReviewV03)
        else AttentionReviewV02
        if isinstance(review, AttentionReviewV02)
        else AttentionReview
    )
    review = review_type.model_validate_json(review.model_dump_json())
    semantic = isinstance(proposal, AttentionProposalV04)
    if requirement_semantics and not semantic:
        raise ValueError("requirement distinction requires communication meaning")
    if semantic != isinstance(review, AttentionReviewV04):
        raise ValueError("attention meaning review version differs")
    if isinstance(proposal, AttentionProposalV03) != isinstance(review, AttentionReviewV03):
        raise ValueError("attention partition review version differs")
    if not context.complete or now >= context.expires_at:
        raise ValueError("attention context incomplete or expired")
    refs = attention_refs(context)
    basis = attention_basis_refs(
        context,
        qualifications=semantic
        or isinstance(proposal, (AttentionProposalV02, AttentionProposalV03)),
    )
    if (
        len(review.checked_refs) != len(set(review.checked_refs))
        or set(review.checked_refs) != refs
    ):
        raise ValueError("attention review lacks full candidate/need/commitment coverage")
    if (
        not semantic
        and context.qualification_catalog_version is not None
        and not isinstance(proposal, AttentionProposalV03)
    ):
        raise ValueError("source-scope catalog requires attention v0.3")
    catalog_version = context.qualification_catalog_version or "qualification-catalog-v0.2"
    qualification_refs: set[str] = set()
    if isinstance(proposal, (AttentionProposalV02, AttentionProposalV03)):
        qualification_refs = {
            q.qualification_ref
            for n in context.needs
            for q in catalog(n.brief, version=catalog_version)
        }
        if not isinstance(review, AttentionReviewV02) or (
            len(review.checked_qualification_refs) != len(qualification_refs)
            or set(review.checked_qualification_refs) != qualification_refs
        ):
            raise ValueError("attention qualification review incomplete")
        if (
            len(proposal.qualification_coverage) != len(qualification_refs)
            or {q.qualification_ref for q in proposal.qualification_coverage} != qualification_refs
        ):
            raise ValueError("attention qualification proposal incomplete")
        for need in context.needs:
            own = {q.qualification_ref for q in catalog(need.brief, version=catalog_version)}
            validate_coverage(
                need.brief,
                tuple(q for q in proposal.qualification_coverage if q.qualification_ref in own),
                # Citation permission is not factual authority. Policy and lineage
                # refs can explain scope; personal narratives cannot supply it.
                authorized_context_refs=frozenset(basis),
                catalog_version=catalog_version,
            )
    elif semantic:
        assert isinstance(proposal, AttentionProposalV04)
        assert isinstance(review, AttentionReviewV04)
        needs = {n.need_ref: n for n in context.needs}
        if (
            len(proposal.communication_meanings) != len(needs)
            or {m.need_ref for m in proposal.communication_meanings} != set(needs)
            or len(review.checked_meaning_refs) != len(needs)
            or set(review.checked_meaning_refs) != set(needs)
        ):
            raise ValueError("attention meaning review coverage incomplete")
        qualification_refs = {
            q.qualification_ref
            for n in context.needs
            for q in catalog(n.brief, version=catalog_version)
        }
        if (
            len(review.checked_qualification_refs) != len(qualification_refs)
            or set(review.checked_qualification_refs) != qualification_refs
        ):
            raise ValueError("attention meaning qualification review incomplete")
        for meaning in proposal.communication_meanings:
            need = needs[meaning.need_ref]
            selected = {
                finding
                for ref, (n, finding) in context.candidates.items()
                if n.need_ref == need.need_ref
                and any(c.candidate_ref == ref and c.action == "SEND" for c in proposal.candidates)
            }
            validate_meaning(need.brief, meaning, selected)
            if requirement_semantics:
                validate_research_gap_presence(need.brief, meaning)
            if not set(meaning.basis_refs) <= basis:
                raise ValueError("communication meaning has foreign basis")
            judgment = next(n for n in proposal.needs if n.need_ref == need.need_ref)
            expected = {"READY": "SEND", "SILENT": "SILENT", "BLOCKED": "BLOCKED"}
            if judgment.communication != expected[meaning.status]:
                raise ValueError("communication meaning disposition differs")
    elif isinstance(review, AttentionReviewV02):
        raise ValueError("attention qualification review without proposal")
    objection_refs = set(basis)
    for need in context.needs:
        narratives = (need.advisory or {}).get("narratives", [])
        if isinstance(narratives, list):
            objection_refs.update(
                str(item["id"]) for item in narratives if isinstance(item, dict) and "id" in item
            )
    for objection in review.objections:
        if not set(objection.context_refs).issubset(objection_refs):
            raise ValueError("attention review has foreign citations")
    if review.verdict != "ACCEPT" or any(o.severity != "MINOR" for o in review.objections):
        raise ValueError("attention independent review veto")
    need_map = {n.need_ref: n for n in context.needs}
    if len(proposal.needs) != len(need_map) or {n.need_ref for n in proposal.needs} != set(
        need_map
    ):
        raise ValueError("attention need coverage differs")
    candidates = context.candidates
    if len(proposal.candidates) != len(candidates) or {
        c.candidate_ref for c in proposal.candidates
    } != set(candidates):
        raise ValueError("attention candidate coverage differs")
    if len(proposal.commitments) != len(context.commitments) or {
        c.commitment_ref for c in proposal.commitments
    } != {c.commitment_ref for c in context.commitments}:
        raise ValueError("attention commitment reconsideration omitted")
    for resolution in proposal.commitments:
        previous = next(
            c for c in context.commitments if c.commitment_ref == resolution.commitment_ref
        )
        if resolution.action != "RECONSIDER":
            raise ValueError("model cannot cancel or supersede an outstanding obligation")
        if not now < resolution.reconsider_at <= context.expires_at:
            raise ValueError("commitment reconsideration lacks a future bound")
        if (
            not resolution.replacement_candidate_ref
            and resolution.reconsider_at > previous.expires_at
        ):
            raise ValueError("commitment reconsideration exceeds supporting retention")
        if resolution.replacement_candidate_ref:
            replacement = candidates.get(resolution.replacement_candidate_ref)
            if replacement is None or replacement[0].tracking_ref != previous.tracking_ref:
                raise ValueError("commitment replacement crosses intent boundary")
            action = next(
                c.action
                for c in proposal.candidates
                if c.candidate_ref == resolution.replacement_candidate_ref
            )
            if action == "SUPPRESS":
                raise ValueError("commitment cannot be resolved by suppression")
    for n in proposal.needs:
        need = need_map[n.need_ref]
        obligation, _ = effective_attention_policy(need, n)
        narratives = (need.advisory or {}).get("narratives", [])
        personal_refs = (
            {str(item["id"]) for item in narratives if isinstance(item, dict) and "id" in item}
            if isinstance(narratives, list)
            else set()
        )
        if not set(n.personalization_refs).issubset(personal_refs):
            raise ValueError("attention influence cites unauthorized personal context")
        if not set(n.basis_refs).issubset(basis):
            raise ValueError("attention need has foreign basis")
        if not need.permitted and n.communication != "BLOCKED":
            raise ValueError("attention communication permission denied")
        if n.communication == "BLOCKED" and (
            n.reconsider_at is None or not now < n.reconsider_at <= context.expires_at
        ):
            raise ValueError("blocked obligation lacks bounded reconsideration")
        blocked = semantic and n.communication == "BLOCKED"
        incremental = n.incremental if isinstance(n, IncrementalNeedAttention) else None
        if incremental is not None:
            if (
                len(context.needs) != 1
                or n.communication != "SEND"
                or n.policy_status != "ASSESSED"
                or not any(
                    item.brief_ref == incremental.baseline_brief_ref
                    and item.same_intent_version is True
                    and item.run_ref != need.brief.outcome.run_ref
                    and item.published_at <= need.brief.outcome.evaluated_at
                    and item.finding_refs
                    for item in context.exposures
                )
            ):
                raise ValueError(
                    "incremental communication requires an eligible same-version baseline"
                )
            if incremental.kind != "UPDATE" and obligation != "REQUIRED":
                raise ValueError("acknowledgment requires a canonical communication obligation")
        if (
            need.permitted
            and obligation != "OPTIONAL"
            and n.communication != "SEND"
            and not blocked
        ):
            raise ValueError("attention suppresses required occurrence")
        if (
            n.communication == "SEND"
            and need.brief.outcome.findings
            and incremental is None
            and not any(
                c.action == "SEND" and candidates[c.candidate_ref][0].need_ref == need.need_ref
                for c in proposal.candidates
            )
        ):
            raise ValueError("attention communication has no selected findings")
    communicates = {n.need_ref: n.communication for n in proposal.needs}
    for item in proposal.candidates:
        need, finding = candidates[item.candidate_ref]
        _, protected = effective_attention_policy(
            need, next(n for n in proposal.needs if n.need_ref == need.need_ref)
        )
        if not set(item.basis_refs).issubset(basis):
            raise ValueError("attention candidate has foreign basis")
        if not need.permitted and item.action != "BLOCK":
            raise ValueError("attention candidate permission denied")
        blocked = semantic and communicates[need.need_ref] == "BLOCKED" and item.action == "BLOCK"
        if need.permitted and finding in protected and item.action != "SEND" and not blocked:
            raise ValueError("attention suppresses protected finding")
        if item.action == "SEND" and communicates[need.need_ref] != "SEND":
            raise ValueError("attention send contradicts need disposition")
        if item.action in {"DEFER", "RESEARCH", "BLOCK"} and (
            item.reconsider_at is None or not now < item.reconsider_at <= context.expires_at
        ):
            raise ValueError("attention deferral lacks bounded reconsideration")
        narratives = (need.advisory or {}).get("narratives", [])
        personal_refs = (
            {str(n["id"]) for n in narratives if isinstance(n, dict) and "id" in n}
            if isinstance(narratives, list)
            else set()
        )
        if not set(item.user_knowledge_refs).issubset(personal_refs):
            raise ValueError("user novelty cites unauthorized knowledge")
        if (
            item.user_novelty != "UNKNOWN"
            and not context.exposure_complete
            and not item.user_knowledge_refs
        ):
            raise ValueError("unknown exposure cannot establish user novelty")
        if item.correction_of and item.correction_of not in {
            e.brief_ref for e in context.exposures
        }:
            raise ValueError("attention correction references unexposed publication")


def validate_attention_decision(context: AttentionContext, decision: AttentionDecision) -> None:
    decision = AttentionDecision.model_validate_json(decision.model_dump_json())
    if decision.personalized != any(
        n.advisory and n.advisory.get("narratives") for n in context.needs
    ):
        raise ValueError("attention personal dependency attribution differs")
    if (
        decision.context_fingerprint != context.fingerprint
        or decision.decided_at < context.assembled_at
    ):
        raise ValueError("attention decision context stale")
    if decision.review_fingerprint != fingerprint(
        [context.model_dump(mode="json"), decision.proposal.model_dump(mode="json")]
    ):
        raise ValueError("attention review fingerprint differs")
    if decision.qualification_catalog_version != context.qualification_catalog_version:
        raise ValueError("attention source catalog version differs")
    expected = (
        "v0.4"
        if isinstance(decision.proposal, AttentionProposalV04)
        else "v0.3"
        if isinstance(decision.proposal, AttentionProposalV03)
        else "v0.2"
        if isinstance(decision.proposal, AttentionProposalV02)
        else "v0.1"
    )
    if decision.version != "attention-" + expected or decision.review_version not in (
        {"attention-review-v0.4", "attention-review-v0.5", "attention-review-v0.6"}
        if expected == "v0.4"
        else {"attention-review-" + expected}
    ):
        raise ValueError("attention qualification decision version differs")
    validate_attention(
        context,
        decision.proposal,
        decision.review,
        decision.decided_at,
        requirement_semantics=decision.review_version
        in {"attention-review-v0.5", "attention-review-v0.6"},
    )


def attention_selection(need: AttentionNeed, decision: AttentionDecision) -> BriefSelection:
    by_ref = {c.candidate_ref: c for c in decision.proposal.candidates}
    judgment = next(n for n in decision.proposal.needs if n.need_ref == need.need_ref)
    _, protected = effective_attention_policy(need, judgment)
    coverage = []
    for finding in need.brief.outcome.findings:
        item = by_ref[candidate_ref(need.brief.outcome.run_ref, finding.finding_ref)]
        group = (
            "atg_" + fingerprint([decision.decision_ref, item.group_ref])[:32]
            if item.group_ref
            else None
        )
        coverage.append(
            FindingCoverage(finding_ref=finding.finding_ref, action=item.action, group_ref=group)
        )
    extra: dict[str, object] = {}
    if isinstance(decision.proposal, AttentionProposalV04):
        meaning = next(
            m for m in decision.proposal.communication_meanings if m.need_ref == need.need_ref
        )
        extra = dict(
            version="brief-selection-v0.4",
            meaning_fingerprint=fingerprint(meaning.model_dump(mode="json")),
        )
    if isinstance(decision.proposal, (AttentionProposalV02, AttentionProposalV03)):
        catalog_version = decision.qualification_catalog_version or "qualification-catalog-v0.2"
        own = {q.qualification_ref for q in catalog(need.brief, version=catalog_version)}
        originals = {q.qualification_ref: q for q in catalog(need.brief, version=catalog_version)}
        extra = dict(
            version="brief-selection-v0.3"
            if isinstance(decision.proposal, AttentionProposalV03)
            else "brief-selection-v0.2",
            qualification_fingerprint=catalog_fingerprint(need.brief, version=catalog_version),
            qualification_catalog_version=decision.qualification_catalog_version,
            qualification_coverage=tuple(
                project_partition(originals[q.qualification_ref], q)
                if isinstance(q, QualificationPartitionJudgment)
                else QualificationCoverage(
                    qualification_ref=q.qualification_ref,
                    scope=q.scope,
                    finding_refs=q.finding_refs,
                )
                for q in decision.proposal.qualification_coverage
                if q.qualification_ref in own
            ),
        )
    selection = BriefSelection.model_validate(
        {
            **extra,
            "decision_ref": decision.decision_ref,
            "context_fingerprint": decision.context_fingerprint,
            "outcome_fingerprint": fingerprint(need.brief.outcome.model_dump(mode="json")),
            "communicate": judgment.communication == "SEND",
            "incremental": judgment.incremental
            if isinstance(judgment, IncrementalNeedAttention)
            else None,
            "protected_finding_refs": tuple(sorted(protected)) if need.permitted else (),
            "coverage": tuple(coverage),
        }
    )
    if selection.incremental is not None:
        required_qualifications(need.brief, selection)
    return selection
