"""Feedback skill on the existing Runtime. No autonomous learner or extra scheduler."""

import json
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from typing import TYPE_CHECKING

from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.agents.knowledge_learning.feedback import understand_feedback
from pib.application.user_understanding import PrivacyReview, TaskPrivacyReview
from pib.bootstrap.feedback_learning import FeedbackEffectLedger, FeedbackLearning, FeedbackSources
from pib.core.errors import ErrorCategory
from pib.core.types import Contract, VersionEnvelope
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.task_privacy import TypedTaskPrivacyReview
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, RuntimeService, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResourceLimits, ResumeRequest, StartRequest
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord
from pib.specialization.consumption import selection_privacy_document

if TYPE_CHECKING:
    from pib.specialization.consumption import SpecializationSession


class FeedbackConfiguration(Contract):
    """Explicit operator budget; no inherited C4 funds or model-selected owners."""

    approval_ref: str = Field(min_length=1, max_length=512)
    owner: Principal
    max_events: int = Field(ge=1, le=20)
    ceiling_usd: float = Field(gt=0, allow_inf_nan=False)
    interpretation_limits: ResourceLimits
    learning_limits: ResourceLimits

    def verify_ceiling(self) -> None:
        # Every effect could independently require two learning/review operations.
        maximum = self.max_events * (
            self.interpretation_limits.max_cost_usd + 12 * self.learning_limits.max_cost_usd
        )
        if maximum > self.ceiling_usd:
            raise ValueError("Feedback programme exceeds its inclusive authorization ceiling")
        if (
            min(self.interpretation_limits.max_model_calls, self.learning_limits.max_model_calls)
            < 2
        ):
            raise ValueError("Separate interpretation/learning review budgets required")


class FeedbackExecution:
    def __init__(
        self,
        sources: FeedbackSources,
        learning: FeedbackLearning,
        model: ModelPort,
        telemetry: TelemetryPort,
        input_price: float,
        output_price: float,
        privacy: PrivacyReview,
        specialization_session: (
            Callable[[Principal, str], Awaitable["SpecializationSession | None"]] | None
        ) = None,
    ) -> None:
        self.sources, self.learning, self.model = sources, learning, model
        self.telemetry, self.input_price, self.output_price = telemetry, input_price, output_price
        self.privacy = privacy
        self.effects = FeedbackEffectLedger(learning)
        self.specialization_session = specialization_session

    async def prepare_start(self, request: StartRequest) -> Intake:
        if set(request.input) != {"feedback_ref", "approval_ref"}:
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_FEEDBACK_ADMISSION")
        ref = str(request.input["feedback_ref"])
        async with self.sources.database.transaction() as cx:
            admitted = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE owner_scope=%s "
                    "AND feedback_ref=%s",
                    (owner_scope(request.principal), ref),
                )
            ).fetchone()
        if not admitted or StartRequest.model_validate(admitted["request"]) != request:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FEEDBACK_RESERVATION_REQUIRED")
        await self.sources.load(request.principal, ref)
        async with self.sources.database.transaction() as cx:
            knowledge = PostgresUserKnowledgeRepository(self.sources.database)
            await knowledge._lock_generation(cx, knowledge._scope(request.principal))
        return Intake(
            conversation_id="feedback:" + ref,
            evidence=ConversationEvidence(
                evidence_ref="feedback-command:" + ref,
                conversation_id="feedback:" + ref,
                original_expression="Authorized feedback references only",
                role="system",
            ),
            working_state=dict(request.input),
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "FEEDBACK_NOT_INTERACTIVE")

    def step_identity(self, record: AgentRunRecord) -> str:
        return "feedback:" + str(record.working_state["feedback_ref"])

    async def step(self, record: AgentRunRecord) -> StepResult:
        from pib.model.guarded import model_dispatch_scope

        async def guard() -> None:
            await self.sources.load(record.principal, str(record.working_state["feedback_ref"]))

            await self.sources.require_adaptation(
                record.principal, str(record.working_state["feedback_ref"])
            )

        async with model_dispatch_scope(guard):
            return await self._step(record)

    async def _step(self, record: AgentRunRecord) -> StepResult:
        ref, principal = str(record.working_state["feedback_ref"]), record.principal
        await self.sources.load(principal, ref)
        await self.sources.require_adaptation(principal, ref)
        original = await self.sources.observation(principal, ref)
        context = await self.sources.context(principal, ref)

        async def check() -> None:
            await self.sources.require_adaptation(principal, ref)
            await self.sources.load(principal, ref)
            async with self.sources.database.transaction() as cx:
                live = await (
                    await cx.execute(
                        "SELECT pii.feedback_private_live(%s,%s) AS live",
                        (owner_scope(principal), record.snapshot.agent_run_id),
                    )
                ).fetchone()
            if not live or not live["live"]:
                raise KnowledgeDenied("Feedback private derivation revoked")

        async def screen(
            request: ModelRequest, response: ModelResponse, output_type: type[BaseModel]
        ) -> None:
            selection = selection_privacy_document(request, response, output_type)
            if selection is not None:
                permitted = (
                    await self.privacy.permit_task_context(principal, selection)
                    if isinstance(self.privacy, TypedTaskPrivacyReview)
                    else isinstance(self.privacy, TaskPrivacyReview)
                    and await self.privacy.permit_task_output(principal, selection.projected_json)
                )
                if not permitted:
                    raise KnowledgeDenied("Feedback selection privacy denied")
                return
            if contains_research_secret_or_payment_data(response.output) or not (
                isinstance(self.privacy, TaskPrivacyReview)
                and await self.privacy.permit_task_output(principal, json.dumps(response.output))
            ):
                raise KnowledgeDenied("Feedback output privacy denied")

        model = DurableModelGateway(
            provider=RevalidatingModel(
                self.model, check, typed_screen=screen, preserve_receipt=True
            ),
            repository=PostgresFeedbackRuntimeRepository(
                self.sources.database, record.snapshot.versions
            ),
            principal=principal,
            agent_run_id=record.snapshot.agent_run_id,
            conversation_id=record.conversation_id,
            versions=record.snapshot.versions,
            telemetry=self.telemetry,
            timeout_seconds=record.limits.operation_timeout_seconds,
            output_capacity_policy=record.limits.output_capacity_policy,
            input_token_price_usd=self.input_price,
            output_token_price_usd=self.output_price,
        )
        specialization = (
            await self.specialization_session(principal, record.snapshot.agent_run_id)
            if self.specialization_session is not None
            else None
        )
        author_model = (
            specialization.model(model, responsibility="learn-and-adapt", task_scope="feedback")
            if specialization is not None
            else model
        )
        evaluator_model = (
            specialization.model(
                model,
                responsibility="learn-and-adapt",
                task_scope="feedback-evaluation",
                evaluator=True,
            )
            if specialization is not None
            else model
        )
        reviewed = await understand_feedback(
            author_model,
            original,
            operation_ref=self.step_identity(record),
            revalidate=check,
            max_output_tokens=record.limits.max_output_tokens,
            context=context,
            reviewer_model=evaluator_model,
        )
        await self.effects.capture(principal, reviewed)
        outcomes = await self.effects.reconcile(principal, ref) if reviewed.accepted() else ()
        await check()
        # Prose stays in the private, dependency-governed model operation store.
        return StepResult(
            working_state={
                "feedback_ref": ref,
                "accepted": reviewed.accepted(),
                "effects": [asdict(outcome) for outcome in outcomes],
            },
            semantic_terminal=True,
        )


