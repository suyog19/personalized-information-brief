"""Opt-in operation ceilings, not length targets or another execution pipeline."""

import hashlib
import json
from decimal import ROUND_CEILING, Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from pib.core.types import Contract
from pib.model.models import ModelRequest
from pib.model.wire_schema import accounting_schema_bytes

Role = Literal[
    "decision",
    "synthesis",
    "evaluation",
    "privacy",
    "planning",
    "composition",
    "fidelity",
    "conversation",
    "learning",
    "presentation",
    "general",
]

CONCISE = (
    "\nOutput capacity policy v0.1: Be concise and complete. Avoid repeated explanations "
    "and padding. Preserve every required field, citation, limitation and material "
    "objection. Any suggested length is advisory, never a minimum or permission to "
    "omit meaning. The hard provider ceiling includes reasoning and visible output."
)


class OperationCapacity(Contract):
    # Bytes conservatively bound input tokens, including schema and protocol margin.
    max_input_bytes: int = Field(default=48000, ge=1024, le=240000)
    max_output_tokens: int = Field(ge=800, le=32768)


class OutputCapacityPolicy(Contract):
    version: Literal["output-capacity-v0.1"] = "output-capacity-v0.1"
    decision: OperationCapacity = OperationCapacity(max_output_tokens=1536)
    synthesis: OperationCapacity = OperationCapacity(max_output_tokens=8192)
    evaluation: OperationCapacity = OperationCapacity(max_output_tokens=6144)
    privacy: OperationCapacity = OperationCapacity(max_input_bytes=72000, max_output_tokens=1024)
    planning: OperationCapacity = OperationCapacity(max_output_tokens=4096)
    composition: OperationCapacity = OperationCapacity(max_output_tokens=6144)
    fidelity: OperationCapacity = OperationCapacity(max_output_tokens=4096)
    conversation: OperationCapacity = OperationCapacity(max_output_tokens=4096)
    learning: OperationCapacity = OperationCapacity(max_output_tokens=4096)
    presentation: OperationCapacity = OperationCapacity(max_output_tokens=3072)
    general: OperationCapacity = OperationCapacity(max_output_tokens=4096)

    @property
    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def profile(self, role: str) -> OperationCapacity:
        value = getattr(self, role, None)
        if not isinstance(value, OperationCapacity):
            raise ValueError("Unknown output capacity role")
        return value

    def prepare(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelRequest:
        role = operation_role(output_type)
        bound = self.profile(role)
        return request.model_copy(
            update={
                "instructions": request.instructions
                if request.capacity_policy_ref == self.digest
                else request.instructions + CONCISE,
                "max_output_tokens": bound.max_output_tokens,
                "max_input_bytes": bound.max_input_bytes,
                "capacity_role": role,
                "capacity_policy_ref": self.digest,
            }
        )


def operation_role(output_type: type[BaseModel]) -> Role:
    """Schema-owned classification, never model-selected or inferred from user text."""
    names = {c.__name__ for c in output_type.__mro__}
    if names & {"PrivacyDecision", "TaskPrivacyDecision", "NarrativePrivacyDecision"}:
        return "privacy"
    if names & {"ResearchDecision", "SkillSelection"}:
        return "decision"
    if names & {"ResearchPublication", "WorldResearchSynthesis"}:
        return "synthesis"
    if names & {"FidelityResponse", "IntentPresentationFidelityResponse"}:
        return "fidelity"
    if names & {
        "ResearchReviewResponse",
        "AnswerReview",
        "LearningReviewResponse",
        "FeedbackReview",
        "AttentionReview",
    }:
        return "evaluation"
    if names & {"FinalBriefContent", "QualifiedBriefContent", "RenderingResponse"}:
        return "composition"
    if names & {
        "FulfilmentProposal",
        "AttentionProposal",
        "FormationResponse",
        "FeedbackInterpretation",
    }:
        return "planning"
    if names & {"ConversationProposal"}:
        return "conversation"
    if names & {"LearningResponse"}:
        return "learning"
    if names & {"PresentationCandidate"}:
        return "presentation"
    return "general"


def input_bytes(request: ModelRequest, output_type: type[BaseModel]) -> int:
    return (
        len(request.instructions.encode())
        + len(request.input_json.encode())
        + accounting_schema_bytes(output_type)
        + 1024
    )


def check_capacity(request: ModelRequest, output_type: type[BaseModel]) -> None:
    if (
        request.max_input_bytes is not None
        and input_bytes(request, output_type) > request.max_input_bytes
    ):
        from pib.core.errors import ControlError, ErrorCategory, PortError

        raise PortError(
            ControlError(category=ErrorCategory.RESOURCE_LIMIT_REACHED, code="MODEL_INPUT_CAPACITY")
        )


class CapacityGroup(Contract):
    roles: tuple[str, ...] = Field(min_length=1)
    calls: int = Field(ge=0)


class ActivityCapacityPlan(Contract):
    version: Literal["activity-capacity-v0.1"] = "activity-capacity-v0.1"
    groups: tuple[CapacityGroup, ...] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def disjoint_roles(self) -> "ActivityCapacityPlan":
        roles = [role for group in self.groups for role in group.roles]
        if len(roles) != len(set(roles)) or not set(roles).issubset(
            OutputCapacityPolicy.model_fields.keys() - {"version"}
        ):
            raise ValueError("Activity roles must be known and disjoint")
        return self

    @property
    def calls(self) -> int:
        return sum(g.calls for g in self.groups)

    def reserve(self, policy: OutputCapacityPolicy, incoming: float, outgoing: float) -> float:
        total = Decimal(0)
        for group in self.groups:
            costs = [
                Decimal(policy.profile(role).max_input_bytes) * Decimal(str(incoming))
                + Decimal(policy.profile(role).max_output_tokens) * Decimal(str(outgoing))
                for role in group.roles
            ]
            total += group.calls * max(costs)
        return float(total.quantize(Decimal("0.000000001"), rounding=ROUND_CEILING))

    def group(self, role: str) -> CapacityGroup:
        found = [g for g in self.groups if role in g.roles]
        if len(found) != 1:
            raise ValueError("Operation role not uniquely admitted by activity")
        return found[0]
