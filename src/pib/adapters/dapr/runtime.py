import asyncio
from collections.abc import Awaitable, Callable, Generator
from datetime import timedelta
from typing import Any, Protocol

import grpc
from dapr.ext.workflow import (
    DaprWorkflowClient,
    DaprWorkflowContext,
    WorkflowRuntime,
    WorkflowStatus,
)

from pib.core.errors import ErrorCategory
from pib.runtime.execution import RuntimeService
from pib.runtime.models import (
    CancelRequest,
    ResumeRequest,
    RunRequest,
    RunSnapshot,
    RunStatus,
    StartRequest,
)
from pib.runtime.policy import fail, fingerprint


class DeliveryRepository(Protocol):
    async def deliver_pending(
        self,
        deliver: Callable[[str, str, dict[str, Any]], Awaitable[None]],
    ) -> int: ...


class DaprAgentRuntimeAdapter:
    """Workflow IDs/history stay here. PostgreSQL is logical-command authority."""

    def __init__(
        self,
        *,
        service: RuntimeService,
        deliveries: DeliveryRepository,
        host: str = "127.0.0.1",
        port: str = "50001",
    ) -> None:
        self.service = service
        self.execution_services: dict[str, RuntimeService] = {}
        self.deliveries = deliveries
        self.client = DaprWorkflowClient(host=host, port=port)
        self.worker = WorkflowRuntime(
            host=host, port=port, maximum_concurrent_activity_work_items=8
        )

        # Sync activities create a Selector loop per invocation; this also supports
        # psycopg on Windows without mutating the global event-loop policy.
        def advance(context: Any, run_id: str) -> dict[str, Any]:
            try:
                with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                    return runner.run(self.advance(run_id))
            except Exception:
                # Do not leak unbounded exception content into framework history.
                return {"status": "RECOVER"}

        def intent_run(context: DaprWorkflowContext, run_id: str) -> Generator[Any, Any, Any]:
            recovery_attempts = 0
            while True:
                result = yield context.call_activity(advance, input=run_id)
                status = result["status"]
                if status in {"COMPLETED", "CANCELLED", "FAILED"}:
                    return {"status": status, "agent_run_id": run_id}
                if status == "WAITING_FOR_USER":
                    # A unique event per interaction prevents duplicate deliveries
                    # from satisfying a later clarification. No human-wait timer.
                    yield context.wait_for_external_event("resume:" + result["interaction_ref"])
                    recovery_attempts = 0
                elif status == "RECOVER":
                    recovery_attempts += 1
                    yield context.create_timer(
                        timedelta(seconds=min(2 ** min(recovery_attempts, 5), 30))
                    )
                else:
                    recovery_attempts = 0

        self.worker.register_activity(advance, name="pii_advance_v01")
        self.worker.register_workflow(intent_run, name="pii_intent_run_v01")

    def register_execution_service(self, agent_definition: str, service: RuntimeService) -> None:
        """Composition-time routing on one worker; contracts remain domain-neutral."""
        if agent_definition in self.execution_services:
            raise ValueError("Execution service already registered")
        self.execution_services[agent_definition] = service

    async def advance(self, run_id: str) -> dict[str, Any]:
        record = await self.service.repository.load_for_worker(run_id)
        service = self.execution_services.get(record.agent_definition, self.service)
        return await service.advance(run_id)

    def start_worker(self) -> None:
        self.worker.start()  # type: ignore[no-untyped-call] # Dapr SDK lifecycle is unannotated.

    def stop_worker(self) -> None:
        self.worker.shutdown()  # type: ignore[no-untyped-call]

    async def _deliver(self, run_id: str, kind: str, payload: dict[str, Any]) -> None:
        instance_id = "pib-" + fingerprint(run_id)
        record = await self.service.repository.load_for_worker(run_id)
        if kind != "CANCEL" and record.snapshot.status in {
            RunStatus.COMPLETED,
            RunStatus.CANCELLED,
            RunStatus.FAILED,
        }:
            return  # obsolete accepted commands must not poison outbox recovery
        try:
            if kind == "START":
                state = await asyncio.to_thread(
                    self.client.get_workflow_state, instance_id, fetch_payloads=False
                )
                if state is None:
                    await asyncio.to_thread(
                        self.client.schedule_new_workflow,
                        "pii_intent_run_v01",
                        input=run_id,
                        instance_id=instance_id,
                    )
            elif kind == "RESUME":
                await asyncio.to_thread(
                    self.client.raise_workflow_event,
                    instance_id,
                    "resume:" + payload["interaction_ref"],
                    data={"run_id": run_id},
                )
            elif kind == "CANCEL":
                state = await asyncio.to_thread(
                    self.client.get_workflow_state, instance_id, fetch_payloads=False
                )
                if state is not None and state.runtime_status not in {
                    WorkflowStatus.COMPLETED,
                    WorkflowStatus.FAILED,
                    WorkflowStatus.TERMINATED,
                }:
                    await asyncio.to_thread(
                        self.client.terminate_workflow, instance_id, output={"status": "CANCELLED"}
                    )
        except grpc.RpcError:
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "WORKFLOW_UNAVAILABLE") from None

    async def reconcile(self) -> int:
        return await self.deliveries.deliver_pending(self._deliver)

    async def start(self, request: StartRequest) -> RunSnapshot:
        service = self.execution_services.get(request.agent_definition, self.service)
        snapshot = await service.start(request)
        await self._try_reconcile()
        return snapshot

    async def status(self, request: RunRequest) -> RunSnapshot:
        return await self.service.status(request)

    async def resume(self, request: ResumeRequest) -> RunSnapshot:
        # Authorize before resolving persisted dispatch metadata. Domain-specific
        # resume validation belongs to the registered execution service.
        await self.service._authorize(request.principal, "pii.runtime.resume", request.agent_run_id)
        record = await self.service.repository.get(request.principal, request.agent_run_id)
        service = self.execution_services.get(record.agent_definition, self.service)
        snapshot = await service.resume(request)
        await self._try_reconcile()
        return snapshot

    async def cancel(self, request: CancelRequest) -> RunSnapshot:
        snapshot = await self.service.cancel(request)
        await self._try_reconcile()
        return snapshot

    async def _try_reconcile(self) -> None:
        from pib.core.errors import PortError

        try:
            await self.reconcile()
        except PortError:
            # Command is already durable; the application's reconciler retries
            # outbox delivery. Never tell clients a committed command disappeared.
            pass
