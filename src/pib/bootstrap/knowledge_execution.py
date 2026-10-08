"""Learning ExecutionPort on the existing domain-neutral durable Runtime.

Only references and safe outcomes enter Runtime checkpoints or Dapr history.
The future semantic implementation is injected; no provider is configured here.
"""

from dataclasses import replace

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import RestoreFence
from pib.application.user_knowledge_learning import (
    LearningCoordinator,
    LearningSignal,
    SemanticLearningPort,
)
from pib.application.user_understanding import PrivacyReview, UserUnderstandingService
from pib.bootstrap.learning_semantics import DurableLearningSemantics
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationRequest
from pib.identity.ports import AuthorizationPort
from pib.memory.user_knowledge import KnowledgeDenied
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, StepResult
from pib.runtime.models import ResumeRequest, StartRequest
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord


class KnowledgeLearningExecution:
    def __init__(
        self,
        database: Database,
        semantics: SemanticLearningPort,
        privacy: PrivacyReview,
        restore_fence: RestoreFence,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
    ) -> None:
        self.database = database
        self.semantics = semantics
        self.privacy = privacy
        self.restore_fence = restore_fence
        self.authorization = authorization
        self.telemetry = telemetry
        self.evidence = PostgresLearningEvidence(database)

    async def prepare_start(self, request: StartRequest) -> Intake:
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
            working_state=dict(value),
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "LEARNING_NOT_INTERACTIVE")

    def step_identity(self, record: AgentRunRecord) -> str:
        return "learning:" + str(record.working_state["event_ref"])

    async def step(self, record: AgentRunRecord) -> StepResult:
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
        )
        digest = fingerprint([signal.event_ref, signal.evidence_refs, signal.mode, generation])
        previous = await self.evidence.outcome(record.principal, signal.event_ref, digest)
        if previous is not None:
            return StepResult(
                working_state={"event_ref": signal.event_ref, "outcome": previous},
                semantic_terminal=True,
            )
        repo = PostgresUserKnowledgeRepository(self.database, record.snapshot.agent_run_id)
        if not (await repo.controls(record.principal)).learning_enabled:
            outcome = "DISABLED"
        elif committed := await repo.batch_status(record.principal, signal.event_ref):
            outcome = committed
        elif await repo.generation(record.principal) != generation:
            outcome = "STALE"
        else:
            try:
                evidence = await self.evidence.resolve(record.principal, signal.evidence_refs)
                signal = replace(
                    signal,
                    sanitized_excerpts=tuple(e.excerpt for e in evidence),
                    current_narratives=await repo.list_active(record.principal),
                )
                outcome = await LearningCoordinator(
                    UserUnderstandingService(repo, self.privacy),
                    DurableLearningSemantics(
                        self.semantics,
                        PostgresRuntimeRepository(self.database, record.snapshot.versions),
                        record.snapshot.agent_run_id,
                        record.limits.operation_timeout_seconds,
                        self.telemetry,
                        self.privacy,
                    ),
                ).execute(record.principal, signal)
            except KnowledgeDenied:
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
        )
        return StepResult(
            working_state={"event_ref": signal.event_ref, "outcome": outcome},
            semantic_terminal=True,
        )
