from typing import Protocol

from pib.runtime.models import (
    CancelRequest,
    ResumeRequest,
    RunRequest,
    RunSnapshot,
    StartRequest,
)


class AgentRuntimePort(Protocol):
    """Authorized lifecycle commands; adapters own atomicity and durable execution.

    Same key and same payload reuse a recorded result; same key with different
    payload fails. Resume checks principal, revision, interaction and compatibility
    atomically. Cancellation is terminal; stale responses cannot revive a run.
    Human waits do not consume operation timeouts. Failures raise PortError.
    """

    async def start(self, request: StartRequest) -> RunSnapshot: ...
    async def status(self, request: RunRequest) -> RunSnapshot: ...
    async def resume(self, request: ResumeRequest) -> RunSnapshot: ...
    async def cancel(self, request: CancelRequest) -> RunSnapshot: ...
