import json
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, TypeVar

from pydantic import BaseModel, ValidationError

from pib.agents.intent_formation.capability_feedback import (
    ContextLookupFeedback,
    ContextLookupOutcome,
)
from pib.agents.intent_formation.models import (
    AgentStep,
    ClarifyDecision,
    ContextDecision,
    FidelityReview,
    IntentFormationInput,
    IntentProposal,
    ProposeDecision,
    ReviewStatus,
    SemanticAction,
    StopDecision,
    ValidationFinding,
    WorkingIntent,
)
from pib.agents.intent_formation.prompt_assets import (
    AGENT_VERSION,
    SCHEMA_VERSION,
    load_prompt,
    supported_versions,
)
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.memory.models import ContextEvidence, ContextKind, ContextRequest
from pib.memory.personalization import PersonalizationPort
from pib.memory.ports import MemoryPort
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.control import enforce_limit

if TYPE_CHECKING:
    from pib.specialization.consumption import SpecializationSession

Output = TypeVar("Output", bound=BaseModel)


class RepresentationError(PortError):
    def __init__(
        self, error: ControlError, finding: ValidationFinding, working: WorkingIntent
    ) -> None:
        super().__init__(error)
        self.finding, self.working = finding, working


def _support_refs(value: BaseModel) -> set[str]:
    """Structural provenance inventory; does not claim semantic entailment."""
    refs: set[str] = set()

    def visit(item: object) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                if key == "evidence_refs" and isinstance(child, list):
                    refs.update(ref for ref in child if isinstance(ref, str))
                else:
                    visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(value.model_dump(mode="json"))
    return refs


