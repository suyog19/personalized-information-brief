"""Private conversation state, separate from Agent #1 and learning evidence."""

from typing import Any, Final, Literal, Protocol

from pydantic import AwareDatetime, Field

from pib.core.conversation import ContextManifest, ConversationFence, Ref, Text
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.runtime.models import StartRequest

PILOT_HISTORY_POLICY: Final = (
    "user-understanding-phase2-review-and-phase3-handoff-v0.1:section-7:pilot-history"
)


class ConversationThread(Contract):
    version: Literal["conversation-thread-v0.1"] = "conversation-thread-v0.1"
    thread_ref: Ref
    fence: ConversationFence
    state: Literal["ACTIVE", "CLOSED", "UNAVAILABLE"]
    revision: int = Field(ge=0)
    policy_ref: Literal[
        "user-understanding-phase2-review-and-phase3-handoff-v0.1:section-7:pilot-history"
    ] = PILOT_HISTORY_POLICY
    created_at: AwareDatetime
    expires_at: AwareDatetime


class ConversationTurn(Contract):
    version: Literal["conversation-turn-v0.1"] = "conversation-turn-v0.1"
    turn_ref: Ref
    submission_key: Ref | None = None
    thread_ref: Ref
    expression: Text
    admitted_at: AwareDatetime
    state: Literal[
        "ADMITTED", "RUNNING", "WAITING_FOR_USER", "COMPLETED", "FAILED", "CANCELLED", "STALE"
    ]
    response_code: Literal["UNAVAILABLE", "WITHHELD", "RECONCILIATION_REQUIRED"]


class ConversationRepository(Protocol):
    async def create(
        self,
        principal: Principal,
        fence: ConversationFence,
        key: str,
    ) -> ConversationThread: ...

    async def read(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
    ) -> tuple[ConversationThread, tuple[ConversationTurn, ...]]: ...

    async def append(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        key: str,
        expected_revision: int,
        expression: str,
        *,
        request: StartRequest | None = None,
        mode: str = "QUESTION",
        historical_authorized: bool = False,
    ) -> ConversationTurn: ...

    async def list_threads(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
    ) -> tuple[ConversationThread, ...]: ...

    async def execution(self, principal: Principal, turn_ref: str) -> dict[str, Any]: ...

    async def artifact(
        self,
        principal: Principal,
        turn_ref: str,
        kind: str,
    ) -> dict[str, Any] | None: ...

    async def store_artifact(
        self,
        principal: Principal,
        turn_ref: str,
        kind: str,
        body: dict[str, Any],
        manifest: ContextManifest,
    ) -> None: ...

    async def set_state(self, principal: Principal, turn_ref: str, state: str) -> None: ...

    async def close(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        expected_revision: int,
    ) -> None: ...

    async def remove(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        expected_revision: int,
    ) -> None: ...

    async def invalidate_response(self, principal: Principal, turn_ref: str) -> None: ...
