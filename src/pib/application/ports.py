from typing import Protocol

from pib.application.models import ResponseCommand, TrackingRecord, TrackingView
from pib.identity.models import Principal
from pib.runtime.models import RunSnapshot


class TrackingRepository(Protocol):
    async def create(self, record: TrackingRecord) -> None: ...
    async def get(self, principal: Principal, tracking_id: str) -> TrackingRecord | None: ...
    async def admitted(self, principal: Principal, tracking_id: str) -> None: ...
    async def project(
        self,
        principal: Principal,
        tracking_id: str,
        view: TrackingView,
        canonical_ref: str | None = None,
        canonical_version: int | None = None,
        run_revision: int = 0,
    ) -> None: ...
    async def response(
        self,
        principal: Principal,
        tracking_id: str,
        question_id: str,
    ) -> ResponseCommand | None: ...
    async def reserve_response(self, command: ResponseCommand) -> ResponseCommand: ...
    async def pending(
        self, principal: Principal, tracking_id: str
    ) -> tuple[ResponseCommand, ...]: ...
    async def dispatched(self, command: ResponseCommand) -> None: ...


class FormationProjectionPort(Protocol):
    """Read only projection of canonical output or exact pending evidence."""

    async def view(self, record: TrackingRecord, snapshot: RunSnapshot) -> TrackingView: ...