class IntentFormationAgent:
    """PII-owned bounded semantic loop. No infrastructure retries or canonical writes.

    A step may combine formation, context use and explicit review. Caller supplies
    trusted counts/evidence; Runtime will later make capability execution durable.
    """

    def __init__(
        self,
        *,
        model: ModelPort,
        memory: MemoryPort,
        telemetry: TelemetryPort,
        max_cycles: int = 4,
        max_output_tokens: int = 4096,
        personalization: PersonalizationPort | None = None,
        personalization_task_ref: str | None = None,
        specialization: "SpecializationSession | None" = None,
        progress: Callable[[WorkingIntent, FidelityReview | None], Awaitable[None]] | None = None,
        candidate_check: Callable[[WorkingIntent], Awaitable[None]] | None = None,
        allow_review_retry: bool = True,
    ) -> None:
        if max_cycles < 1 or max_output_tokens < 1:
            raise ValueError("positive Agent operation limits required")
        self._model = model
        self._progress = progress
        self._candidate_check = candidate_check
        self._allow_review_retry = allow_review_retry
        self._specialization = specialization
        self._memory = memory
        self._telemetry = telemetry
        self._max_cycles = max_cycles
        self._max_output_tokens = max_output_tokens
        if (personalization is None) != (personalization_task_ref is None):
            raise ValueError("Personalization requires an authorized task binding")
        self._personalization = personalization
        self._personalization_task_ref = personalization_task_ref

    async def step(self, input: IntentFormationInput) -> AgentStep:
        # Revalidate, including nested values, at semantic ingress.
        input = IntentFormationInput.model_validate_json(input.model_dump_json())
        if not supported_versions(
            input.versions.agent_definition, input.versions.prompt, input.versions.schema_version
        ):
            raise PortError(
                ControlError(
                    category=ErrorCategory.VERSION_INCOMPATIBLE, code="agent_version_mismatch"
                )
            )
        working = input.working_intent or WorkingIntent()
        review: FidelityReview | None = None
        evidence: list[ContextEvidence] = []
        known_refs = {input.latest_user_input.evidence_ref}
        capability_feedback: list[ContextLookupFeedback] = []
        advisory = (
            await self._personalization.retrieve(
                input.principal, self._personalization_task_ref, "intent_formation"
            )
            if self._personalization is not None and self._personalization_task_ref is not None
            else None
        )
        if advisory is not None:
            if (
                advisory.task_ref != self._personalization_task_ref
                or advisory.purpose != "intent_formation"
            ):
                raise PortError(
                    ControlError(
                        category=ErrorCategory.AUTHORIZATION_DENIED,
                        code="personalization_scope_mismatch",
                    )
                )
            self._telemetry.emit(
                TelemetryEvent(
                    name="intent.agent.personalization_context",
                    agent_run_id=input.agent_run_id,
                    trace_ref=input.agent_run_id,
                    attributes={"outcome": advisory.outcome, "items": len(advisory.narratives)},
                )
            )

        async def validate_advisory() -> None:
            if (
                advisory is not None
                and self._personalization is not None
                and not await self._personalization.revalidate(input.principal, advisory)
            ):
                self._telemetry.emit(
                    TelemetryEvent(
                        name="intent.agent.personalization_stale",
                        agent_run_id=input.agent_run_id,
                        trace_ref=input.agent_run_id,
                        attributes={"outcome": "REJECTED"},
                    )
                )
                raise PortError(
                    ControlError(
                        category=ErrorCategory.CONCURRENCY_CONFLICT,
                        code="personalization_snapshot_stale",
                    )
                )

        def context_scope(request: ContextRequest) -> tuple[ContextKind, tuple[str, ...]]:
            allowed = (
                input.conversation_evidence_refs
                if request.kind == ContextKind.CONVERSATION
                else input.authorized_context_refs
            )
            return request.kind, tuple(sorted(set(request.candidate_refs or allowed)))

        def event(name: str, revision: int) -> None:
            self._telemetry.emit(
                TelemetryEvent(
                    name=f"intent.agent.{name}",
                    agent_run_id=input.agent_run_id,
                    trace_ref=input.agent_run_id,
                    attributes={"revision": revision},
                )
            )

        def invalid(code: str) -> PortError:
            error = ControlError(category=ErrorCategory.INVALID_STRUCTURED_OUTPUT, code=code)
            reasons = {
                "agent_schema_validation": "SCHEMA_INVALID",
                "unknown_evidence_reference": "UNKNOWN_SUPPORT_REFERENCE",
                "working_revision_mismatch": "REVISION_MISMATCH",
                "fidelity_revision_mismatch": "REVISION_MISMATCH",
                "proposal_validation": "SCHEMA_INVALID",
            }
            if input.versions.agent_definition == AGENT_VERSION and code in reasons:
                # These are local checks AFTER a durable, returned model operation.
                # Adapter failures/unknown charges never gain this repair permission.
                return RepresentationError(
                    error,
                    ValidationFinding.model_validate(
                        {
                            "field_path": "candidate",
                            "reason": reasons[code],
                            "candidate_revision": working.revision,
                            "support_refs": sorted(known_refs)[:64],
                            "source_classes": [],
                        }
                    ),
                    working,
                )
            return PortError(error)

        def omit_advisory_after_rejection(error: PortError) -> bool:
            nonlocal advisory, working, review
            if (
                error.error.code != "unknown_evidence_reference"
                or advisory is None
                or not advisory.narratives
            ):
                return False
            # A rejected interpretation is not working meaning. Re-form from the
            # original trusted input without optional advice, once, within the
            # existing cycle/call limits. Final provenance checks remain strict.
            advisory = None
            working = input.working_intent or WorkingIntent()
            review = None
            event("personalization_omitted_after_provenance_rejection", working.revision)
            return True

        async def context(request: ContextRequest) -> None:
            previous = next(
                (
                    feedback
                    for feedback in reversed(capability_feedback)
                    if context_scope(feedback.request) == context_scope(request)
                    and feedback.outcome != ContextLookupOutcome.REPEATED_LOOKUP_SUPPRESSED
                ),
                None,
            )
            if (
                previous is not None
                and set(previous.available_basis_refs) == known_refs
                and not (previous.truncated and request.max_items > previous.request.max_items)
            ):
                # Rewording a need/reason or changing revision does not create
                # evidence. Give semantic feedback without repeating capability I/O.
                capability_feedback.append(
                    ContextLookupFeedback(
                        feedback_ref=f"capability_feedback:{len(capability_feedback)}",
                        request=request,
                        outcome=ContextLookupOutcome.REPEATED_LOOKUP_SUPPRESSED,
                        available_basis_refs=tuple(sorted(known_refs)),
                    )
                )
                event("repeated_context_lookup_suppressed", working.revision)
                return
            result = await self._memory.lookup(input.principal, request)
            if len(result.evidence) > request.max_items:
                raise invalid("context_bound_exceeded")
            allowed_refs = (
                set(input.conversation_evidence_refs)
                if request.kind == ContextKind.CONVERSATION
                else set(input.authorized_context_refs)
            )
            new_evidence = False
            for item in result.evidence:
                if item.evidence_ref not in allowed_refs or item.kind != request.kind:
                    raise invalid("unexpected_context_reference")
                if item not in evidence:
                    new_evidence = True
                    evidence.append(item)
                    known_refs.add(item.evidence_ref)
                    known_refs.update(item.source_refs)
            outcome = (
                ContextLookupOutcome.NO_RELEVANT_EVIDENCE
                if not result.evidence
                else (
                    ContextLookupOutcome.EVIDENCE_RETURNED
                    if new_evidence
                    else ContextLookupOutcome.NO_NEW_EVIDENCE
                )
            )
            capability_feedback.append(
                ContextLookupFeedback(
                    feedback_ref=f"capability_feedback:{len(capability_feedback)}",
                    request=request,
                    outcome=outcome,
                    returned_evidence_refs=tuple(item.evidence_ref for item in result.evidence),
                    available_basis_refs=tuple(sorted(known_refs)),
                    truncated=result.truncated,
                )
            )
            event(f"context_{outcome.value.lower()}", working.revision)

        if input.conversation_evidence_refs:
            await context(
                ContextRequest(
                    kind=ContextKind.CONVERSATION,
                    semantic_need="applicable conversation evidence",
                    reason="interpret the latest expression in its supplied conversation",
                    candidate_refs=input.conversation_evidence_refs,
                    max_items=len(input.conversation_evidence_refs),
                )
            )
        if input.pending_interaction is not None:
            event("user_response_applied", working.revision)

        for cycle in range(self._max_cycles):
            payload = {
                # No principal or trusted identity is supplied to or obtained from model output.
                "latest_user_input": input.latest_user_input.model_dump(mode="json"),
                "working_intent": working.model_dump(mode="json"),
                "next_revision": working.revision + 1,
                "evidence": [item.model_dump(mode="json") for item in evidence],
                "capability_feedback": [
                    feedback.model_dump(mode="json") for feedback in capability_feedback
                ],
                "available_context_refs": list(input.authorized_context_refs),
                "allowed_intent_evidence_refs": sorted(known_refs),
                "policy": input.policy.model_dump(mode="json"),
                "remaining_clarifications": max(
                    0, input.policy.clarification_budget - input.clarification_count
                ),
                "pending_interaction": (
                    input.pending_interaction.model_dump(mode="json")
                    if input.pending_interaction
                    else None
                ),
                "previous_review": review.model_dump(mode="json") if review else None,
            }
            if input.validation_feedback:
                payload["validation_feedback"] = [
                    item.model_dump(mode="json") for item in input.validation_feedback
                ]
            if advisory is not None:
                payload["advisory_personalization"] = advisory.model_payload()

            async def call(
                operation: str,
                output_type: type[Output],
                call_payload: dict[str, Any],
                operation_ref: str,
            ) -> Output:
                instructions = load_prompt(
                    "formation" if operation == "formation" else "fidelity", input.versions.prompt
                )
                await validate_advisory()
                scoped_model = (
                    self._specialization.model(
                        self._model,
                        responsibility="understand-need",
                        task_scope=(
                            "intent-formation" if operation == "formation" else "intent-evaluation"
                        ),
                        evaluator=operation != "formation",
                    )
                    if self._specialization is not None
                    else self._model
                )
                response = await scoped_model.generate(
                    ModelRequest(
                        operation_ref=operation_ref,
                        instructions=instructions,
                        input_json=json.dumps(call_payload, ensure_ascii=False),
                        prompt_version=f"{operation}-{input.versions.prompt}",
                        output_schema_version=SCHEMA_VERSION,
                        max_output_tokens=self._max_output_tokens,
                    ),
                    output_type,
                )
                await validate_advisory()
                # Defense in depth even if a replaceable adapter fails to validate.
                try:
                    value = output_type.model_validate_json(json.dumps(response.output))
                except ValidationError:
                    raise invalid("agent_schema_validation") from None
                allowed_support_refs = known_refs
                if output_type is FidelityReview:
                    # Capability history can support review findings, never
                    # WorkingIntent facts or proposal provenance.
                    allowed_support_refs = known_refs | {
                        feedback.feedback_ref for feedback in capability_feedback
                    }
                if not _support_refs(value).issubset(allowed_support_refs):
                    raise invalid("unknown_evidence_reference")
                return value

            operation_prefix = (
                f"{input.agent_run_id}:{input.latest_user_input.evidence_ref}:{cycle}"
            )
            if input.repair_round:
                operation_prefix += f":repair:{input.repair_round}"
            if advisory is not None:
                # Bind durable operation identity to this authorized consumption snapshot.
                # A changed snapshot must never replay an older personalized result.
                from pib.runtime.policy import fingerprint

                operation_prefix += ":personalization:" + fingerprint(advisory.model_payload())
            try:
                formed = await call(
                    "formation", FormationResponse, payload, f"{operation_prefix}:formation"
                )
            except PortError as error:
                if omit_advisory_after_rejection(error):
                    continue
                raise
            if formed.working_intent.revision != working.revision + 1:
                raise invalid("working_revision_mismatch")
            working = formed.working_intent
            if self._progress is not None:
                await self._progress(working, None)
            event("input_understood", working.revision)
            if working.unresolved_items:
                event("uncertainty_detected", working.revision)
            decision = formed.decision
            # A former review refers to the previous revision. It is feedback,
            # never a passing certification of the newly formed working state.
            if isinstance(decision, ContextDecision):
                event("authorized_context_requested", working.revision)
                await context(decision.request)
                continue
            if isinstance(decision, ClarifyDecision):
                enforce_limit(
                    input.clarification_count,
                    input.policy.clarification_budget,
                    input.agent_run_id,
                    "clarification_budget_exhausted",
                )
                if not set(decision.request.candidate_refs).issubset(known_refs):
                    raise invalid("unknown_candidate_reference")
                event("clarification_requested", working.revision)
                return AgentStep(working_intent=working, decision=decision)
            if isinstance(decision, StopDecision):
                event("cannot_faithfully_resolve", working.revision)
                return AgentStep(working_intent=working, decision=decision)
            if decision.action != SemanticAction.REVIEW_FIDELITY:
                continue
            if self._candidate_check is not None:
                await self._candidate_check(working)
            if review is not None and review.status == ReviewStatus.CLARIFY:
                raise invalid("review_clarify_not_addressed")
            # Candidate history is observable comparison data, not new user authority.
            # Retain it so review can detect material gaps lost in this revision.
            payload["previous_working_intent"] = payload["working_intent"]
            payload["working_intent"] = working.model_dump(mode="json")
            try:
                review = await call(
                    "fidelity", FidelityReview, payload, f"{operation_prefix}:fidelity"
                )
            except PortError as error:
                if omit_advisory_after_rejection(error):
                    continue
                raise
            if review.reviewed_revision != working.revision:
                raise invalid("fidelity_revision_mismatch")
            if self._progress is not None:
                await self._progress(working, review)
            event(f"fidelity_review_{review.status.value.lower()}", working.revision)
            if review.status != ReviewStatus.PASS:
                if not self._allow_review_retry:
                    raise invalid("intent_review_retry_not_admitted")
                continue
            refs = tuple(sorted(_support_refs(working)))
            try:
                proposal = IntentProposal(
                    semantic_payload=working,
                    provenance_refs=refs,
                    fidelity_review=review,
                    clarification_count=input.clarification_count,
                    agent_definition_version=input.versions.agent_definition,
                )
                step = AgentStep(
                    working_intent=working,
                    decision=ProposeDecision(
                        action=SemanticAction.PROPOSE_INTENT, proposal=proposal
                    ),
                    fidelity_review=review,
                )
            except ValidationError:
                raise invalid("proposal_validation") from None
            event("proposal_ready", working.revision)
            return step
        raise PortError(
            ControlError(
                category=ErrorCategory.RESOURCE_LIMIT_REACHED,
                code="semantic_cycle_limit",
                operation_ref=input.agent_run_id,
            )
        )
