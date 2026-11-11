"""Domain-neutral lifecycle service; semantic integration implements ExecutionPort."""

from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from typing import Any, Protocol

from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract, VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    flush_trace,
    generations,
    invocation_context,
    prepare_trace,
)
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.models import (
    CancelRequest,
    HumanInputRequest,
    ResumeRequest,
    RunRequest,
    RunSnapshot,
    RunStatus,
    StartRequest,
)
from pib.runtime.policy import authority_pause, authority_unavailable, compatible, fail
from pib.runtime.records import AgentRunRecord


class Intake(Contract):
    conversation_id: str
    evidence: ConversationEvidence
    working_state: dict[str, Any]


class StepResult(Contract):
    working_state: dict[str, Any]
    pending_input: HumanInputRequest | None = None
    result_ref: str | None = None
    semantic_terminal: bool = False


class ExecutionPort(Protocol):
    async def prepare_start(self, request: StartRequest) -> Intake: ...
    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake: ...
    def step_identity(self, record: AgentRunRecord) -> str: ...
    async def step(self, record: AgentRunRecord) -> StepResult: ...


class RuntimeRepository(Protocol):
    deployed_versions: VersionEnvelope

    async def resume_outcome(self, request: ResumeRequest) -> RunSnapshot | None: ...
    def worker_scope(self, run_id: str) -> AbstractAsyncContextManager[bool]: ...
    async def create(
        self,
        request: StartRequest,
        conversation_id: str,
        evidence: ConversationEvidence,
        working_state: dict[str, Any],
    ) -> RunSnapshot: ...
    async def get(self, principal: Principal, run_id: str) -> AgentRunRecord: ...
    async def load_for_worker(self, run_id: str) -> AgentRunRecord: ...
    async def checkpoint(
        self,
        record: AgentRunRecord,
        expected_revision: int,
        interaction: HumanInputRequest | None = None,
    ) -> None: ...
    async def resume(
        self, request: ResumeRequest, evidence: ConversationEvidence, working_state: dict[str, Any]
    ) -> RunSnapshot: ...
    async def cancel(self, request: CancelRequest) -> RunSnapshot: ...


