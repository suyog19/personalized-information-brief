"""Dormant owner-scoped research storage; callers must authorize before using the port."""

from typing import Annotated, Literal, Protocol

from pydantic import AwareDatetime, Field

from pib.core.research import (
    Briefing,
    CanonicalIntentLink,
    EvidenceAssessment,
    ResearchOutcome,
    SourceObservation,
)
from pib.core.types import Contract, Reference
from pib.identity.models import Principal
from pib.runtime.models import StartRequest

StorageRef = Annotated[Reference, Field(max_length=256)]


class ResearchAdmission(Contract):
    schema_version: Literal["research-storage-v0.1"] = "research-storage-v0.1"
    run_ref: StorageRef
    tracking_ref: StorageRef
    intent: CanonicalIntentLink
    expected_edit_token: StorageRef
    runtime_run_ref: StorageRef
    idempotency_key: StorageRef


class ResearchStorageRecord(Contract):
    admission: ResearchAdmission
    created_at: AwareDatetime
    expires_at: AwareDatetime
    published_at: AwareDatetime | None = None
    revoked_at: AwareDatetime | None = None
    availability: Literal["live", "cancelled", "superseded", "expired"] = "live"


class ResearchPublication(Contract):
    outcome: ResearchOutcome
    briefing: Briefing
    assessments: tuple[EvidenceAssessment, ...] = Field(max_length=600)


class ResearchRepository(Protocol):
    """Authenticated principal only, never owner identity from a model or browser.

    Admission is immutable and idempotent; changed reuse conflicts. Exact tracking
    owner/version/edit-token gates apply to every write/read. Publication validates
    citations against observations loaded from this owner's run in the transaction.
    Revoked/expired/historical artifacts are unavailable, including on replay.
    This port provides no IAM grant, agent execution or semantic fidelity approval.
    """

    async def admit(
        self, principal: Principal, command: ResearchAdmission
    ) -> ResearchStorageRecord: ...
    async def store_observation(
        self, principal: Principal, run_ref: Reference, observation: SourceObservation
    ) -> None: ...
    async def publish(
        self, principal: Principal, run_ref: Reference, publication: ResearchPublication
    ) -> None: ...
    async def get(self, principal: Principal, run_ref: Reference) -> ResearchPublication | None: ...
    async def require_live(
        self, principal: Principal, run_ref: Reference, runtime_run_ref: Reference
    ) -> ResearchStorageRecord: ...
    async def record(
        self, principal: Principal, run_ref: Reference
    ) -> ResearchStorageRecord | None: ...
    async def latest(
        self, principal: Principal, tracking_ref: Reference
    ) -> ResearchStorageRecord | None: ...
    async def save_start(self, principal: Principal, request: StartRequest) -> StartRequest: ...
    async def start_command(
        self, principal: Principal, run_ref: Reference
    ) -> StartRequest | None: ...
    async def cancel(self, principal: Principal, run_ref: Reference) -> None: ...
    async def observations(
        self, principal: Principal, run_ref: Reference
    ) -> tuple[SourceObservation, ...]: ...
