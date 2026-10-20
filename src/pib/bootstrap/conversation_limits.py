"""Optional funded operating bounds; reject whole proposals, never trim meaning.

These admission constraints do not change the specialized agents' semantic
contracts. They cap the work an explicitly funded activity may ask owners to do.
"""

from pydantic import BaseModel, Field

from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.conversation import ConversationProposal
from pib.core.errors import ErrorCategory
from pib.core.feedback import FeedbackInterpretation
from pib.core.types import Contract
from pib.model.capacity import ActivityCapacityPlan, CapacityGroup, OutputCapacityPolicy
from pib.model.models import ModelResponse
from pib.runtime.policy import fail


class ConversationOperatingLimits(Contract):
    max_outcomes: int = Field(default=2, ge=1, le=12)
    max_handoffs: int = Field(default=1, ge=1, le=12)
    max_learning_effects: int = Field(default=1, ge=1, le=12)
    max_learning_changes: int = Field(default=1, ge=1, le=20)
    max_new_narratives: int = Field(default=1, ge=1, le=400)
    max_active_narratives: int = Field(default=1, ge=0, le=20)
    max_feedback_origins: int = Field(default=20, ge=1, le=20)

    def check_output(self, response: ModelResponse, output_type: type[BaseModel]) -> None:
        if output_type is ConversationProposal:
            proposal = ConversationProposal.model_validate(response.output)
            exceeds = (
                len(proposal.outcomes) > self.max_outcomes
                or len(proposal.handoffs) > self.max_handoffs
            )
        elif output_type is FeedbackInterpretation:
            interpretation = FeedbackInterpretation.model_validate(response.output)
            exceeds = (
                sum(e.kind == "USER_LEARNING" for e in interpretation.effects)
                > self.max_learning_effects
            )
        elif output_type is LearningResponse:
            learning = LearningResponse.model_validate(response.output)
            exceeds = (
                len(learning.changes) > self.max_learning_changes
                or sum(len(c.proposed_narratives) for c in learning.changes)
                > self.max_new_narratives
            )
        else:
            return
        if exceeds:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONVERSATION_OPERATING_LIMIT")

    def call_bounds(
        self,
        research_calls: int,
        research_steps: int,
        interpretation_calls: int | None,
        learning_calls: int = 2,
    ) -> tuple[int, int, int]:
        question = 4 + 2 * self.max_outcomes
        child = question + 2 * research_calls + 2 * research_steps + 4
        # Initial context privacy admission for every origin. The bounded exact
        # LocalKnowledgePrivacy composition thereafter compares admitted context
        # deterministically; source/consent/generation checks still run each time.
        feedback = (
            question
            if interpretation_calls is None
            else question
            + 2 * interpretation_calls
            + 2
            + self.max_learning_effects
            * (2 * learning_calls + self.max_new_narratives + self.max_feedback_origins + 4)
        )
        return question, child, feedback

    def capacity_plans(
        self,
        research_calls: int,
        research_steps: int,
        interpretation_calls: int | None,
        learning_calls: int = 2,
    ) -> dict[str, ActivityCapacityPlan]:
        _, _, feedback = self.call_bounds(
            research_calls, research_steps, interpretation_calls, learning_calls
        )
        n = self.max_outcomes
        question = ActivityCapacityPlan(
            groups=(
                CapacityGroup(roles=("conversation",), calls=1),
                CapacityGroup(roles=("evaluation",), calls=n),
                CapacityGroup(roles=("privacy",), calls=3 + n),
            )
        )
        child = ActivityCapacityPlan(
            groups=(
                CapacityGroup(roles=("conversation",), calls=1),
                CapacityGroup(
                    roles=(
                        "decision",
                        "synthesis",
                        "evaluation",
                        "planning",
                        "composition",
                        "fidelity",
                    ),
                    calls=n + research_calls,
                ),
                CapacityGroup(
                    roles=("privacy",), calls=3 + n + research_calls + 2 * research_steps + 4
                ),
            )
        )
        # Feedback includes independently bounded interpretation/learning loops.
        # v0.1 keeps their full existing call bound at the most expensive allowed
        # profile; it does not guess their role mix or silently remove assurance.
        all_roles = tuple(sorted(OutputCapacityPolicy.model_fields.keys() - {"version"}))
        return {
            "QUESTION": question,
            "INVESTIGATE": child,
            "FEEDBACK": ActivityCapacityPlan(
                groups=(CapacityGroup(roles=all_roles, calls=feedback),)
            ),
        }