class RuntimeService:
    def __init__(
        self,
        *,
        repository: RuntimeRepository,
        execution: ExecutionPort,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
        trace_service: ExecutionTraceService | None = None,
    ) -> None:
        self.repository = repository
        self.execution = execution
        self.authorization = authorization
        self.telemetry = telemetry
        self.trace_service = trace_service

    async def _authorize(self, principal: Principal, action: str, resource: str) -> None:
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action=action,
                resource_ref=resource,
            )
        )
        if not decision.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, decision.reason_code)

    def event(self, name: str, record: AgentRunRecord, **attributes: Any) -> None:
        self.telemetry.emit(
            TelemetryEvent(
                name=name,
                agent_run_id=record.snapshot.agent_run_id,
                trace_ref=record.snapshot.agent_run_id,
                attributes={
                    "conversation_id": record.conversation_id,
                    "revision": record.snapshot.revision,
                    **attributes,
                },
            )
        )

    async def start(self, request: StartRequest) -> RunSnapshot:
        request = StartRequest.model_validate_json(request.model_dump_json())
        await self._authorize(request.principal, "pii.runtime.start", request.agent_run_id)
        with invocation_context(
            Invocation(
                request.principal,
                request.agent_run_id,
                str(request.input.get("conversation_id", "")),
                "intake",
                "intake",
                "intake",
                recorder=self.trace_service,
                defer_io=True,
            )
        ):
            await prepare_trace()
            try:
                intake = await self.execution.prepare_start(request)
            finally:
                await flush_trace()
        snapshot = await self.repository.create(
            request, intake.conversation_id, intake.evidence, intake.working_state
        )
        self.event(
            "run.created", await self.repository.get(request.principal, snapshot.agent_run_id)
        )
        return snapshot

    async def status(self, request: RunRequest) -> RunSnapshot:
        request = RunRequest.model_validate_json(request.model_dump_json())
        await self._authorize(request.principal, "pii.runtime.status", request.agent_run_id)
        return (await self.repository.get(request.principal, request.agent_run_id)).snapshot

    async def resume(self, request: ResumeRequest) -> RunSnapshot:
        request = ResumeRequest.model_validate_json(request.model_dump_json())
        await self._authorize(request.principal, "pii.runtime.resume", request.agent_run_id)
        record = await self.repository.get(request.principal, request.agent_run_id)
        replay = await self.repository.resume_outcome(request)
        if replay is not None:
            self.event(
                "interaction.duplicate_resume",
                record,
                interaction_ref=request.response.interaction_ref,
            )
            return replay
        with invocation_context(self.trace_context(record)):
            await prepare_trace()
            try:
                intake = await self.execution.prepare_resume(record, request)
            finally:
                await flush_trace()
        snapshot = await self.repository.resume(request, intake.evidence, intake.working_state)
        self.event("interaction.resumed", record, interaction_ref=request.response.interaction_ref)
        return snapshot

    async def cancel(self, request: CancelRequest) -> RunSnapshot:
        await self._authorize(request.principal, "pii.runtime.cancel", request.agent_run_id)
        snapshot = await self.repository.cancel(request)
        self.event(
            "run.cancelled", await self.repository.get(request.principal, request.agent_run_id)
        )
        return snapshot

    async def advance(self, run_id: str) -> dict[str, Any]:
        """Activity entry. Only persisted checkpoints determine progression."""
        async with self.repository.worker_scope(run_id) as acquired:
            if not acquired:
                return {"status": "RECOVER"}
            return await self._advance(run_id)

    def trace_context(self, record: AgentRunRecord) -> Invocation:
        return Invocation(
            record.principal,
            record.snapshot.agent_run_id,
            record.conversation_id,
            "runtime-step",
            record.snapshot.versions.prompt,
            record.snapshot.versions.schema_version,
            recorder=self.trace_service,
            defer_io=True,
            versions=record.snapshot.versions.model_dump(mode="json"),
            expected_generations=generations(record.working_state),
        )

    async def _advance(self, run_id: str) -> dict[str, Any]:
        record = await self.repository.load_for_worker(run_id)
        if record.snapshot.status in {RunStatus.COMPLETED, RunStatus.CANCELLED, RunStatus.FAILED}:
            return {"status": record.snapshot.status}
        try:
            resolver = getattr(self.repository, "current_versions", None)
            current = await resolver() if resolver else self.repository.deployed_versions
            compatible(record.snapshot.versions, current)
            if (
                record.snapshot.dependency_wait
                and record.snapshot.authority_wait_deadline
                and record.snapshot.authority_wait_deadline <= datetime.now(UTC)
            ):
                raise fail(ErrorCategory.TIMEOUT, "AUTHORITY_WAIT_EXHAUSTED")
            if (
                record.snapshot.dependency_wait
                and record.snapshot.dependency_wait.not_before > datetime.now(UTC)
            ):
                return {"status": "RECOVER"}
            await self._authorize(record.principal, "pii.runtime.recover", run_id)
            if record.snapshot.status == RunStatus.WAITING_FOR_USER:
                assert record.snapshot.pending_input is not None
                return {
                    "status": "WAITING_FOR_USER",
                    "interaction_ref": record.snapshot.pending_input.interaction_ref,
                }
            # First reserve/checkpoint this logical step. Replay does not reset budgets.
            identity = self.execution.step_identity(record)
            if record.working_state.get("runtime_step_ref") != identity:
                if record.snapshot.usage.steps >= record.limits.max_steps:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "STEP_LIMIT")
                usage = record.snapshot.usage.model_dump()
                usage["steps"] += 1
                next_record = AgentRunRecord.model_validate(
                    {
                        **record.model_dump(),
                        "updated_at": datetime.now(UTC),
                        "working_state": {**record.working_state, "runtime_step_ref": identity},
                        "snapshot": {
                            **record.snapshot.model_dump(),
                            "status": RunStatus.RUNNING,
                            "revision": record.snapshot.revision + 1,
                            "usage": usage,
                        },
                    }
                )
                await self.repository.checkpoint(next_record, record.snapshot.revision)
                record = next_record
                self.event("run.started", record)
            self.event("step.started", record)
            with invocation_context(self.trace_context(record)):
                await prepare_trace()
                try:
                    result = await self.execution.step(record)
                finally:
                    await flush_trace()
            current = await self.repository.get(record.principal, run_id)
            if current.snapshot.status == RunStatus.CANCELLED:
                return {"status": "CANCELLED"}
            compatible(record.snapshot.versions, current.snapshot.versions)
            if self.execution.step_identity(current) != identity:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_WORKER")
            status = (
                RunStatus.WAITING_FOR_USER
                if result.pending_input
                else RunStatus.COMPLETED
                if result.result_ref or result.semantic_terminal
                else RunStatus.RUNNING
            )
            usage = current.snapshot.usage.model_dump()
            if result.pending_input:
                usage["clarifications"] += 1
            state = {**result.working_state, "runtime_step_ref": identity}
            next_record = AgentRunRecord.model_validate(
                {
                    **current.model_dump(),
                    "updated_at": datetime.now(UTC),
                    "working_state": state,
                    "snapshot": {
                        **current.snapshot.model_dump(),
                        "revision": current.snapshot.revision + 1,
                        "status": status,
                        "dependency_wait": None,
                        "usage": usage,
                        "pending_input": result.pending_input,
                        "result_ref": result.result_ref,
                    },
                }
            )
            await self.repository.checkpoint(
                next_record, current.snapshot.revision, result.pending_input
            )
            self.event("step.completed", next_record)
            self.event(
                "interaction.waiting" if result.pending_input else "run.completed", next_record
            )
            return {
                "status": status,
                "interaction_ref": result.pending_input.interaction_ref
                if result.pending_input
                else None,
            }
        except PortError as error:
            if error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE:
                # Retry only activity control. The operation ledger remains authoritative.
                return {"status": "RECOVER"}
            current = await self.repository.get(record.principal, run_id)
            if current.snapshot.status in {
                RunStatus.COMPLETED,
                RunStatus.CANCELLED,
                RunStatus.FAILED,
            }:
                return {"status": current.snapshot.status}
            if error.error.category == ErrorCategory.CONCURRENCY_CONFLICT and error.error.code in {
                "STALE_REVISION",
                "STALE_WORKER",
                "STALE_OPERATION",
            }:
                return {"status": "RECOVER"}
            check_wait = getattr(self.repository, "authority_wait_safe", None)
            eligible = (
                current.snapshot.versions.capability_versions.get("platform-iam") == "v0.3"
                and authority_unavailable(error.error)
                and check_wait is not None
                and await check_wait(record.principal, run_id)
            )
            if (
                eligible
                and current.snapshot.dependency_wait
                and current.snapshot.dependency_wait.not_before > datetime.now(UTC)
            ):
                # DEFERRED receipt and wait allowance committed atomically.
                return {"status": "RECOVER"}
            paused = authority_pause(current.snapshot, error.error) if eligible else None
            if paused is not None:
                waiting = current.model_copy(
                    update={
                        "snapshot": paused.model_copy(
                            update={
                                "revision": current.snapshot.revision + 1,
                            }
                        ),
                        "updated_at": datetime.now(UTC),
                    }
                )
                await self.repository.checkpoint(waiting, current.snapshot.revision)
                self.event("run.dependency_wait", waiting, code=error.error.code)
                return {"status": "RECOVER"}
            failed = AgentRunRecord.model_validate(
                {
                    **current.model_dump(),
                    "updated_at": datetime.now(UTC),
                    "snapshot": {
                        **current.snapshot.model_dump(),
                        "revision": current.snapshot.revision + 1,
                        "status": RunStatus.FAILED,
                        "dependency_wait": None,
                        "pending_input": None,
                        "error": error.error,
                    },
                }
            )
            # Compatibility errors must still be persistable as a controlled failure.
            await self.repository.checkpoint(failed, current.snapshot.revision)
            self.event(
                "run.failed", failed, error_category=error.error.category, code=error.error.code
            )
            if error.error.category == ErrorCategory.RESOURCE_LIMIT_REACHED:
                self.event("resource.limit", failed, code=error.error.code)
            if error.error.category == ErrorCategory.VERSION_INCOMPATIBLE:
                self.event("version.incompatible", failed, code=error.error.code)
            return {"status": "FAILED"}
