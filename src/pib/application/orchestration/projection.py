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
from pib.identity.models import Principal
from pib.memory.models import ContextKind, ContextRequest
from pib.memory.ports import MemoryPort
from pib.persistence.ports import CanonicalIntentRepository, ConversationRepository
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fingerprint


class MemoryFactory(Protocol):
    def __call__(self, conversation_id: str) -> MemoryPort: ...


class FormationProjection:
    """Exact text read projection. No LLM, semantic rewriting or canonical writes."""

    def __init__(
        self,
        canonical: CanonicalIntentRepository,
        conversations: ConversationRepository,
        memory: MemoryFactory,
    ) -> None:
        self.canonical = canonical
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
        state = "saved"
        principal = record.start.principal
        conversation = str(record.start.input["conversation_id"])
        canonical = await self.canonical.get_version(principal, conversation, version)
        if canonical is None or canonical.canonical_ref != ref:
            raise ProductError("UNAVAILABLE")
        payload = canonical.semantic_payload
        # Preserve the complete original conversation expression, including
        # clarification evidence. A short goal alone can omit constraints.
        expressions: list[str] = []
        for evidence_ref in canonical.provenance_refs:
            evidence = await self.conversations.get(principal, evidence_ref)
            if evidence is not None and evidence.conversation_id == conversation:
                if evidence.original_expression not in expressions:
                    expressions.append(evidence.original_expression)
        title = "; ".join(subject.text for subject in payload.subjects) or (
            payload.goal.text if payload.goal else "What you'd like to follow"
        )
        description = "\n\n".join(expressions) or title
        if canonical.version > 1:
            # Display current accepted meaning, rather than contradictory
            # historical user instructions which were superseded by edits.
            parts = [payload.goal.text if payload.goal else title]
            if payload.subjects:
                parts.append("About: " + "; ".join(s.text for s in payload.subjects))
            strength = {
                "REQUIRED": "Required",
                "PREFERRED": "Preferred",
                "ALLOWED": "Allowed",
                "EXCLUSIVE": "Only",
            }
            for label, requirements in (
                ("", payload.requirements),
                ("Sources: ", payload.source_requirements),
            ):
                for requirement in requirements:
                    prefix = strength[requirement.strength]
                    polarity = "exclude " if requirement.polarity == "EXCLUDE" else ""
                    condition = (
                        " (when: " + requirement.condition.text + ")"
                        if requirement.condition
                        else ""
                    )
                    parts.append(
                        label + prefix + ": " + polarity + requirement.meaning.text + condition
                    )
            for label, value in (
                ("Where", payload.geography),
                ("When", payload.temporal_scope),
                ("How often", payload.cadence),
                ("Delivery", payload.delivery),
            ):
                if value:
                    parts.append(label + ": " + value.text)
            if payload.lifecycle_basis:
                parts.append(payload.lifecycle_basis.text)
            parts.extend("Still unspecified: " + item.target for item in payload.unresolved_items)
            description = "\n\n".join(dict.fromkeys(parts))
        return TrackingView(
            id=record.id,
            state=state,
            title=title,
            description=description,
            frequency_label=payload.cadence.text if payload.cadence else None,
        )
