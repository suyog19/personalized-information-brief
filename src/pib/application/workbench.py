"""Read-only, exact-version diagnostics; never starts or resumes an Agent."""

from datetime import datetime
from typing import Any, Literal, Protocol

from pib.application.fulfilment import FulfilmentService
from pib.application.models import ProductError, TrackingRecord
from pib.application.ports import TrackingRepository
from pib.core.canonicalization import CanonicalIntent
from pib.core.types import Contract
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.persistence.ports import CanonicalIntentRepository


class ConversationTurn(Contract):
    role: Literal["user", "assistant"]
    text: str
    evidence_ref: str
    recorded_at: datetime | None = None


class ConversationHistory(Contract):
    status: Literal["PARTIAL", "UNAVAILABLE"]
    turns: tuple[ConversationTurn, ...] = ()
    limitations: tuple[str, ...]


class ConversationHistoryPort(Protocol):
    async def read(self, record: TrackingRecord) -> ConversationHistory: ...


class WorkbenchView(Contract):
    tracking_id: str
    canonical: CanonicalIntent
    conversation: ConversationHistory
    research_status: Literal["NOT_RESEARCHED", "AVAILABLE"] = "NOT_RESEARCHED"
    research_available: bool = False
    research: dict[str, Any] | None = None
    brief_history: tuple[dict[str, Any], ...] = ()
    monitoring: dict[str, Any] | None = None


class ResearchDetailsPort(Protocol):
    async def read(
        self,
        principal: Principal,
        identity: str,
        run_ref: str,
        *,
        diagnostics: bool = False,
        evaluation_excerpts: bool = False,
    ) -> dict[str, Any]: ...

    async def current(
        self,
        principal: Principal,
        identity: str,
        *,
        diagnostics: bool = False,
        evaluation_excerpts: bool = False,
    ) -> dict[str, Any]: ...


class ResearchWorkbench:
    def __init__(
        self,
        tracking: TrackingRepository,
        canonical: CanonicalIntentRepository,
        history: ConversationHistoryPort,
        authorization: AuthorizationPort,
        *,
        dev_owners: frozenset[Principal] = frozenset(),
        research: ResearchDetailsPort | None = None,
        monitoring: FulfilmentService | None = None,
        evaluation_excerpts: bool = False,
    ) -> None:
        # Explicit opt-in: retained excerpts for the owner's own offline evaluation.
        self.evaluation_excerpts = evaluation_excerpts
        self.monitoring = monitoring
        self.tracking, self.canonical, self.history = tracking, canonical, history
        self.authorization, self.dev_owners = authorization, dev_owners
        self.research = research

    def _excerpts(self) -> dict[str, bool]:
        # Passed only when enabled, so the default read is byte-for-byte unchanged.
        return {"evaluation_excerpts": True} if self.evaluation_excerpts else {}

    async def permitted(self, principal: Principal) -> bool:
        if principal not in self.dev_owners:
            return False
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.context.read",
                resource_ref="research-workbench:owner",
            )
        )
        return decision.allowed

    async def read(
        self, principal: Principal, identity: str, token: str, *, run_ref: str | None = None
    ) -> WorkbenchView:
        if not await self.permitted(principal):
            raise ProductError("NOT_FOUND")
        record = await self.tracking.get(principal, identity)
        if record is None:
            raise ProductError("NOT_FOUND")
        if record.edit_token != token or record.state != "saved":
            raise ProductError("CONFLICT")
        if record.canonical_ref is None or record.canonical_version is None:
            raise ProductError("UNAVAILABLE")
        conversation = str(record.start.input["conversation_id"])
        intent = await self.canonical.get_version(principal, conversation, record.canonical_version)
        if intent is None:
            raise ProductError("NOT_FOUND")
        if (
            intent.canonical_ref != record.canonical_ref
            or intent.version != record.canonical_version
            or intent.conversation_id != conversation
            or intent.committed_by.user_id != principal.user_id
            or intent.committed_by.tenant_id != principal.tenant_id
        ):
            raise ProductError("CONFLICT")
        if contains_research_secret_or_payment_data(
            intent.semantic_payload.model_dump(mode="json")
        ):
            raise ProductError("UNAVAILABLE")
        history = await self.history.read(record)
        research: dict[str, Any]
        if run_ref is not None:
            if self.research is None:
                raise ProductError("NOT_FOUND")
            selected = await self.research.read(
                principal, identity, run_ref, diagnostics=True, **self._excerpts()
            )
            if (
                selected.get("canonical_ref") != intent.canonical_ref
                or selected.get("canonical_version") != intent.version
                or selected.get("run_id") != run_ref
                or selected.get("status") in {"SUPERSEDED", "REVOKED"}
            ):
                raise ProductError("CONFLICT")
            research = {"available": False, "run": selected}
        else:
            research = (
                await self.research.current(
                    principal, identity, diagnostics=True, **self._excerpts()
                )
                if self.research
                else {"available": False, "run": None}
            )
        latest = await self.tracking.get(principal, identity)
        if latest is None:
            raise ProductError("NOT_FOUND")
        if latest != record:
            raise ProductError("CONFLICT")
        # Recheck a revoked capability before exposing the projection.
        if not await self.permitted(principal):
            raise ProductError("NOT_FOUND")
        return WorkbenchView(
            monitoring=await self.monitoring.read(principal, identity, diagnostics=True)
            if self.monitoring
            else None,
            tracking_id=identity,
            canonical=intent,
            conversation=history,
            research_status="AVAILABLE" if research["run"] else "NOT_RESEARCHED",
            research_available=research["available"],
            research=research["run"],
            brief_history=tuple(research.get("brief_history", ())),
        )
