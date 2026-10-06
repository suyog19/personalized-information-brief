"""v0.1 candidate semantic schemas, expected to evolve from real-model evaluation.

Freeze architectural boundaries early; let semantic schema detail evolve from
broad real-model evidence. Fields here are not a permanently frozen ontology.
"""

from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from pib.core.canonicalization import CanonicalReceipt
from pib.core.types import (
    AgentRunId,
    Contract,
    NonNegativeInt,
    Reference,
    Text,
    VersionEnvelope,
)
from pib.identity.models import Principal
from pib.memory.models import ContextRequest


class Authority(StrEnum):
    CURRENT_USER = "CURRENT_USER"
    CURRENT_STRUCTURED_RESPONSE = "CURRENT_STRUCTURED_RESPONSE"
    EARLIER_USER = "EARLIER_USER"
    EXPLICIT_CONTEXT = "EXPLICIT_CONTEXT"
    INFERRED = "INFERRED"
    UNRESOLVED = "UNRESOLVED"


class Meaning(Contract):
    """Interpretation retains original evidence via references, never replaces it."""

    text: Text
    authority: Authority
    evidence_refs: tuple[Reference, ...] = ()

    @model_validator(mode="after")
    def supported(self) -> Self:
        if self.authority != Authority.UNRESOLVED and not self.evidence_refs:
            raise ValueError("resolved meaning requires evidence")
        return self


class Strength(StrEnum):
    REQUIRED = "REQUIRED"
    PREFERRED = "PREFERRED"
    ALLOWED = "ALLOWED"
    EXCLUSIVE = "EXCLUSIVE"


class Polarity(StrEnum):
    INCLUDE = "INCLUDE"
    EXCLUDE = "EXCLUDE"


class Requirement(Contract):
    meaning: Meaning
    strength: Strength
    polarity: Polarity
    condition: Meaning | None = None


class UncertaintyKind(StrEnum):
    BLOCKING = "BLOCKING"
    MATERIAL_BUT_OPTIONAL = "MATERIAL_BUT_OPTIONAL"
    SAFE_TO_PRESERVE = "SAFE_TO_PRESERVE"


class UnresolvedItem(Contract):
    item_ref: Reference
    target: Text
    classification: UncertaintyKind
    reason: Text
    evidence_refs: tuple[Reference, ...] = ()


class Lifecycle(StrEnum):
    ONE_SHOT = "ONE_SHOT"
    BOUNDED = "BOUNDED"
    RECURRING = "RECURRING"
    UNRESOLVED = "UNRESOLVED"


class WorkingIntent(Contract):
    revision: NonNegativeInt = 0
    goal: Meaning | None = None
    subjects: tuple[Meaning, ...] = ()
    requirements: tuple[Requirement, ...] = ()
    source_requirements: tuple[Requirement, ...] = ()
    geography: Meaning | None = None
    temporal_scope: Meaning | None = None
    lifecycle: Lifecycle = Lifecycle.UNRESOLVED
    lifecycle_basis: Meaning | None = None
    cadence: Meaning | None = None
    delivery: Meaning | None = None
    unresolved_items: tuple[UnresolvedItem, ...] = ()

    @model_validator(mode="after")
    def lifecycle_provenance(self) -> Self:
        if self.lifecycle != Lifecycle.UNRESOLVED and self.lifecycle_basis is None:
            raise ValueError("resolved lifecycle requires provenance")
        return self


class ResponseMode(StrEnum):
    OPEN = "OPEN"
    SINGLE_SELECT = "SINGLE_SELECT"
    MULTI_SELECT = "MULTI_SELECT"
    CONFIRM = "CONFIRM"


class ClarificationRequest(Contract):
    target: Text
    reason: Text
    question: Text
    candidate_refs: tuple[Reference, ...] = ()
    response_mode: ResponseMode = ResponseMode.OPEN
    allow_other: bool = True
    allow_skip: bool = False

    @model_validator(mode="after")
    def choice_controls(self) -> Self:
        if self.response_mode in (ResponseMode.SINGLE_SELECT, ResponseMode.MULTI_SELECT):
            if not self.candidate_refs:
                raise ValueError("selection requires candidates")
        if len(set(self.candidate_refs)) != len(self.candidate_refs):
            raise ValueError("duplicate candidates")
        return self


class PendingClarification(Contract):
    interaction_ref: Reference
    request: ClarificationRequest


class ReviewStatus(StrEnum):
    PASS = "PASS"
    REVISE = "REVISE"
    CLARIFY = "CLARIFY"


class FidelityFinding(Contract):
    code: Text
    target_ref: Reference | None = None
    evidence_refs: tuple[Reference, ...] = ()


class FidelityReview(Contract):
    status: ReviewStatus
    reviewed_revision: NonNegativeInt
    findings: tuple[FidelityFinding, ...] = ()
    unresolved_material_items: tuple[Reference, ...] = ()


