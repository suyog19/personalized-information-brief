from typing import Protocol

from pib.agents.intent_formation.models import ClarificationRequest, ResponseMode
from pib.application.models import (
    ProductError,
    ProductOption,
    ProductQuestion,
    TrackingRecord,
    TrackingView,
)
from pib.application.orchestration.policy import product_state
from pib.application.presentation.service import IntentPresentationService
from pib.identity.models import Principal
from pib.memory.models import ContextKind, ContextRequest
from pib.memory.ports import MemoryPort
from pib.persistence.ports import ConversationRepository
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fingerprint


class MemoryFactory(Protocol):
    def __call__(self, conversation_id: str) -> MemoryPort: ...


class FormationProjection:
    """Pending choice labels and presentation-backed saved views. No model calls."""

    def __init__(
        self,
        presentation: IntentPresentationService,
        conversations: ConversationRepository,
        memory: MemoryFactory,
    ) -> None:
        self.presentation = presentation
        self.conversations = conversations
        self.memory = memory

    async def label(self, principal: Principal, conversation: str, ref: str) -> str:
        evidence = await self.conversations.get(principal, ref)
        if evidence is not None:
            if evidence.conversation_id != conversation:
                raise ProductError("UNAVAILABLE")
            return evidence.original_expression
        # Candidate refs can refer to authorized Personal State / prior meaning.
        # Resolve exact immutable source text, never display the internal ref.
        for kind in (ContextKind.PERSONAL_STATE, ContextKind.PRIOR_INTENT):
            result = await self.memory(conversation).lookup(
                principal,
                ContextRequest(
                    kind=kind,
                    candidate_refs=(ref,),
                    max_items=1,
                    semantic_need="pending choice label",
                    reason="show the exact offered choice",
                ),
            )
            if result.evidence:
                return result.evidence[0].original_expression
        raise ProductError("UNAVAILABLE")

    async def view(self, record: TrackingRecord, snapshot: RunSnapshot) -> TrackingView:
        state = product_state(snapshot)
        principal = record.start.principal
        conversation = str(record.start.input["conversation_id"])
        if state == "needs_input":
            assert snapshot.pending_input is not None
            pending = snapshot.pending_input
            request = ClarificationRequest.model_validate(pending.payload)
            question_id = "q_" + fingerprint([record.id, pending.interaction_ref])
            options = tuple(
                [
                    ProductOption(
                        id="opt_" + fingerprint([question_id, ref]),
                        label=await self.label(principal, conversation, ref),
                    )
                    for ref in request.candidate_refs
                ]
            )
            return TrackingView(
                id=record.id,
                state=state,
                question=ProductQuestion(
                    id=question_id,
                    text=request.question,
                    options=options,
                    allow_text=request.response_mode in (ResponseMode.OPEN, ResponseMode.CONFIRM)
                    or request.allow_other,
                    allow_skip=request.allow_skip,
                    multiple=request.response_mode == ResponseMode.MULTI_SELECT,
                ),
            )
        if state == "saved":
            assert snapshot.result_ref is not None
            ref, raw_version = snapshot.result_ref.rsplit("@", 1)
            return await self.saved(record, ref, int(raw_version))
        return TrackingView(
            id=record.id,
            state=state,
            message="Something went wrong. Please try again." if state == "error" else None,
        )

    async def saved(self, record: TrackingRecord, ref: str, version: int) -> TrackingView:
        representation = await self.presentation.read(
            record.start.principal,
            str(record.start.input["conversation_id"]),
            ref,
            version,
        )
        if not await self.presentation.ready(record.start.principal, ref, version):
            return TrackingView(id=record.id, state="working")
        return TrackingView(
            id=record.id,
            state="saved",
            title=representation.title,
            description=representation.summary,
            details=representation.details,
            unresolved_information=representation.unresolved_information,
            frequency_label=next(
                (detail.value for detail in representation.details if detail.key == "cadence"),
                None,
            ),
        )
