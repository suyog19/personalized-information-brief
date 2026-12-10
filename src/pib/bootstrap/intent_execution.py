"""Responsibility #1 binding. Runtime control remains Intent-domain-neutral."""

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from pib.agents.intent_formation.agent import (
    IntentFormationAgent,
    RepresentationError,
    _support_refs,
)
from pib.agents.intent_formation.canonicalization import (
    CanonicalizationRequest,
    CanonicalizationService,
    CanonicalizationVersions,
    RepairableValidationError,
)
from pib.agents.intent_formation.models import (
    AgentStep,
    ClarifyDecision,
    FidelityReview,
    FormationPolicy,
    IntentFormationInput,
    PendingClarification,
    ProposeDecision,
    ResponseMode,
    StopDecision,
    UserInput,
    ValidationFinding,
    WorkingIntent,
)
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION, supported_versions
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.core.canonicalization import CanonicalizationResult
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract, VersionEnvelope
from pib.identity.models import Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.personalization import PersonalizationPort
from pib.memory.ports import MemoryPort
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.persistence.ports import CanonicalIntentRepository
from pib.runtime.execution import Intake, RuntimeRepository, StepResult
from pib.runtime.feasibility import RemainingSequence, sequence_scope
from pib.runtime.memory import DurableMemoryGateway
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import HumanInputRequest, ResumeRequest, StartRequest
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import (
    AgentRunRecord,
    OperationKind,
    OperationStatus,
    RuntimeOperationRecord,
)
from pib.specialization.consumption import SkillSelection

if TYPE_CHECKING:
    from pib.specialization.consumption import SpecializationSession


class IntentStartInput(Contract):
    conversation_id: str
    latest_user_input: UserInput
    conversation_evidence_refs: tuple[str, ...] = ()
    authorized_context_refs: tuple[str, ...] = ()
    policy: FormationPolicy = FormationPolicy()
    revision_base_version: int | None = None


class _ReviewSnapshotModel:
    def __init__(self, model: ModelPort) -> None:
        self.model = model
        self.reviewed: WorkingIntent | None = None
        self.personalization_fingerprint: str | None = None

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if request.prompt_version.startswith("fidelity-"):
            # Capture what was actually supplied to Fidelity, independently of proposal.
            self.reviewed = WorkingIntent.model_validate(
                json.loads(request.input_json)["working_intent"]
            )
            advisory = json.loads(request.input_json).get("advisory_personalization")
            self.personalization_fingerprint = (
                fingerprint(advisory) if advisory is not None else None
            )
        return await self.model.generate(request, output_type)


class _PersonalizationDispatchModel:
    """Fence each provider dispatch, including retries controlled by the Runtime."""

    def __init__(
        self, model: ModelPort, port: PersonalizationPort, principal: Principal, task_ref: str
    ) -> None:
        self.model, self.port, self.principal, self.task_ref = model, port, principal, task_ref

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        supplied = json.loads(request.input_json).get("advisory_personalization")
        if supplied is not None and supplied.get("snapshot_ref") is not None:
            current = await self.port.retrieve(self.principal, self.task_ref, "intent_formation")
            if fingerprint(current.model_payload()) != fingerprint(
                supplied
            ) or not await self.port.revalidate(self.principal, current):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "personalization_snapshot_stale")
        return await self.model.generate(request, output_type)


