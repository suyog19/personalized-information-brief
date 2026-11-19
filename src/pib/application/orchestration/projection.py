from typing import Protocol

from pib.agents.intent_formation.models import (
    ClarificationRequest,
    IntentFormationInput,
    ResponseMode,
)
from pib.application.models import (
    DraftUnderstanding,
    ProductError,
    ProductOption,
    ProductQuestion,
    TrackingRecord,
    TrackingView,
)
from pib.application.orchestration.policy import product_state
from pib.application.orchestration.recovery import formation_recovery
from pib.application.presentation.service import IntentPresentationService
from pib.identity.models import Principal
from pib.memory.models import ContextKind, ContextRequest
from pib.memory.ports import MemoryPort
from pib.persistence.ports import ConversationRepository
from pib.runtime.execution import RuntimeRepository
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
        runtime_records: RuntimeRepository | None = None,
    ) -> None:
        self.presentation = presentation
        self.conversations = conversations
        self.memory = memory
        self.runtime_records = runtime_records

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
        if state == "saved":
            assert snapshot.result_ref is not None
            ref, raw_version = snapshot.result_ref.rsplit("@", 1)
            return await self.saved(record, ref, int(raw_version))
        principal = record.start.principal
        conversation = str(record.start.input["conversation_id"])
        recovery, message = formation_recovery(snapshot)
        # Only exact owner-authorized retained user wording is eligible here.
        # A schema-valid model candidate (even with PASS) is not display authority.
        original = record.start.input.get("latest_user_input")
        evidence_ref = original.get("evidence_ref") if isinstance(original, dict) else None
        if isinstance(evidence_ref, str):
            expression = await self.conversations.get(principal, evidence_ref)
            if (
                expression
                and expression.conversation_id == conversation
                and expression.role == "user"
            ):
                recovery = recovery.model_copy(
                    update={
                        "draft": DraftUnderstanding(
                            text=expression.original_expression,
                            run_id=snapshot.agent_run_id,
                            revision=snapshot.revision,
                        )
                    }
                )
        if self.runtime_records is not None and state in {"working", "error"}:
            current = await self.runtime_records.get(principal, snapshot.agent_run_id)
            if (
                state == "working"
                and current.snapshot.revision == snapshot.revision
                and current.working_state.get("recovery_route") == "repair"
            ):
                recovery = recovery.model_copy(update={"phase": "repairing"})
                message = "I'm correcting an internal issue before continuing."
            if state == "error" and current.working_state.get("interruption") == "REPAIR_EXHAUSTED":
                recovery = recovery.model_copy(update={"reason": "repair_limit_reached"})
                message = (
                    "I couldn't finish saving after bounded correction attempts. "
                    "Automatic work has stopped. You can edit the retained request."
                )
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
                recovery=recovery,
                message=message,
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
        return TrackingView(
            id=record.id,
            state=state,
            message=message,
            recovery=recovery,
        )

    async def continuation_refs(self, record: TrackingRecord) -> tuple[str, ...]:
        if self.runtime_records is None:
            raise ProductError("UNAVAILABLE")
        current = await self.runtime_records.get(record.start.principal, record.start.agent_run_id)
        recovery, _ = formation_recovery(current.snapshot)
        if "edit_request" not in recovery.actions:
            raise ProductError("CONFLICT")
        value = IntentFormationInput.model_validate(current.working_state["semantic_input"])
        refs = tuple(
            dict.fromkeys((*value.conversation_evidence_refs, value.latest_user_input.evidence_ref))
        )
        if len(refs) > 20:
            raise ProductError("UNAVAILABLE")
        for ref in refs:
            # Reauthorize retained evidence; do not revive removed/foreign input.
            item = await self.conversations.get(record.start.principal, ref)
            if (
                item is None
                or item.role != "user"
                or item.conversation_id != current.conversation_id
            ):
                raise ProductError("UNAVAILABLE")
        return refs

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
