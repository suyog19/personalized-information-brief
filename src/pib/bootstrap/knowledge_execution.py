"""Learning ExecutionPort on the existing domain-neutral durable Runtime.

Only references and safe outcomes enter Runtime checkpoints or Dapr history.
The semantic learner or ModelPort is injected; credentials stay outside this module.
"""

import json
import math
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.evidence import PostgresConversationRepository
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, prepare_request
from pib.agents.knowledge_learning.independent import IndependentlyReviewedLearning
from pib.agents.knowledge_learning.models import LearningResponse
from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    RestoreFence,
    TrackingTaskScope,
)
from pib.application.learning_privacy_outputs import learning_output_privacy_text
from pib.application.user_knowledge_learning import (
    LearningCoordinator,
    LearningSignal,
    SemanticLearningPort,
)
from pib.application.user_understanding import PrivacyReview, UserUnderstandingService
from pib.bootstrap.learning_semantics import DurableLearningSemantics
from pib.core.errors import ErrorCategory, PortError
from pib.core.feedback import FeedbackLearningContext
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.learning import EvidenceContext
from pib.memory.task_privacy import TypedTaskPrivacyReview
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResumeRequest, StartRequest
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord
from pib.specialization.consumption import selection_privacy_document

if TYPE_CHECKING:
    from pib.specialization.consumption import SpecializationSession


