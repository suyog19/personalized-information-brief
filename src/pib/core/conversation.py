"""Bounded conversation proposals and assurance; none confer execution authority.

These value objects deliberately do not create retention policies, IAM permissions,
canonical intents or provider allowances. Trusted application admission is separate.
"""

import hashlib
import json
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, model_validator

from pib.core.research import CanonicalIntentLink
from pib.core.types import Contract

Ref = Annotated[str, Field(min_length=1, max_length=256, pattern=r"\S")]
Text = Annotated[str, Field(min_length=1, max_length=8000, pattern=r"\S")]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
TimeScope = Literal["HISTORICAL", "CURRENT", "UNRESOLVED"]


def fingerprint(value: object) -> str:
    # Same canonical representation used by existing Core assurance contracts.
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


class ConversationFence(Contract):
    """Exact historical association plus independent current authorization fence."""

    owner_scope: Ref
    tracking_ref: Ref
    brief_ref: Ref
    parent_intent: CanonicalIntentLink
    current_intent: CanonicalIntentLink
    edit_token: Ref


class ContextEntry(Contract):
    entry_ref: Ref
    information_class: Literal[
        "USER_EXPRESSION",
        "CONVERSATION",
        "CANONICAL_INTENT",
        "PUBLISHED_BRIEF",
        "RESEARCH_EVIDENCE",
        "WORLD_KNOWLEDGE",
        "USER_KNOWLEDGE",
        "FEEDBACK",
        "OWNER_RECEIPT",
    ]
    source_ref: Ref
    source_version: Ref
    origin_refs: tuple[Ref, ...] = Field(min_length=1, max_length=40)
    dependency_refs: tuple[Ref, ...] = Field(max_length=80)
    authorization_resource: Ref
    policy_ref: Ref
    rights_ref: Ref
    attribution_ref: Ref
    use_restriction: Text
    effective_at: AwareDatetime | None
    observed_at: AwareDatetime
    retention_until: AwareDatetime
    consent_generation: int | None = Field(ge=0)
    content_sha256: Digest

    @model_validator(mode="after")
    def coherent(self) -> "ContextEntry":
        if self.retention_until <= self.observed_at:
            raise ValueError("context has no remaining retention lifetime")
        if len(set(self.dependency_refs)) != len(self.dependency_refs):
            raise ValueError("duplicate context dependency")
        if self.information_class == "USER_KNOWLEDGE" and self.consent_generation is None:
            raise ValueError("private advisory context needs a consent generation")
        return self


class ContextManifest(Contract):
    version: Literal["conversation-context-v0.1"] = "conversation-context-v0.1"
    thread_ref: Ref
    turn_ref: Ref
    fence: ConversationFence
    purpose: Literal["UNDERSTANDING", "ANSWER_REVIEW", "FOCUSED_INVESTIGATION", "HISTORY"]
    question_time_scope: TimeScope
    assembled_at: AwareDatetime
    thread_policy_ref: Ref
    thread_deadline: AwareDatetime
    brief_deadline: AwareDatetime
    entries: tuple[ContextEntry, ...] = Field(max_length=120)
    omissions: tuple[Text, ...] = Field(max_length=20)
    completeness: Literal["BOUNDED", "PARTIAL"]

    @model_validator(mode="after")
    def coherent(self) -> "ContextManifest":
        refs = [e.entry_ref for e in self.entries]
        if len(set(refs)) != len(refs):
            raise ValueError("duplicate manifest entry")
        if self.deadline <= self.assembled_at:
            raise ValueError("context expired at assembly")
        if any(e.observed_at > self.assembled_at for e in self.entries):
            raise ValueError("context observed after assembly")
        return self

    @property
    def deadline(self) -> AwareDatetime:
        return min(
            self.thread_deadline, self.brief_deadline, *(e.retention_until for e in self.entries)
        )

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))

    @property
    def dependencies(self) -> frozenset[str]:
        """All consulted inputs, including counterevidence and copied derivatives."""
        return frozenset(
            [self.fence.brief_ref]
            + [
                r
                for e in self.entries
                for r in (
                    e.entry_ref,
                    e.source_ref,
                    e.rights_ref,
                    e.policy_ref,
                    e.attribution_ref,
                    e.authorization_resource,
                    *e.origin_refs,
                    *e.dependency_refs,
                )
            ]
        )