class IntentExecution:
    def __init__(
        self,
        *,
        model: ModelPort,
        memory_factory: Callable[[str], MemoryPort],
        canonical_factory: Callable[[str], CanonicalizationService],
        canonical_repository: CanonicalIntentRepository,
        operations: RuntimeOperationRepository,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
        input_token_price_usd: float = 0,
        output_token_price_usd: float = 0,
        runtime_state: RuntimeRepository | None = None,
        personalization: PersonalizationPort | None = None,
        personalization_task: Callable[[Principal, str], Awaitable[str | None]] | None = None,
        specialization_session: (
            Callable[[Principal, str], Awaitable["SpecializationSession | None"]] | None
        ) = None,
        allow_paid_repair: bool = True,
    ) -> None:
        self.model = model
        self.runtime_state = runtime_state
        self.memory_factory = memory_factory
        self.canonical_factory = canonical_factory
        self.canonical_repository = canonical_repository
        self.operations = operations
        self.authorization = authorization
        self.telemetry = telemetry
        self.input_token_price_usd = input_token_price_usd
        self.output_token_price_usd = output_token_price_usd
        if (personalization is None) != (personalization_task is None):
            raise ValueError("Personalization requires a trusted run-to-task resolver")
        self.personalization = personalization
        self.personalization_task = personalization_task
        self.specialization_session = specialization_session
        self.allow_paid_repair = allow_paid_repair

    async def prepare_start(self, request: StartRequest) -> Intake:
        value = IntentStartInput.model_validate(request.input)
        if request.agent_definition != request.versions.agent_definition or not supported_versions(
            request.versions.agent_definition,
            request.versions.prompt,
            request.versions.schema_version,
        ):
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "AGENT_VERSION_MISMATCH")
        if value.latest_user_input.kind != "NATURAL_LANGUAGE":
            raise fail(ErrorCategory.INVALID_OPERATION, "START_REQUIRES_USER_EXPRESSION")
        if value.policy.clarification_budget > request.limits.max_clarifications:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CLARIFICATION_POLICY_LIMIT")
        if len(value.conversation_evidence_refs) > 20 or len(value.authorized_context_refs) > 20:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONTEXT_INPUT_LIMIT")
        if any(
            len(ref.encode("utf-8")) > 512
            for ref in (
                value.conversation_id,
                value.latest_user_input.evidence_ref,
                *value.conversation_evidence_refs,
                *value.authorized_context_refs,
            )
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "REFERENCE_LIMIT")
        base = None
        if value.revision_base_version is not None:
            if value.revision_base_version < 1:
                raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_REVISION_BASE")
            base = await self.canonical_repository.get_version(
                request.principal, value.conversation_id, value.revision_base_version
            )
            if base is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "REVISION_BASE_UNAVAILABLE")
            if len(base.provenance_refs) > 20:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONTEXT_INPUT_LIMIT")
        conversation_refs = base.provenance_refs if base else value.conversation_evidence_refs
        if base and request.versions.agent_definition == AGENT_VERSION:
            conversation_refs = tuple(
                dict.fromkeys((*base.provenance_refs, *value.conversation_evidence_refs))
            )
            if len(conversation_refs) > 20:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CONTEXT_INPUT_LIMIT")
        semantic_input = IntentFormationInput(
            agent_run_id=request.agent_run_id,
            conversation_id=value.conversation_id,
            principal=request.principal,
            latest_user_input=value.latest_user_input,
            working_intent=WorkingIntent.model_validate(base.semantic_payload.model_dump())
            if base
            else None,
            conversation_evidence_refs=conversation_refs,
            authorized_context_refs=value.authorized_context_refs,
            policy=value.policy,
            versions=request.versions,
        )
        current = await self.canonical_repository.current(request.principal, value.conversation_id)
        return Intake(
            conversation_id=value.conversation_id,
            evidence=ConversationEvidence(
                evidence_ref=value.latest_user_input.evidence_ref,
                conversation_id=value.conversation_id,
                original_expression=value.latest_user_input.original_expression,
                role="user",
            ),
            working_state={
                "semantic_input": semantic_input.model_dump(mode="json"),
                "expected_canonical_version": base.version
                if base
                else current.version
                if current
                else None,
            },
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        previous = IntentFormationInput.model_validate(record.working_state["semantic_input"])
        response = UserInput.model_validate(request.response.payload)
        if (
            response.kind != "STRUCTURED_RESPONSE"
            or response.evidence_ref != request.response.evidence_ref
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_USER_RESPONSE")
        pending = previous.pending_interaction
        if pending is None:
            # Identical command replay is checked atomically by repository. The
            # previous accepted question remains retained in resumed semantic input.
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "INTERACTION_UNAVAILABLE")
        question = pending.request
        if response.skipped and not question.allow_skip:
            raise fail(ErrorCategory.INVALID_OPERATION, "SKIP_NOT_ALLOWED")
        if not set(response.selected_candidate_refs).issubset(question.candidate_refs):
            raise fail(ErrorCategory.INVALID_OPERATION, "UNKNOWN_SELECTED_CANDIDATE")
        if (
            question.response_mode == ResponseMode.SINGLE_SELECT
            and len(response.selected_candidate_refs) > 1
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "MULTIPLE_SINGLE_SELECTION")
        refs = tuple(
            dict.fromkeys(
                (*previous.conversation_evidence_refs, previous.latest_user_input.evidence_ref)
            )
        )
        resumed = IntentFormationInput.model_validate(
            {
                **previous.model_dump(),
                "latest_user_input": response,
                "conversation_evidence_refs": refs,
                "clarification_count": record.snapshot.usage.clarifications,
            }
        )
        state = {**record.working_state, "semantic_input": resumed.model_dump(mode="json")}
        return Intake(
            conversation_id=record.conversation_id,
            working_state=state,
            evidence=ConversationEvidence(
                evidence_ref=response.evidence_ref,
                conversation_id=record.conversation_id,
                original_expression=response.original_expression,
                role="user",
                derived_from_refs=response.selected_candidate_refs,
            ),
        )

    def step_identity(self, record: AgentRunRecord) -> str:
        value = IntentFormationInput.model_validate(record.working_state["semantic_input"])
        identity = value.latest_user_input.evidence_ref
        if record.snapshot.versions.agent_definition == AGENT_VERSION:
            identity += f":repair:{value.repair_round}:" + (
                "commit" if record.working_state.get("pending_proposal") else "form"
            )
        return identity

    async def step(self, record: AgentRunRecord) -> StepResult:
        try:
            return await self._step(record)
        except PortError:
            raise
        except Exception:
            if record.snapshot.versions.agent_definition != AGENT_VERSION:
                raise
            # Retain receipts/progress and stop; raw exception text is not product
            # content and an unclassified failure never authorizes paid redispatch.
            raise fail(
                ErrorCategory.INVALID_OPERATION,
                "INTENT_EXECUTION_UNCLASSIFIED",
                record.snapshot.agent_run_id,
            ) from None

    async def _step(self, record: AgentRunRecord) -> StepResult:
        semantic_input = IntentFormationInput.model_validate(record.working_state["semantic_input"])
        if semantic_input.repair_round and not self.allow_paid_repair:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "E001_PAID_REPAIR_NOT_ADMITTED")
        if record.working_state.get("pending_proposal"):
            step = AgentStep.model_validate(record.working_state["last_step"])
            reviewed = WorkingIntent.model_validate(record.working_state["reviewed_payload"])
            return await self._commit(
                record, semantic_input, step, reviewed, dict(record.working_state)
            )
        specialization = (
            await self.specialization_session(record.principal, record.snapshot.agent_run_id)
            if self.specialization_session is not None
            else None
        )
        task_ref = (
            await self.personalization_task(record.principal, record.snapshot.agent_run_id)
            if self.personalization_task is not None
            else None
        )
        provider: ModelPort = self.model
        if self.personalization is not None and task_ref is not None:
            provider = _PersonalizationDispatchModel(
                provider, self.personalization, record.principal, task_ref
            )

        def repair_tail_roles(
            request: ModelRequest, output_type: type[BaseModel]
        ) -> dict[str, int]:
            if output_type is FidelityReview:
                return {}
            if output_type is SkillSelection:
                metadata = request.specialization or {}
                if (
                    metadata.get("phase") != "selection"
                    or type(metadata.get("evaluator")) is not bool
                ):
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "REPAIR_CAPACITY_UNKNOWN")
                if metadata["evaluator"]:
                    return {"general": 1}  # The independently specialized Fidelity call.
                roles = {
                    "planning": 1,
                    "general": 1,
                }  # Formation after actor selection, then review.
            elif output_type is FormationResponse:
                roles = {"general": 1}
            else:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "REPAIR_CAPACITY_UNKNOWN")
            if specialization is not None:
                pending = specialization.pending_selection_calls(
                    (("understand-need", "intent-evaluation", True),)
                )
                if pending:
                    roles["decision"] = pending
            return roles

        async def repair_admission(
            request: ModelRequest, output_type: type[BaseModel]
        ) -> RemainingSequence | None:
            if not semantic_input.repair_round:
                return None
            lookup = getattr(self.operations, "operation", None)
            safe = getattr(self.operations, "authority_wait_safe", None)
            if lookup is None or safe is None or self.runtime_state is None:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "REPAIR_CAPACITY_UNKNOWN")
            if await lookup(record.principal, record.snapshot.agent_run_id, request.operation_ref):
                return None  # Exact durable replay owns any ambiguous dispatch.
            if not await safe(record.principal, record.snapshot.agent_run_id):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "REPAIR_UNRESOLVED_OPERATION")
            policy = record.limits.output_capacity_policy
            if policy is None:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "REPAIR_CAPACITY_UNKNOWN")
            roles = repair_tail_roles(request, output_type)
            return RemainingSequence(
                scope_fingerprint=sequence_scope(
                    record.principal,
                    record.snapshot.agent_run_id,
                    record.limits,
                    record.snapshot.versions.model_dump(mode="json"),
                ),
                plan_fingerprint=fingerprint(
                    ["intent-repair-v0.1", semantic_input.repair_round, roles]
                ),
                funding_fingerprint=fingerprint(record.limits.model_dump(mode="json")),
                operation_ref=request.operation_ref,
                tail_tokens=sum(
                    calls
                    * (
                        policy.profile(role).max_input_bytes
                        + policy.profile(role).max_output_tokens
                    )
                    for role, calls in roles.items()
                ),
                tail_cost_usd=sum(
                    calls
                    * (
                        policy.profile(role).max_input_bytes * self.input_token_price_usd
                        + policy.profile(role).max_output_tokens * self.output_token_price_usd
                    )
                    for role, calls in roles.items()
                ),
                tail_model_calls=sum(roles.values()),
                tail_steps=1,  # Canonical checkpoint still has to fit.
            )

        durable_model = DurableModelGateway(
            provider=provider,
            repository=self.operations,
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            conversation_id=record.conversation_id,
            versions=record.snapshot.versions,
            telemetry=self.telemetry,
            timeout_seconds=record.limits.operation_timeout_seconds,
            output_capacity_policy=record.limits.output_capacity_policy,
            input_token_price_usd=self.input_token_price_usd,
            output_token_price_usd=self.output_token_price_usd,
            admission_check=repair_admission if semantic_input.repair_round else None,
            funded_sequence_roles=repair_tail_roles
            if semantic_input.repair_round
            and self.input_token_price_usd > 0
            and self.output_token_price_usd > 0
            else None,
        )
        model = _ReviewSnapshotModel(durable_model)
        memory_provider: MemoryPort = self.memory_factory(record.conversation_id)
        memory = DurableMemoryGateway(
            provider=memory_provider,
            repository=self.operations,
            authorization=self.authorization,
            telemetry=self.telemetry,
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            step_ref=self.step_identity(record),
            allowed_refs=tuple(
                dict.fromkeys(
                    (
                        *semantic_input.conversation_evidence_refs,
                        *semantic_input.authorized_context_refs,
                    )
                )
            ),
            timeout_seconds=record.limits.operation_timeout_seconds,
        )

        last_working = semantic_input.working_intent or WorkingIntent()

        async def progress(working: WorkingIntent, review: FidelityReview | None) -> None:
            nonlocal last_working
            last_working = working
            if self.runtime_state is None:
                return
            current = await self.runtime_state.get(record.principal, record.snapshot.agent_run_id)
            if current.snapshot.status == "CANCELLED":
                raise fail(ErrorCategory.RUN_CANCELLED, "RUN_CANCELLED")
            if self.step_identity(current) != self.step_identity(record):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_WORKER")
            next_record = current.model_copy(
                update={
                    "snapshot": current.snapshot.model_copy(
                        update={"revision": current.snapshot.revision + 1}
                    ),
                    "working_state": {
                        **current.working_state,
                        "formation_progress": {
                            "working_intent": working.model_dump(mode="json"),
                            "review": review.model_dump(mode="json") if review else None,
                        },
                    },
                }
            )
            await self.runtime_state.checkpoint(next_record, current.snapshot.revision)

        checked_candidate: WorkingIntent | None = None

        async def candidate_check(working: WorkingIntent) -> None:
            nonlocal checked_candidate
            checked_candidate = working
            await self.canonical_factory(record.snapshot.agent_run_id).check_candidate(
                principal=record.principal,
                conversation_id=record.conversation_id,
                payload=working,
                provenance_refs=tuple(sorted(_support_refs(working))),
                current_user_evidence_ref=semantic_input.latest_user_input.evidence_ref,
                operation_ref=self.step_identity(record) + ":candidate-check",
            )

        agent = IntentFormationAgent(
            candidate_check=candidate_check
            if record.snapshot.versions.agent_definition == AGENT_VERSION
            else None,
            progress=progress
            if record.snapshot.versions.agent_definition == AGENT_VERSION
            else None,
            model=model,
            memory=memory,
            telemetry=self.telemetry,
            max_output_tokens=record.limits.max_output_tokens,
            allow_review_retry=self.allow_paid_repair,
            personalization=self.personalization if task_ref is not None else None,
            personalization_task_ref=task_ref,
            specialization=specialization,
        )
        try:
            step = await agent.step(semantic_input)
        except RepresentationError as error:
            return self._repair(
                semantic_input,
                error.working,
                error.finding,
                dict(record.working_state),
                "agent:" + self.step_identity(record),
            )
        except RepairableValidationError as error:
            assert checked_candidate is not None
            return self._repair(
                semantic_input,
                checked_candidate,
                error.finding,
                dict(record.working_state),
                "preflight:" + self.step_identity(record),
            )
        except PortError as error:
            # Exact gateway schema failure with a durable settled receipt only.
            # Uncertain charge, generic provider error and unclassified errors stop.
            lookup = getattr(self.operations, "operation", None)
            safe = getattr(self.operations, "authority_wait_safe", None)
            receipt = error.error.model_execution
            if (
                record.snapshot.versions.agent_definition == AGENT_VERSION
                and error.error.code == "MODEL_OUTPUT_SCHEMA"
                and receipt is not None
                and receipt.phase == "AFTER_RESPONSE"
                and lookup is not None
                and safe is not None
            ):
                operation = await lookup(
                    record.principal, record.snapshot.agent_run_id, receipt.operation_ref
                )
                if (
                    operation is not None
                    and operation.status == OperationStatus.FAILED
                    and operation.attribution.get("financial_outcome") == "RECORDED"
                    and await safe(record.principal, record.snapshot.agent_run_id)
                ):
                    return self._repair(
                        semantic_input,
                        last_working,
                        ValidationFinding(
                            field_path="provider_response",
                            reason="SCHEMA_INVALID",
                            candidate_revision=last_working.revision,
                            support_refs=(semantic_input.latest_user_input.evidence_ref,),
                            source_classes=(),
                        ),
                        dict(record.working_state),
                        receipt.operation_ref,
                    )
            raise
        state = {**record.working_state, "last_step": step.model_dump(mode="json")}
        updated = {**semantic_input.model_dump(), "working_intent": step.working_intent}
        state["semantic_input"] = IntentFormationInput.model_validate(updated).model_dump(
            mode="json"
        )
        decision = step.decision
        if isinstance(decision, ClarifyDecision):
            interaction_ref = "interaction:" + fingerprint(
                [
                    record.snapshot.agent_run_id,
                    self.step_identity(record),
                    step.working_intent.revision,
                ]
            )
            pending = PendingClarification(
                interaction_ref=interaction_ref, request=decision.request
            )
            updated["pending_interaction"] = pending
            state["semantic_input"] = IntentFormationInput.model_validate(updated).model_dump(
                mode="json"
            )
            return StepResult(
                working_state=state,
                pending_input=HumanInputRequest(
                    interaction_ref=interaction_ref,
                    input_schema_version="intent-response-v0.1",
                    payload=decision.request.model_dump(mode="json"),
                ),
            )
        if isinstance(decision, StopDecision):
            state["semantic_outcome"] = decision.outcome.model_dump(mode="json")
            return StepResult(working_state=state, semantic_terminal=True)
        if not isinstance(decision, ProposeDecision) or model.reviewed is None:
            raise fail(ErrorCategory.INVALID_OPERATION, "UNSUPPORTED_AGENT_HANDOFF")
        if record.snapshot.versions.agent_definition == AGENT_VERSION:
            state["reviewed_payload"] = model.reviewed.model_dump(mode="json")
            # Keep only the dependency identity, never retrieved narrative prose.
            state["personalization_dependency"] = (
                {"task_ref": task_ref, "fingerprint": model.personalization_fingerprint}
                if model.personalization_fingerprint is not None
                else None
            )
            state["pending_proposal"] = True
            return StepResult(working_state=state)
        return await self._commit(record, semantic_input, step, model.reviewed, state)

    async def _commit(
        self,
        record: AgentRunRecord,
        semantic_input: IntentFormationInput,
        step: AgentStep,
        reviewed: WorkingIntent,
        state: dict[str, Any],
    ) -> StepResult:
        assert isinstance(step.decision, ProposeDecision)
        decision = step.decision
        operation_ref = record.snapshot.agent_run_id + ":canonicalize"
        if record.snapshot.versions.agent_definition == AGENT_VERSION:
            operation_ref += ":" + fingerprint(decision.proposal.model_dump(mode="json"))
        versions: VersionEnvelope = record.snapshot.versions
        request = CanonicalizationRequest(
            operation_ref=operation_ref,
            idempotency_key=operation_ref,
            principal=record.principal,
            conversation_id=record.conversation_id,
            proposal=decision.proposal,
            reviewed_payload=reviewed,
            current_user_evidence_ref=semantic_input.latest_user_input.evidence_ref,
            intent_semantics_version="v0.1",
            expected_current_version=record.working_state["expected_canonical_version"],
            version_attribution=CanonicalizationVersions(
                agent_definition_version=versions.agent_definition,
                agent_contract_version=versions.agent_contract,
                prompt_version=versions.prompt,
                schema_version=versions.schema_version,
                semantic_policy_version=versions.semantic_policy,
            ),
        )
        operation = RuntimeOperationRecord(
            agent_run_id=record.snapshot.agent_run_id,
            operation_ref=operation_ref,
            kind=OperationKind.CANONICALIZE,
            status=OperationStatus.STARTED,
            request_fingerprint=fingerprint(request.model_dump(mode="json")),
            request_snapshot=request.model_dump(mode="json"),
            attribution={"capability": "canonicalize-v0.1"},
        )
        claimed = await self.operations.begin_operation(record.principal, operation)
        canonical_started = time.monotonic()
        # Independent canonical authorization is required even on ledger replay.
        service: CanonicalizationService = self.canonical_factory(record.snapshot.agent_run_id)

        async def before_accept() -> None:
            dependency = state.get("personalization_dependency")
            if dependency is None:
                if "personalization_dependency" in state:
                    return
                # An older staged record without a dependency cannot prove disuse.
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "personalization_snapshot_stale")
            if self.personalization is None or self.personalization_task is None:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "personalization_snapshot_stale")
            task_ref = await self.personalization_task(
                record.principal, record.snapshot.agent_run_id
            )
            if task_ref is None or task_ref != dependency["task_ref"]:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "personalization_snapshot_stale")
            current = await self.personalization.retrieve(
                record.principal, task_ref, "intent_formation"
            )
            if (
                current.task_ref != task_ref
                or current.purpose != "intent_formation"
                or fingerprint(current.model_payload()) != dependency["fingerprint"]
                or not await self.personalization.revalidate(record.principal, current)
            ):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "personalization_snapshot_stale")

        async def canonicalize() -> CanonicalizationResult:
            if record.snapshot.versions.agent_definition == AGENT_VERSION:
                return await service.canonicalize(request, before_accept=before_accept)
            return await service.canonicalize(request)

        try:
            async with asyncio.timeout(record.limits.operation_timeout_seconds):
                result = await canonicalize()
        except PortError as error:
            if error.error.category != ErrorCategory.PERSISTENCE_UNAVAILABLE:
                await self.operations.finish_operation(
                    record.principal,
                    RuntimeOperationRecord.model_validate(
                        {
                            **claimed.model_dump(),
                            "status": OperationStatus.FAILED,
                            "error": error.error,
                            "error_code": error.error.code,
                        }
                    ),
                )
            if (
                isinstance(error, RepairableValidationError)
                and record.snapshot.versions.agent_definition == AGENT_VERSION
            ):
                return self._repair(
                    semantic_input, step.working_intent, error.finding, state, operation_ref
                )
            raise
        except TimeoutError:
            # Reconcile the atomic canonical operation before declaring timeout.
            # Its idempotency key is safe to replay; this never bypasses IAM.
            try:
                async with asyncio.timeout(record.limits.operation_timeout_seconds):
                    result = await canonicalize()
            except TimeoutError:
                raise fail(ErrorCategory.TIMEOUT, "CANONICAL_TIMEOUT", operation_ref) from None
        if claimed.status != OperationStatus.SUCCEEDED:
            await self.operations.finish_operation(
                record.principal,
                RuntimeOperationRecord.model_validate(
                    {
                        **claimed.model_dump(),
                        "status": OperationStatus.SUCCEEDED,
                        "result": result.model_dump(mode="json"),
                    }
                ),
                {"latency_ms": round((time.monotonic() - canonical_started) * 1000)},
            )
        state["pending_proposal"] = False
        state["canonical_request"] = request.model_dump(mode="json")
        state["canonical_receipt"] = result.receipt.model_dump(mode="json")
        return StepResult(
            working_state=state,
            result_ref=f"{result.receipt.canonical_ref}@{result.receipt.version}",
        )

    def _repair(
        self,
        semantic_input: IntentFormationInput,
        working: WorkingIntent,
        finding: ValidationFinding,
        state: dict[str, Any],
        operation_ref: str,
    ) -> StepResult:
        signature = fingerprint(finding.model_dump(exclude={"candidate_revision"}))
        history = list(state.get("validation_history", []))
        repeated = any(item["signature"] == signature for item in history)
        history.append(
            {
                "signature": signature,
                "finding": finding.model_dump(mode="json"),
                "operation_ref": operation_ref,
            }
        )
        state["validation_history"] = history
        state["formation_progress"] = {
            "working_intent": working.model_dump(mode="json"),
            "review": None,
        }
        state["pending_proposal"] = False
        state["recovery_route"] = "repair"
        if not self.allow_paid_repair or repeated or semantic_input.repair_round >= 2:
            state["interruption"] = "REPAIR_EXHAUSTED"
            return StepResult(working_state=state, semantic_terminal=True)
        revised = IntentFormationInput.model_validate(
            {
                **semantic_input.model_dump(),
                "working_intent": working,
                "validation_feedback": [finding],
                "repair_round": semantic_input.repair_round + 1,
                "pending_interaction": None,
            }
        )
        state["semantic_input"] = revised.model_dump(mode="json")
        return StepResult(working_state=state)
