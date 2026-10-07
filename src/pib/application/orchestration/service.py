from datetime import UTC, datetime
from uuid import uuid4

from pib.agents.intent_formation.models import UserInput
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION
from pib.application.models import TrackingRecord
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.runtime.models import (
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    RunSnapshot,
    StartRequest,
)
from pib.runtime.ports import AgentRuntimePort


class ApplicationOrchestrator:
    """CREATE selects #1; explicit wait/result outcomes drive the product stage."""

    def __init__(self, runtime: AgentRuntimePort, versions: VersionEnvelope) -> None:
        self.runtime = runtime
        self.versions = versions

    def create_record(self, principal: Principal, message: str) -> TrackingRecord:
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
                versions=self.versions,
                limits=ResourceLimits(),
            ),
        )

    async def start(self, record: TrackingRecord) -> RunSnapshot:
        return await self.runtime.start(record.start)

    def change_record(self, record: TrackingRecord, message: str) -> TrackingRecord:
        fresh = self.create_record(record.start.principal, message)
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