class ClaimSupport(Contract):
    claim: Text
    evidence_refs: tuple[Ref, ...] = Field(min_length=1, max_length=40)
    counterevidence_refs: tuple[Ref, ...] = Field(max_length=40)
    qualifications: tuple[Text, ...] = Field(max_length=12)


class CapabilityProposal(Contract):
    """Model-produced meaning only; original expression goes to capability owner."""

    proposal_ref: Ref
    capability: Literal[
        "FOCUSED_INVESTIGATION", "FEEDBACK", "INTENT_REVISION", "SCHEDULING", "COMMUNICATION"
    ]
    original_turn_ref: Ref
    objective: Text
    uncertainty: Text | None
    depends_on: tuple[Ref, ...] = Field(max_length=12)
    question_time_scope: TimeScope | None = Field(default=None, exclude_if=lambda v: v is None)
    as_of: AwareDatetime | None = Field(default=None, exclude_if=lambda v: v is None)


class ConversationOutcome(Contract):
    outcome_ref: Ref
    kind: Literal["ANSWER", "CLARIFICATION", "CAPABILITY_REQUEST", "ACKNOWLEDGMENT", "WITHHOLDING"]
    origin_refs: tuple[Ref, ...] = Field(min_length=1, max_length=40)
    text: Text | None
    claims: tuple[ClaimSupport, ...] = Field(max_length=30)
    handoff_refs: tuple[Ref, ...] = Field(max_length=12)
    depends_on: tuple[Ref, ...] = Field(max_length=12)
    limitations: tuple[Text, ...] = Field(max_length=12)
    unresolved: tuple[Text, ...] = Field(max_length=12)

    @model_validator(mode="after")
    def coherent(self) -> "ConversationOutcome":
        if self.kind == "ANSWER" and (self.text is None or not self.claims):
            raise ValueError("answer requires final text and claim attribution")
        if self.kind == "CAPABILITY_REQUEST" and (not self.handoff_refs or self.text is not None):
            raise ValueError("capability request requires proposals, never guessed status prose")
        return self


class ConversationProposal(Contract):
    version: Literal["conversation-outcome-v0.1"] = "conversation-outcome-v0.1"
    context_fingerprint: Digest
    outcomes: tuple[ConversationOutcome, ...] = Field(max_length=12)
    handoffs: tuple[CapabilityProposal, ...] = Field(max_length=12)

    @model_validator(mode="after")
    def graph(self) -> "ConversationProposal":
        seen: set[str] = set()
        nodes: tuple[CapabilityProposal | ConversationOutcome, ...] = (
            *self.handoffs,
            *self.outcomes,
        )
        for item in nodes:
            ref = item.proposal_ref if isinstance(item, CapabilityProposal) else item.outcome_ref
            if ref in seen or len(set(item.depends_on)) != len(item.depends_on):
                raise ValueError("duplicate conversation identity or dependency")
            if not set(item.depends_on).issubset(seen):
                raise ValueError("dependencies must refer to earlier graph nodes")
            seen.add(ref)
        handoffs = {p.proposal_ref for p in self.handoffs}
        if any(not set(o.handoff_refs).issubset(handoffs) for o in self.outcomes):
            raise ValueError("outcome refers to unknown handoff")
        return self

    def validate_context(self, manifest: ContextManifest) -> None:
        if self.context_fingerprint != manifest.digest:
            raise ValueError("proposal context binding differs")
        refs = {e.entry_ref for e in manifest.entries} | {manifest.turn_ref}
        evidence = {
            e.entry_ref
            for e in manifest.entries
            if e.information_class in {"RESEARCH_EVIDENCE", "WORLD_KNOWLEDGE"}
        }
        if any(p.original_turn_ref != manifest.turn_ref for p in self.handoffs):
            raise ValueError("handoff origin differs from admitted user turn")
        for outcome in self.outcomes:
            validate_outcome_context(outcome, refs, evidence)


def validate_outcome_context(
    outcome: ConversationOutcome,
    refs: set[str],
    evidence: set[str],
) -> None:
    """Reference integrity without reconstructing or losing the turn's outcome graph."""
    if not set(outcome.origin_refs).issubset(refs):
        raise ValueError("outcome origin is outside admitted context")
    for claim in outcome.claims:
        if not set((*claim.evidence_refs, *claim.counterevidence_refs)).issubset(evidence):
            raise ValueError("claim cites non-evidence or unauthorized context")