class KnowledgeLearningExecution:
    def __init__(
        self,
        database: Database,
        semantics: SemanticLearningPort | None,
        privacy: PrivacyReview,
        restore_fence: RestoreFence,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
        model: ModelPort | None = None,
        input_token_price_usd: float = 0,
        output_token_price_usd: float = 0,
        feedback_source_check: Callable[[Principal, tuple[str, ...]], Awaitable[None]]
        | None = None,
        specialization_session: (
            Callable[[Principal, str], Awaitable["SpecializationSession | None"]] | None
        ) = None,
    ) -> None:
        if semantics is None and model is None:
            raise ValueError("A semantic learner or ModelPort is required")
        if model is not None and not all(
            math.isfinite(price) and price > 0
            for price in (input_token_price_usd, output_token_price_usd)
        ):
            raise ValueError("Real learning requires explicit positive finite token prices")
        self.database = database
        self.semantics = semantics
        self.privacy = privacy
        self.restore_fence = restore_fence
        self.authorization = authorization
        self.telemetry = telemetry
        self.evidence = PostgresLearningEvidence(database)
        self.model = model
        self.input_token_price_usd = input_token_price_usd
        self.output_token_price_usd = output_token_price_usd
        self.feedback_source_check = feedback_source_check
        self.specialization_session = specialization_session
        self.conversation_dispatch_guard: Callable[[AgentRunRecord], Awaitable[None]] | None = None
        self.feedback_contexts: (
            Callable[[Principal, tuple[str, ...]], Awaitable[tuple[FeedbackLearningContext, ...]]]
            | None
        ) = None
        self.feedback_context_check: (
            Callable[
                [Principal, tuple[str, ...], tuple[FeedbackLearningContext, ...]], Awaitable[None]
            ]
            | None
        ) = None

    async def prepare_start(self, request: StartRequest) -> Intake:
        if request.input.get("mode") == "CORRECTION":
            return await self._prepare_correction(request)
        if not await self.restore_fence.verify():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESTORE_RECONCILIATION_REQUIRED")
        authorization = await self.authorization.authorize(
            AuthorizationRequest(
                principal=request.principal,
                action="pii.knowledge.learn",
                resource_ref="knowledge:owner",
            )
        )
        if not authorization.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_AUTHORIZATION_DENIED")
        if request.agent_definition != "knowledge-learning-v0.1":
            raise fail(ErrorCategory.INVALID_OPERATION, "UNKNOWN_AGENT")
        value = request.input
        refs = value.get("evidence_refs", [])
        mode = value.get("mode")
        event = value.get("event_ref")
        generation = value.get("expected_generation")
        cursor = value.get("cursor_ref")
        if (
            set(value)
            - {
                "evidence_refs",
                "mode",
                "event_ref",
                "expected_generation",
                "cursor_ref",
                "reflection_checkpoint_ref",
                "reflection_as_of",
            }
            or mode not in {"IMMEDIATE", "REFLECTIVE"}
            or not isinstance(event, str)
            or not event.strip()
            or not isinstance(generation, int)
            or isinstance(generation, bool)
            or not isinstance(refs, list)
            or not all(isinstance(ref, str) for ref in refs)
            or (cursor is not None and not isinstance(cursor, str))
            or (mode == "REFLECTIVE" and (not isinstance(cursor, str) or not cursor.strip()))
            or (
                value.get("reflection_checkpoint_ref") is not None
                and not isinstance(value["reflection_checkpoint_ref"], str)
            )
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_LEARNING_EVENT")
        try:
            await self.evidence.resolve(request.principal, tuple(str(ref) for ref in refs))
        except KnowledgeDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_EVIDENCE_DENIED") from None
        conversation = "learning:" + fingerprint([request.principal.model_dump(), event])
        working_state = dict(value)
        if mode == "REFLECTIVE":
            as_of = value.get("reflection_as_of", datetime.now(UTC).isoformat())
            if not isinstance(as_of, str):
                raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_REFLECTION_TIME")
            try:
                parsed = datetime.fromisoformat(as_of)
                if parsed.tzinfo is None or parsed > datetime.now(UTC):
                    raise ValueError("Timezone required")
            except ValueError:
                raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_REFLECTION_TIME") from None
            working_state["reflection_as_of"] = as_of
        await self.evidence.register_event(
            request.principal,
            event,
            fingerprint(dict(value)),
            request.agent_run_id,
        )
        return Intake(
            conversation_id=conversation,
            evidence=ConversationEvidence(
                evidence_ref=conversation,
                conversation_id=conversation,
                original_expression="Learning event references only",
                role="system",
            ),
            working_state=working_state,
        )

    async def _prepare_correction(self, request: StartRequest) -> Intake:
        if not await self.restore_fence.verify():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESTORE_RECONCILIATION_REQUIRED")
        allowed = await self.authorization.authorize(
            AuthorizationRequest(
                principal=request.principal,
                action="pii.knowledge.manage",
                resource_ref="knowledge:owner",
            )
        )
        value = request.input
        statement, event, generation = (
            value.get("statement"),
            value.get("event_ref"),
            value.get("expected_generation"),
        )
        if not allowed.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "KNOWLEDGE_MANAGEMENT_DENIED")
        if (
            request.agent_definition != "knowledge-learning-v0.1"
            or set(value) != {"mode", "statement", "event_ref", "expected_generation"}
            or not isinstance(statement, str)
            or not statement.strip()
            or len(statement) > 16000
            or not isinstance(event, str)
            or not event.strip()
            or type(generation) is not int
            or generation < 0
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_CORRECTION")
        # Only the independent policy-approved statement enters owned evidence.
        from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data

        if contains_obvious_secret_or_payment_data(
            statement
        ) or not await self.privacy.permit_narrative(request.principal, statement):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CORRECTION_PRIVACY_DENIED")
        conversation = "management:" + fingerprint([request.principal.model_dump(), event])
        return Intake(
            conversation_id=conversation,
            evidence=ConversationEvidence(
                evidence_ref=conversation,
                conversation_id=conversation,
                original_expression=statement,
                role="user",
            ),
            working_state={
                "event_ref": event,
                "mode": "CORRECTION",
                "expected_generation": generation,
            },
        )

    async def _correct(self, record: AgentRunRecord) -> StepResult:
        source = await PostgresConversationRepository(self.database).get(
            record.principal, record.conversation_id
        )
        if source is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CORRECTION_SOURCE_UNAVAILABLE")
        repo = PostgresUserKnowledgeRepository(self.database, record.snapshot.agent_run_id)
        generation = int(str(record.working_state["expected_generation"]))
        event = str(record.working_state["event_ref"])
        signal = LearningSignal(
            "management:" + fingerprint(event),
            (),
            "CORRECTION",
            generation + 1,
            (source.original_expression,),
            tuple(replace(n, evidence_refs=()) for n in await repo.list_active(record.principal)),
        )
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo, self.privacy),
            self.authorization,
            self.restore_fence,
            TrackingTaskScope(PostgresTrackingRepository(self.database)),
            self._learner(
                record,
                signal,
                specialization=(
                    await self.specialization_session(
                        record.principal, record.snapshot.agent_run_id
                    )
                    if self.specialization_session is not None
                    else None
                ),
            ),
        )
        try:
            await capability.correct(
                record.principal,
                statement=source.original_expression,
                expected_generation=generation,
                idempotency_key=event,
            )
            outcome = await repo.batch_status(record.principal, signal.event_ref) or "NO_CHANGE"
        except KnowledgeConflict:
            outcome = "STALE"
        except KnowledgeDenied:
            outcome = "DENIED"
        return StepResult(
            working_state={"event_ref": event, "outcome": outcome},
            result_ref="knowledge-management:" + outcome,
            semantic_terminal=True,
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "LEARNING_NOT_INTERACTIVE")

    def step_identity(self, record: AgentRunRecord) -> str:
        return "learning:" + str(record.working_state["event_ref"])

    async def step(self, record: AgentRunRecord) -> StepResult:
        if self.conversation_dispatch_guard is not None:
            from pib.model.guarded import model_dispatch_scope

            async def check() -> None:
                assert self.conversation_dispatch_guard is not None
                await self.conversation_dispatch_guard(record)

            async with model_dispatch_scope(check):
                return await self._dispatch_step(record)
        return await self._dispatch_step(record)

    async def _dispatch_step(self, record: AgentRunRecord) -> StepResult:
        if record.working_state.get("mode") == "CORRECTION":
            return await self._correct(record)
        if record.working_state.get("mode") == "REFLECTIVE":
            async with self.evidence.reflection_scope(record.principal) as acquired:
                if not acquired:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "REFLECTION_ALREADY_RUNNING")
                return await self._step(record)
        return await self._step(record)

    def _learner(
        self,
        record: AgentRunRecord,
        signal: LearningSignal,
        contexts: tuple[FeedbackLearningContext, ...] = (),
        *,
        specialization: "SpecializationSession | None" = None,
    ) -> SemanticLearningPort:
        if any(e.source_ref.startswith("atf_") for e in signal.evidence_context) or any(
            ref.startswith("feedback-learning:")
            for narrative in signal.current_narratives
            for ref in narrative.evidence_refs
        ):
            if (
                record.snapshot.versions.capability_versions.get("feedback-learning-review")
                != "v0.1"
                or self.model is None
                or self.feedback_source_check is None
                or self.feedback_contexts is None
            ):
                raise KnowledgeDenied("Independently reviewed feedback learning unavailable")

            async def check() -> None:
                if not await self.restore_fence.verify():
                    raise KnowledgeDenied("Restore reconciliation required")
                allowed = await self.authorization.authorize(
                    AuthorizationRequest(
                        principal=record.principal,
                        action="pii.knowledge.learn",
                        resource_ref="knowledge:owner",
                    )
                )
                if not allowed.allowed:
                    raise KnowledgeDenied("Learning denied")
                await self.evidence.resolve(record.principal, signal.evidence_refs)
                repository = PostgresUserKnowledgeRepository(self.database)
                if (
                    not (await repository.controls(record.principal)).learning_enabled
                    or await repository.generation(record.principal) != signal.expected_generation
                ):
                    raise KnowledgeDenied("Learning generation changed")
                assert self.feedback_source_check is not None
                await self.feedback_source_check(
                    record.principal,
                    tuple(
                        sorted(
                            set(signal.evidence_refs)
                            | {ref for n in signal.current_narratives for ref in n.evidence_refs},
                        )
                    ),
                )

                assert self.feedback_contexts is not None
                current_refs = tuple(
                    sorted(
                        set(signal.evidence_refs)
                        | {ref for n in signal.current_narratives for ref in n.evidence_refs}
                    )
                )
                if self.feedback_context_check is not None:
                    await self.feedback_context_check(record.principal, current_refs, contexts)
                else:
                    current_contexts = await self.feedback_contexts(record.principal, current_refs)
                    if current_contexts != contexts:
                        raise KnowledgeDenied("Feedback learning context changed")

            async def screen(
                request: ModelRequest, response: ModelResponse, output_type: type[BaseModel]
            ) -> None:
                selection = selection_privacy_document(request, response, output_type)
                if selection is not None:
                    permitted = (
                        await self.privacy.permit_task_context(record.principal, selection)
                        if isinstance(self.privacy, TypedTaskPrivacyReview)
                        else await self.privacy.permit_narrative(
                            record.principal, selection.projected_json
                        )
                    )
                    if not permitted:
                        raise KnowledgeDenied("Learning selection privacy denied")
                    return
                text = learning_output_privacy_text(request, response.output, output_type, signal)
                if contains_obvious_secret_or_payment_data(text):
                    raise KnowledgeDenied("Learning output privacy denied")
                if not await self.privacy.permit_narrative(record.principal, text):
                    raise KnowledgeDenied("Learning output privacy denied")

            model = DurableModelGateway(
                provider=RevalidatingModel(
                    self.model, check, typed_screen=screen, preserve_receipt=True
                ),
                repository=PostgresFeedbackRuntimeRepository(
                    self.database, record.snapshot.versions
                ),
                principal=record.principal,
                agent_run_id=record.snapshot.agent_run_id,
                conversation_id=record.conversation_id,
                versions=record.snapshot.versions,
                telemetry=self.telemetry,
                timeout_seconds=record.limits.operation_timeout_seconds,
                output_capacity_policy=record.limits.output_capacity_policy,
                input_token_price_usd=self.input_token_price_usd,
                output_token_price_usd=self.output_token_price_usd,
            )
            author_model = (
                specialization.model(
                    model, responsibility="learn-and-adapt", task_scope="knowledge-learning"
                )
                if specialization is not None
                else model
            )
            critic_model = (
                specialization.model(
                    model,
                    responsibility="learn-and-adapt",
                    task_scope="learning-evaluation",
                    evaluator=True,
                )
                if specialization is not None
                else model
            )
            return IndependentlyReviewedLearning(
                author_model,
                check,
                record.limits.max_output_tokens,
                contexts,
                critic_model=critic_model,
            )
        if self.model is not None and specialization is not None:
            return self._specialized_learner(record, signal, specialization)
        learner = self.semantics
        attribution: dict[str, object] = {}
        usage = None
        if self.model is not None:
            agent = KnowledgeLearningAgent(self.model, record.limits.max_output_tokens)
            learner = agent
            request = prepare_request(signal, record.limits.max_output_tokens)
            input_bound = (
                len(request.instructions.encode("utf-8"))
                + len(request.input_json.encode("utf-8"))
                + len(json.dumps(structured_schema(LearningResponse)).encode("utf-8"))
                + 1024
            )
            reserved_cost = (
                input_bound * self.input_token_price_usd
                + request.max_output_tokens * self.output_token_price_usd
            )
            attribution = {
                "provider": record.snapshot.versions.model_provider,
                "model": record.snapshot.versions.model,
                "prompt_version": request.prompt_version,
                "schema_version": request.output_schema_version,
                "max_output_tokens": request.max_output_tokens,
                "token_reservation": input_bound + request.max_output_tokens,
                "cost_reservation": reserved_cost,
            }

            def measured_usage() -> dict[str, int | float]:
                # Unknown usage is conservatively charged at the reservation.
                measured = agent.response.usage if agent.response else None
                inputs = (
                    measured.input_tokens
                    if measured and measured.input_tokens is not None
                    else input_bound
                )
                outputs = (
                    measured.output_tokens
                    if measured and measured.output_tokens is not None
                    else request.max_output_tokens
                )
                return {
                    "input_tokens": inputs,
                    "output_tokens": outputs,
                    "cost_usd": (
                        measured.cost_usd
                        if measured and measured.cost_usd is not None
                        else inputs * self.input_token_price_usd
                        + outputs * self.output_token_price_usd
                    ),
                    "latency_ms": measured.latency_ms or 0 if measured else 0,
                }

            usage = measured_usage
        assert learner is not None
        return DurableLearningSemantics(
            learner,
            PostgresFeedbackRuntimeRepository(self.database, record.snapshot.versions),
            record.snapshot.agent_run_id,
            record.limits.operation_timeout_seconds,
            self.telemetry,
            self.privacy,
            attribution,
            usage,
        )

    def _specialized_learner(
        self,
        record: AgentRunRecord,
        signal: LearningSignal,
        specialization: "SpecializationSession",
    ) -> SemanticLearningPort:
        """Opted-in selection and learning each use existing durable call accounting.

        The generic coarse semantic-operation path above is unchanged. Nesting that
        ledger around the per-call gateway would collide with the semantic operation
        identity and double-count usage. No independent ordinary-learning stage is
        introduced; its existing integrated fidelity review remains authoritative.
        """
        assert self.model is not None

        async def check() -> None:
            if not await self.restore_fence.verify():
                raise KnowledgeDenied("Restore reconciliation required")
            action = (
                "pii.knowledge.manage" if signal.mode == "CORRECTION" else "pii.knowledge.learn"
            )
            permitted = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=record.principal, action=action, resource_ref="knowledge:owner"
                )
            )
            if not permitted.allowed:
                raise KnowledgeDenied("Learning denied")
            repository = PostgresUserKnowledgeRepository(self.database)
            if await repository.generation(record.principal) != signal.expected_generation:
                raise KnowledgeDenied("Learning generation changed")
            if signal.mode == "CORRECTION":
                source = await PostgresConversationRepository(self.database).get(
                    record.principal, record.conversation_id
                )
                if source is None or (source.original_expression,) != signal.sanitized_excerpts:
                    raise KnowledgeDenied("Correction source changed")
                current = tuple(
                    replace(n, evidence_refs=())
                    for n in await repository.list_active(record.principal)
                )
            else:
                if not (await repository.controls(record.principal)).learning_enabled:
                    raise KnowledgeDenied("Learning disabled")
                evidence = await self.evidence.resolve(record.principal, signal.evidence_refs)
                if tuple(e.excerpt for e in evidence) != signal.sanitized_excerpts:
                    raise KnowledgeDenied("Learning evidence changed")
                current = await repository.list_active(record.principal)
                if (
                    signal.mode == "REFLECTIVE"
                    and await self.evidence.checkpoint(record.principal)
                    != signal.reflection_checkpoint_ref
                ):
                    raise KnowledgeDenied("Reflection checkpoint changed")
            if tuple(current) != signal.current_narratives:
                raise KnowledgeDenied("Learning narrative context changed")

        async def screen(
            request: ModelRequest, response: ModelResponse, output_type: type[BaseModel]
        ) -> None:
            selection = selection_privacy_document(request, response, output_type)
            if selection is not None:
                permitted = (
                    await self.privacy.permit_task_context(record.principal, selection)
                    if isinstance(self.privacy, TypedTaskPrivacyReview)
                    else await self.privacy.permit_narrative(
                        record.principal, selection.projected_json
                    )
                )
                if not permitted:
                    raise KnowledgeDenied("Learning selection privacy denied")
                return
            text = learning_output_privacy_text(request, response.output, output_type, signal)
            if contains_obvious_secret_or_payment_data(
                text
            ) or not await self.privacy.permit_narrative(record.principal, text):
                raise KnowledgeDenied("Learning output privacy denied")

        model = DurableModelGateway(
            provider=RevalidatingModel(
                self.model, check, typed_screen=screen, preserve_receipt=True
            ),
            repository=PostgresFeedbackRuntimeRepository(self.database, record.snapshot.versions),
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            conversation_id=record.conversation_id,
            versions=record.snapshot.versions,
            telemetry=self.telemetry,
            timeout_seconds=record.limits.operation_timeout_seconds,
            output_capacity_policy=record.limits.output_capacity_policy,
            input_token_price_usd=self.input_token_price_usd,
            output_token_price_usd=self.output_token_price_usd,
        )
        return KnowledgeLearningAgent(
            specialization.model(
                model, responsibility="learn-and-adapt", task_scope="knowledge-learning"
            ),
            record.limits.max_output_tokens,
        )

    async def _step(self, record: AgentRunRecord) -> StepResult:
        if not await self.restore_fence.verify():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESTORE_RECONCILIATION_REQUIRED")
        authorization = await self.authorization.authorize(
            AuthorizationRequest(
                principal=record.principal,
                action="pii.knowledge.learn",
                resource_ref="knowledge:owner",
            )
        )
        if not authorization.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_AUTHORIZATION_DENIED")
        state = record.working_state
        refs = state["evidence_refs"]
        generation = state["expected_generation"]
        if not isinstance(refs, list) or not isinstance(generation, int):
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_LEARNING_CHECKPOINT")
        signal = LearningSignal(
            str(state["event_ref"]),
            tuple(str(ref) for ref in refs),
            str(state["mode"]),
            generation,
            reflection_checkpoint_ref=(
                str(state["reflection_checkpoint_ref"])
                if state.get("reflection_checkpoint_ref") is not None
                else None
            ),
            reflection_cursor_ref=(
                str(state["cursor_ref"])
                if state.get("cursor_ref") is not None and state["mode"] == "REFLECTIVE"
                else None
            ),
            reflection_as_of=str(state["reflection_as_of"])
            if state.get("reflection_as_of")
            else None,
        )
        digest = fingerprint([signal.event_ref, signal.evidence_refs, signal.mode, generation])
        previous = await self.evidence.outcome(record.principal, signal.event_ref, digest)
        if previous is not None:
            return StepResult(
                working_state={"event_ref": signal.event_ref, "outcome": previous},
                semantic_terminal=True,
            )
        repo = PostgresUserKnowledgeRepository(
            self.database, record.snapshot.agent_run_id, signal.evidence_refs
        )
        if not (await repo.controls(record.principal)).learning_enabled:
            outcome = "DISABLED"
        elif committed := await repo.batch_status(record.principal, signal.event_ref):
            outcome = committed
        elif await repo.generation(record.principal) != generation:
            outcome = "STALE"
        elif (
            signal.mode == "REFLECTIVE"
            and await self.evidence.checkpoint(record.principal) != signal.reflection_checkpoint_ref
        ):
            outcome = "STALE"
        else:
            try:
                evidence = await self.evidence.resolve(record.principal, signal.evidence_refs)
                signal = replace(
                    signal,
                    sanitized_excerpts=tuple(e.excerpt for e in evidence),
                    current_narratives=await repo.list_active(record.principal),
                    evidence_context=tuple(
                        EvidenceContext(
                            e.source_ref,
                            e.source_occurred_at.isoformat() if e.source_occurred_at else None,
                        )
                        for e in evidence
                    )
                    if signal.mode == "REFLECTIVE"
                    or any(e.source_ref.startswith("atf_") for e in evidence)
                    else (),
                )
                feedback_required = any(e.source_ref.startswith("atf_") for e in evidence) or any(
                    ref.startswith("feedback-learning:")
                    for n in signal.current_narratives
                    for ref in n.evidence_refs
                )
                if feedback_required and (
                    record.snapshot.versions.capability_versions.get("feedback-learning-review")
                    != "v0.1"
                    or self.feedback_contexts is None
                ):
                    raise KnowledgeDenied("Feedback learning programme unavailable")
                context_refs = tuple(
                    sorted(
                        set(signal.evidence_refs)
                        | {ref for n in signal.current_narratives for ref in n.evidence_refs}
                    )
                )
                contexts = (
                    await self.feedback_contexts(record.principal, context_refs)
                    if feedback_required and self.feedback_contexts
                    else ()
                )
                if contexts:
                    # Bind every consumed origin, including inherited narratives, before
                    # a provider can return private context-derived text to the ledger.
                    async with self.database.transaction() as cx:
                        from pib.adapters.postgres.capabilities import require_feedback_learning

                        await require_feedback_learning(
                            cx, owner_scope(record.principal), context_refs
                        )
                        current_generation = await repo._lock_generation(
                            cx, repo._scope(record.principal)
                        )
                        if current_generation != generation:
                            raise KnowledgeDenied("Learning generation changed")
                        for context in contexts:
                            await cx.execute(
                                "INSERT INTO pii.feedback_private_dependencies VALUES "
                                "(%s,%s,%s,%s,true) ON CONFLICT DO NOTHING",
                                (
                                    owner_scope(record.principal),
                                    record.snapshot.agent_run_id,
                                    context.feedback_ref,
                                    generation,
                                ),
                            )
                        live = await (
                            await cx.execute(
                                "SELECT pii.feedback_private_live(%s,%s) AS live",
                                (owner_scope(record.principal), record.snapshot.agent_run_id),
                            )
                        ).fetchone()
                        if not live or not live["live"]:
                            raise KnowledgeDenied("Feedback learning dependencies revoked")
                outcome = await LearningCoordinator(
                    UserUnderstandingService(repo, self.privacy),
                    self._learner(
                        record,
                        signal,
                        contexts,
                        specialization=(
                            await self.specialization_session(
                                record.principal, record.snapshot.agent_run_id
                            )
                            if self.specialization_session is not None
                            else None
                        ),
                    ),
                ).execute(record.principal, signal)
            except KnowledgeDenied:
                outcome = "DENIED"
            except PortError as error:
                receipt_evidence = error.error.model_execution
                if (
                    error.error.code != "MODEL_EXECUTION_INTERRUPTED"
                    or receipt_evidence is None
                    or (receipt_evidence.phase not in {"BEFORE_DISPATCH", "AFTER_RESPONSE"})
                ):
                    raise
                # The durable model receipt already retains real usage. A consent,
                # privacy or availability veto remains a controlled denied learning.
                outcome = "DENIED"
        cursor = state.get("cursor_ref") if signal.mode == "REFLECTIVE" else None
        expected_checkpoint = state.get("reflection_checkpoint_ref")
        self.telemetry.emit(
            TelemetryEvent(
                name="learning.finished",
                agent_run_id=record.snapshot.agent_run_id,
                trace_ref=record.snapshot.agent_run_id,
                attributes={"event_ref": fingerprint(signal.event_ref), "outcome": outcome},
            )
        )
        await self.evidence.finish(
            record.principal,
            signal.event_ref,
            digest,
            outcome,
            str(cursor) if cursor is not None else None,
            str(expected_checkpoint) if expected_checkpoint is not None else None,
            expected_generation=generation if signal.mode == "REFLECTIVE" else None,
        )
        return StepResult(
            working_state={"event_ref": signal.event_ref, "outcome": outcome},
            semantic_terminal=True,
        )
