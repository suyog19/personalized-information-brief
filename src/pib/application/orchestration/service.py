from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import uuid4

from pib.agents.intent_formation.models import UserInput
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION
from pib.application.models import ProductError, TrackingRecord
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.model.capacity import OutputCapacityPolicy
from pib.runtime.models import (
    CancelRequest,
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    RunSnapshot,
    RunStatus,
    StartRequest,
)
from pib.runtime.ports import AgentRuntimePort


class ApplicationOrchestrator:
    """CREATE selects #1; explicit wait/result outcomes drive the product stage."""

    def __init__(
        self,
        runtime: AgentRuntimePort,
        versions: VersionEnvelope,
        *,
        formation_capacity: OutputCapacityPolicy | None = None,
    ) -> None:
        self.runtime = runtime
        self.versions = versions
        self.formation_capacity = formation_capacity or OutputCapacityPolicy()
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None

    async def current_versions(self) -> VersionEnvelope:
        return await self.version_resolver() if self.version_resolver else self.versions

    def create_record(
        self, principal: Principal, message: str, *, versions: VersionEnvelope | None = None
    ) -> TrackingRecord:
        if contains_obvious_secret_or_payment_data(message):
            raise ProductError("INVALID_REQUEST")
        identity = uuid4().hex
        return TrackingRecord(
            id="trk_" + identity,
            created_at=datetime.now(UTC),
            start=StartRequest(
                agent_run_id="run:" + identity,
                principal=principal,
                agent_definition=AGENT_VERSION,
                idempotency_key="create:" + identity,
                input={
                    "conversation_id": "conversation:" + identity,
                    "latest_user_input": UserInput(
                        kind="NATURAL_LANGUAGE",
                        evidence_ref="expression:" + identity,
                        original_expression=message,
                    ).model_dump(mode="json"),
                },
                versions=versions or self.versions,
                limits=ResourceLimits(output_capacity_policy=self.formation_capacity),
            ),
        )

    async def start(self, record: TrackingRecord) -> RunSnapshot:
        return await self.runtime.start(record.start)

    async def start_research(self, command: StartRequest) -> RunSnapshot:
        """Select the admitted research execution; no strategy or technical retry loop."""
        return await self.runtime.start(command)

    async def cancel_research(self, principal: Principal, run_id: str) -> RunSnapshot:
        snapshot = await self.runtime.status(RunRequest(principal=principal, agent_run_id=run_id))
        if snapshot.status in {RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED}:
            return snapshot
        return await self.runtime.cancel(
            CancelRequest(
                principal=principal,
                agent_run_id=run_id,
                expected_revision=snapshot.revision,
                idempotency_key="research-cancel:" + run_id + ":" + str(snapshot.revision),
            )
        )

    def change_record(
        self, record: TrackingRecord, message: str, *, versions: VersionEnvelope | None = None
    ) -> TrackingRecord:
        fresh = self.create_record(record.start.principal, message, versions=versions)
        request = fresh.start.model_copy(
            update={
                "input": {
                    **fresh.start.input,
                    "conversation_id": record.start.input["conversation_id"],
                    "revision_base_version": record.canonical_version,
                }
            }
        )
        return record.model_copy(
            update={
                "start": request,
                "previous_run_id": record.start.agent_run_id,
                "learning_generation": None,
                "admitted": False,
                "projected_revision": 0,
                "state": "working",
                "edit_token": fresh.edit_token,
            }
        )

    async def status(self, record: TrackingRecord) -> RunSnapshot:
        return await self.runtime.status(
            RunRequest(
                agent_run_id=record.start.agent_run_id,
                principal=record.start.principal,
            )
        )

    async def resume(self, request: ResumeRequest) -> RunSnapshot:
        return await self.runtime.resume(request)

    async def cancel(self, record: TrackingRecord) -> None:
        # Reconcile an admission whose acknowledgement never reached the product.
        # Exact START replay also fences a racing late dispatcher: it cannot revive
        # the same run after cancellation. No new execution identity is created.
        if not record.admitted:
            await self.start(record)
        for _ in range(3):
            snapshot = await self.status(record)
            if snapshot.status in {RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED}:
                return
            try:
                await self.runtime.cancel(
                    CancelRequest(
                        agent_run_id=record.start.agent_run_id,
                        principal=record.start.principal,
                        idempotency_key=f"remove:{record.id}:{snapshot.revision}",
                        expected_revision=snapshot.revision,
                    )
                )
                return
            except PortError as error:
                if error.error.category != ErrorCategory.CONCURRENCY_CONFLICT:
                    raise
                # Work/resume may advance or finish between STATUS and CANCEL.
                # Re-read; Runtime retains ownership of revision CAS/idempotency.
        raise ProductError("UNAVAILABLE")