class AnswerReviewIssue(Contract):
    severity: Literal["MINOR", "MATERIAL", "CRITICAL"]
    explanation: Text
    basis_refs: tuple[Ref, ...] = Field(min_length=1, max_length=40)


class AnswerReview(Contract):
    version: Literal["conversation-answer-review-v0.1"] = "conversation-answer-review-v0.1"
    input_fingerprint: Digest
    verdict: Literal["ACCEPT", "QUALIFY", "REJECT"]
    objections: tuple[AnswerReviewIssue, ...] = Field(max_length=30)
    required_qualifications: tuple[Text, ...] = Field(max_length=20)


class AnswerReviewInput(Contract):
    """The actual unchanged text, question, cumulative context and owner receipts."""

    version: Literal["conversation-answer-input-v0.1"] = "conversation-answer-input-v0.1"
    original_question: Text
    manifest: ContextManifest
    outcome: ConversationOutcome
    receipt_fingerprints: tuple[Digest, ...] = Field(max_length=24)

    @model_validator(mode="after")
    def actual_receipts(self) -> "AnswerReviewInput":
        receipts = [
            e.content_sha256
            for e in self.manifest.entries
            if e.information_class == "OWNER_RECEIPT"
        ]
        if len(set(self.receipt_fingerprints)) != len(self.receipt_fingerprints) or set(
            receipts
        ) != set(self.receipt_fingerprints):
            raise ValueError("answer review needs actual admitted owner receipt content")
        return self

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))

    def accepted(self, review: AnswerReview) -> bool:
        refs = {e.entry_ref for e in self.manifest.entries} | {self.manifest.turn_ref}
        return (
            review.input_fingerprint == self.digest
            and review.verdict in {"ACCEPT", "QUALIFY"}
            and not any(
                o.severity != "MINOR" or not set(o.basis_refs).issubset(refs)
                for o in review.objections
            )
            and all(q in (self.outcome.text or "") for q in review.required_qualifications)
        )