class IntentProposal(Contract):
    semantic_payload: WorkingIntent
    provenance_refs: Annotated[tuple[Reference, ...], Field(min_length=1)]
    fidelity_review: FidelityReview
    clarification_count: NonNegativeInt
    agent_definition_version: Text

    @model_validator(mode="after")
    def reviewed(self) -> Self:
        if self.fidelity_review.status != ReviewStatus.PASS:
            raise ValueError("proposal requires passing Fidelity Review")
        if self.fidelity_review.reviewed_revision != self.semantic_payload.revision:
            raise ValueError("review must cover proposed revision")
        return self


class SemanticAction(StrEnum):
    UNDERSTAND_INPUT = "UNDERSTAND_INPUT"
    UPDATE_WORKING_INTENT = "UPDATE_WORKING_INTENT"
    ASSESS_UNCERTAINTY = "ASSESS_UNCERTAINTY"
    SEEK_AUTHORIZED_CONTEXT = "SEEK_AUTHORIZED_CONTEXT"
    REQUEST_USER_INPUT = "REQUEST_USER_INPUT"
    REVIEW_FIDELITY = "REVIEW_FIDELITY"
    PROPOSE_INTENT = "PROPOSE_INTENT"
    COMPLETE = "COMPLETE"


class ContinueDecision(Contract):
    action: Literal[
        SemanticAction.UNDERSTAND_INPUT,
        SemanticAction.UPDATE_WORKING_INTENT,
        SemanticAction.ASSESS_UNCERTAINTY,
        SemanticAction.REVIEW_FIDELITY,
    ]


class ContextDecision(Contract):
    action: Literal[SemanticAction.SEEK_AUTHORIZED_CONTEXT]
    request: ContextRequest


class ClarifyDecision(Contract):
    action: Literal[SemanticAction.REQUEST_USER_INPUT]
    request: ClarificationRequest


class ProposeDecision(Contract):
    action: Literal[SemanticAction.PROPOSE_INTENT]
    proposal: IntentProposal


class NeedsUserInput(Contract):
    outcome: Literal["NEEDS_USER_INPUT"] = "NEEDS_USER_INPUT"
    clarification: ClarificationRequest


class ProposalReady(Contract):
    outcome: Literal["PROPOSAL_READY"] = "PROPOSAL_READY"
    proposal: IntentProposal


class CannotFaithfullyResolve(Contract):
    outcome: Literal["CANNOT_FAITHFULLY_RESOLVE"] = "CANNOT_FAITHFULLY_RESOLVE"
    reason_code: Text
    unresolved_items: Annotated[tuple[UnresolvedItem, ...], Field(min_length=1)]


class StopDecision(Contract):
    """Controlled semantic termination, never a claim of canonical acceptance."""

    action: Literal[SemanticAction.COMPLETE]
    outcome: CannotFaithfullyResolve


AgentDecision = Annotated[
    ContinueDecision | ContextDecision | ClarifyDecision | ProposeDecision | StopDecision,
    Field(discriminator="action"),
]


class Complete(Contract):
    """Only integration may construct this after deterministic acceptance."""

    outcome: Literal["COMPLETE"] = "COMPLETE"
    receipt: CanonicalReceipt


SemanticOutcome = Annotated[
    NeedsUserInput | ProposalReady | CannotFaithfullyResolve | Complete,
    Field(discriminator="outcome"),
]


class UserInput(Contract):
    kind: Literal["NATURAL_LANGUAGE", "STRUCTURED_RESPONSE"]
    evidence_ref: Reference
    original_expression: Text
    selected_candidate_refs: tuple[Reference, ...] = ()
    skipped: bool = False


class FormationPolicy(Contract):
    clarification_budget: Annotated[int, Field(strict=True, ge=0, le=3)] = 3
    consequence_confirmation_rules: tuple[Reference, ...] = ()
    semantic_guardrails_version: Text = "v0.1"


class IntentFormationInput(Contract):
    agent_run_id: AgentRunId
    conversation_id: Reference
    principal: Principal
    latest_user_input: UserInput
    working_intent: WorkingIntent | None = None
    conversation_evidence_refs: tuple[Reference, ...] = ()
    authorized_context_refs: tuple[Reference, ...] = ()
    pending_interaction: PendingClarification | None = None
    policy: FormationPolicy
    versions: VersionEnvelope
    clarification_count: NonNegativeInt = 0


class AgentStep(Contract):
    working_intent: WorkingIntent
    decision: AgentDecision
    fidelity_review: FidelityReview | None = None

    @model_validator(mode="after")
    def consistent_state(self) -> Self:
        if isinstance(self.decision, ProposeDecision):
            if self.decision.proposal.semantic_payload != self.working_intent:
                raise ValueError("proposal must match current working state")
        if self.fidelity_review is not None:
            if self.fidelity_review.reviewed_revision != self.working_intent.revision:
                raise ValueError("step review must match current revision")
            if isinstance(self.decision, ProposeDecision):
                if self.fidelity_review != self.decision.proposal.fidelity_review:
                    raise ValueError("step review must match proposal review")
        return self