class FeedbackDispatcher:
    def __init__(
        self,
        sources: FeedbackSources,
        runtime: RuntimeService,
        versions: VersionEnvelope,
        configuration: FeedbackConfiguration,
    ) -> None:
        configuration.verify_ceiling()
        self.sources, self.runtime, self.versions = sources, runtime, versions
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None
        self.configuration = configuration
        self.cursor = ""
        execution = runtime.execution
        if not isinstance(execution, FeedbackExecution):
            raise ValueError("Feedback execution required")
        self.effects = execution.effects

    async def sweep(self) -> None:
        p, db = self.configuration.owner, self.sources.database
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT o.feedback_ref FROM pii.feedback_learning_origins o "
                    "JOIN pii.attention_feedback f USING(owner_scope,feedback_ref) "
                    "WHERE o.owner_scope=%s AND f.expires_at>clock_timestamp() "
                    "AND pii.feedback_adaptation_admitted(o.owner_scope,o.feedback_ref) "
                    "AND (NOT EXISTS(SELECT 1 FROM pii.conversation_feedback_bindings c "
                    "WHERE c.owner_scope=o.owner_scope AND c.feedback_ref=o.feedback_ref) "
                    "OR EXISTS(SELECT 1 FROM pii.feedback_dispatches d "
                    "WHERE d.owner_scope=o.owner_scope AND d.feedback_ref=o.feedback_ref)) "
                    "AND o.feedback_ref>%s ORDER BY o.feedback_ref LIMIT 20",
                    (owner_scope(p), self.cursor),
                )
            ).fetchall()
        if not rows:
            self.cursor = ""
        for row in rows:
            self.cursor = row["feedback_ref"]
            try:
                await self.admit(p, row["feedback_ref"])
                await self.effects.reconcile(p, row["feedback_ref"])
            except KnowledgeDenied:
                continue

    async def admit(self, principal: Principal, feedback_ref: str) -> str:
        if principal != self.configuration.owner:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FEEDBACK_PROGRAMME_OWNER_DENIED")
        await self.sources.load(principal, feedback_ref)
        db, scope = self.sources.database, owner_scope(principal)
        async with db.transaction() as cx:
            await self.sources.require_adaptation(principal, feedback_ref, cx)
            await cx.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (int(fingerprint(["feedback-budget", self.configuration.approval_ref])[:15], 16),),
            )
            old = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE owner_scope=%s "
                    "AND feedback_ref=%s",
                    (scope, feedback_ref),
                )
            ).fetchone()
            if old:
                request = StartRequest.model_validate(old["request"])
            else:
                count = await (
                    await cx.execute(
                        "SELECT count(*) AS total FROM pii.feedback_dispatches "
                        "WHERE request->'input'->>'approval_ref'=%s",
                        (self.configuration.approval_ref,),
                    )
                ).fetchone()
                assert count is not None
                if count["total"] >= self.configuration.max_events:
                    return "BUDGET_EXHAUSTED"
                event = "feedback:" + fingerprint([scope, feedback_ref])
                request = StartRequest(
                    agent_run_id=event,
                    principal=principal,
                    agent_definition=self.versions.agent_definition,
                    idempotency_key="feedback",
                    versions=await self.version_resolver()
                    if self.version_resolver
                    else self.versions,
                    limits=self.configuration.interpretation_limits,
                    input={
                        "feedback_ref": feedback_ref,
                        "approval_ref": self.configuration.approval_ref,
                    },
                )
                await cx.execute(
                    "INSERT INTO pii.feedback_dispatches VALUES (%s,%s,%s)",
                    (
                        scope,
                        feedback_ref,
                        Jsonb(request.model_dump(mode="json")),
                    ),
                )
        await self.runtime.start(request)
        return "DISPATCHED"