class FocusedInvestigationScope(Contract):
    """Separate evaluator target; cannot be substituted for CanonicalIntent."""

    version: Literal["focused-investigation-v0.1"] = "focused-investigation-v0.1"
    child_ref: Ref
    thread_ref: Ref
    turn_ref: Ref
    fence: ConversationFence
    original_expression: Text
    exact_question: Text
    objective: Text
    time_scope: Literal["HISTORICAL", "CURRENT"]
    as_of: AwareDatetime | None
    inherited_constraints: tuple[Text, ...] = Field(max_length=40)
    permitted_differences: tuple[Text, ...] = Field(max_length=20)
    interpretation_basis_refs: tuple[Ref, ...] = Field(min_length=1, max_length=40)
    authorization_mode: Literal["CURRENT_BRIEF", "EXPLICIT_HISTORICAL_BRIEF"]
    context_fingerprint: Digest
    deadline: AwareDatetime | None = Field(default=None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def coherent(self) -> "FocusedInvestigationScope":
        if (self.time_scope == "HISTORICAL") != (self.as_of is not None):
            raise ValueError("historical investigation requires an exact as-of scope")
        if (
            self.fence.parent_intent != self.fence.current_intent
            and self.authorization_mode != "EXPLICIT_HISTORICAL_BRIEF"
        ):
            raise ValueError("older briefing requires explicit historical authorization")
        return self

    @property
    def evaluator_fingerprint(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class ConversationEffectReceipt(Contract):
    proposal_ref: Ref
    capability: Literal[
        "FOCUSED_INVESTIGATION", "FEEDBACK", "INTENT_REVISION", "SCHEDULING", "COMMUNICATION"
    ]
    status: Literal[
        "DENIED",
        "UNSUPPORTED",
        "CLARIFICATION_REQUIRED",
        "ADMITTED",
        "DISPATCHED",
        "PENDING",
        "COMMITTED",
        "NO_CHANGE",
        "REJECTED",
        "FAILED",
        "CANCELLED",
        "STALE",
        "BLOCKED_DEPENDENCY",
    ]
    owner_operation_ref: Ref | None
    result_ref: Ref | None
    reason_code: Ref


class ConversationCompletion(Contract):
    """Application-owned immutable release record, with complete review attribution."""

    version: Literal["conversation-completion-v0.2"] = "conversation-completion-v0.2"
    original_question: Text
    manifest: ContextManifest
    review_manifest: ContextManifest | None = None
    proposal: ConversationProposal
    reviews: dict[Ref, AnswerReview] = Field(max_length=12)
    fixed_codes: dict[Ref, Literal["ACKNOWLEDGED", "WITHHELD"]] = Field(max_length=12)
    effects: tuple[ConversationEffectReceipt, ...] = Field(max_length=12)

    @model_validator(mode="after")
    def bound(self) -> "ConversationCompletion":
        self.proposal.validate_context(self.manifest)
        if self.reviews and self.review_manifest is None:
            raise ValueError("generated responses require purpose-bound review context")
        if self.review_manifest is not None and (
            self.review_manifest.purpose != "ANSWER_REVIEW"
            or self.review_manifest.model_dump(exclude={"purpose"})
            != self.manifest.model_dump(exclude={"purpose"})
        ):
            raise ValueError("review context must preserve all cumulative dependencies")
        outcomes = {o.outcome_ref: o for o in self.proposal.outcomes}
        if set(self.reviews) & set(self.fixed_codes) or not (
            set(self.reviews) | set(self.fixed_codes)
        ).issubset(outcomes):
            raise ValueError("conversation release attribution differs")
        receipts = tuple(
            e.content_sha256
            for e in self.manifest.entries
            if e.information_class == "OWNER_RECEIPT"
        )
        for ref, outcome in outcomes.items():
            if outcome.text is None:
                if ref in self.reviews or ref in self.fixed_codes:
                    raise ValueError("content-free proposal cannot have a textual release")
                continue
            if ref in self.fixed_codes:
                code = self.fixed_codes[ref]
                if outcome.text != SAFE_RESPONSES[code] or outcome.claims:
                    raise ValueError("only exact application fixed forms avoid review")
                if code == "ACKNOWLEDGED" and outcome.kind != "ACKNOWLEDGMENT":
                    raise ValueError("acknowledgment form differs")
            else:
                review = self.reviews.get(ref)
                target = AnswerReviewInput(
                    original_question=self.original_question,
                    manifest=self.review_manifest or self.manifest,
                    outcome=outcome,
                    receipt_fingerprints=receipts,
                )
                # Rejected answers may be retained privately but never projected as text.
                if review is None or review.input_fingerprint != target.digest:
                    raise ValueError("generated text lacks its exact final-answer review")
        proposed = {p.proposal_ref: p for p in self.proposal.handoffs}
        if len({e.proposal_ref for e in self.effects}) != len(self.effects) or any(
            e.proposal_ref not in proposed or e.capability != proposed[e.proposal_ref].capability
            for e in self.effects
        ):
            raise ValueError("owner receipt differs from admitted proposal")
        return self

    def visible_outcomes(self) -> tuple[ConversationOutcome, ...]:
        receipts = tuple(
            e.content_sha256
            for e in self.manifest.entries
            if e.information_class == "OWNER_RECEIPT"
        )
        satisfied = {e.proposal_ref for e in self.effects if e.status in {"COMMITTED", "NO_CHANGE"}}
        released = []
        for outcome in self.proposal.outcomes:
            if not set(outcome.depends_on).issubset(satisfied):
                continue
            accepted = outcome.text is not None and (
                outcome.outcome_ref in self.fixed_codes
                or AnswerReviewInput(
                    original_question=self.original_question,
                    manifest=self.review_manifest or self.manifest,
                    outcome=outcome,
                    receipt_fingerprints=receipts,
                ).accepted(self.reviews[outcome.outcome_ref])
            )
            if accepted:
                satisfied.add(outcome.outcome_ref)
                released.append(outcome)
        return tuple(released)


# Application-owned fixed forms; a generator cannot claim a review exemption.
SAFE_RESPONSES = {
    "ACKNOWLEDGED": "Thank you. I have received your message.",
    "UNAVAILABLE": "This conversation is currently unavailable.",
    "WITHHELD": "I cannot release an answer supported by the available evidence.",
    "RECONCILIATION_REQUIRED": "The operation needs reconciliation before it can continue.",
}
