"""One semantic invocation; structural grounding is checked before persistence."""

import json
from dataclasses import asdict, replace
from datetime import datetime
from uuid import NAMESPACE_URL, uuid5

from pydantic import ValidationError

from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.prompt_assets import load_instructions
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef, apply_changes
from pib.memory.learning import LearningSignal, NarrativeProposal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeConflict, Narrative
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort

PROMPT_VERSION = "knowledge-learning-v0.8"
REFLECTIVE_PROMPT_VERSION = "knowledge-reflection-v0.7"
CORRECTION_PROMPT_VERSION = "knowledge-correction-v0.1"
SCHEMA_VERSION = "knowledge-learning-response-v0.2"


def invalid(code: str) -> PortError:
    return PortError(ControlError(category=ErrorCategory.INVALID_STRUCTURED_OUTPUT, code=code))


def prepare_request(signal: LearningSignal, max_output_tokens: int = 2500) -> ModelRequest:
    if (
        signal.mode not in {"IMMEDIATE", "REFLECTIVE", "CORRECTION"}
        or (
            signal.mode != "CORRECTION"
            and len(signal.evidence_refs) != len(signal.sanitized_excerpts)
        )
        or (
            signal.mode == "CORRECTION"
            and (signal.evidence_refs or len(signal.sanitized_excerpts) != 1)
        )
        or len(set(signal.evidence_refs)) != len(signal.evidence_refs)
        or not signal.event_ref.strip()
        or len(signal.current_narratives) > 20
    ):
        raise invalid("LEARNING_INPUT_INVALID")
    evidence: list[dict[str, str | None]] = [
        {"ref": ref, "excerpt": excerpt}
        for ref, excerpt in zip(
            signal.evidence_refs,
            signal.sanitized_excerpts if signal.mode != "CORRECTION" else (),
            strict=True,
        )
    ]
    context: dict[str, object] = {}
    if signal.mode == "CORRECTION":
        evidence = [{"ref": "owner-correction", "excerpt": signal.sanitized_excerpts[0]}]
    if signal.mode == "REFLECTIVE":
        if len(signal.evidence_context) != len(evidence) or not signal.reflection_as_of:
            raise invalid("LEARNING_REFLECTION_CONTEXT_INVALID")
        try:
            times = [
                signal.reflection_as_of,
                *(m.occurred_at for m in signal.evidence_context if m.occurred_at),
            ]
            if any(datetime.fromisoformat(t).tzinfo is None for t in times):
                raise ValueError("Timezone required")
        except ValueError:
            raise invalid("LEARNING_REFLECTION_CONTEXT_INVALID") from None
        for item, metadata in zip(evidence, signal.evidence_context, strict=True):
            if not metadata.source_ref.strip():
                raise invalid("LEARNING_REFLECTION_CONTEXT_INVALID")
            item.update(source_ref=metadata.source_ref, occurred_at=metadata.occurred_at)
        context["reflection_as_of"] = signal.reflection_as_of
    value = json.dumps(
        {
            "mode": signal.mode,
            "evidence": evidence,
            "current_narratives": [asdict(n) for n in signal.current_narratives],
            **context,
        },
        ensure_ascii=False,
    )
    # Fail closed on an oversized context; do not discard arbitrary prior meaning.
    if len(value.encode("utf-8")) > 64000:
        raise invalid("LEARNING_CONTEXT_LIMIT")
    return ModelRequest(
        operation_ref="learning:" + signal.event_ref,
        instructions=load_instructions(
            "pib.agents.knowledge_learning.prompts",
            "knowledge-correction"
            if signal.mode == "CORRECTION"
            else "knowledge-reflection"
            if signal.mode == "REFLECTIVE"
            else "knowledge-learning",
            "v0.1"
            if signal.mode == "CORRECTION"
            else "v0.7"
            if signal.mode == "REFLECTIVE"
            else "v0.8",
        ),
        input_json=value,
        prompt_version=CORRECTION_PROMPT_VERSION
        if signal.mode == "CORRECTION"
        else REFLECTIVE_PROMPT_VERSION
        if signal.mode == "REFLECTIVE"
        else PROMPT_VERSION,
        output_schema_version=SCHEMA_VERSION,
        max_output_tokens=max_output_tokens,
    )


def proposals_from_response(
    value: LearningResponse, principal: Principal, signal: LearningSignal
) -> tuple[NarrativeProposal, ...]:
    if (value.assessment == "NO_CHANGE") != (not value.changes):
        raise invalid("LEARNING_ASSESSMENT_INVALID")
    if not value.semantic_review.accepted():
        # No rejected/unreviewed model prose reaches the durable result ledger.
        return (
            NarrativeProposal(
                "review",
                "",
                None,
                fidelity_accepted=False,
                review_outcome="REVISE" if value.semantic_review.outcome == "REVISE" else "REJECT",
            ),
        )
    current = {n.id: n for n in signal.current_narratives}
    if len(current) != len(signal.current_narratives):
        raise invalid("LEARNING_INPUT_INVALID")
    changes: list[KnowledgeChange] = []
    proposals: list[NarrativeProposal] = []
    for index, change in enumerate(value.changes):
        affected = tuple(NarrativeRef(r.id, r.version) for r in change.affected_refs)
        if any(r.id not in current or current[r.id].version != r.version for r in affected):
            raise invalid("LEARNING_NARRATIVE_REFERENCE_INVALID")
        if not set(change.supporting_evidence_refs) <= set(signal.evidence_refs):
            raise invalid("LEARNING_EVIDENCE_REFERENCE_INVALID")
        allowed = set(signal.evidence_refs) | {
            e for r in affected for e in current[r.id].evidence_refs
        }
        narratives: list[Narrative] = []
        for position, draft in enumerate(change.proposed_narratives):
            if not set(draft.evidence_refs) <= allowed:
                raise invalid("LEARNING_EVIDENCE_REFERENCE_INVALID")
            if change.operation == "REFINE":
                if len(affected) != 1:
                    raise invalid("LEARNING_IDENTITY_INVALID")
                identity = affected[0].id
            else:
                identity = (
                    "knowledge:"
                    + uuid5(
                        NAMESPACE_URL,
                        json.dumps(
                            [
                                principal.tenant_id,
                                principal.user_id,
                                signal.event_ref,
                                index,
                                position,
                            ]
                        ),
                    ).hex
                )
            if contains_obvious_secret_or_payment_data(draft.prose + " " + draft.applicability):
                raise invalid("LEARNING_TECHNICAL_PRIVACY_DENIED")
            narratives.append(
                Narrative(
                    identity,
                    1,
                    draft.prose,
                    draft.basis,
                    draft.applicability,
                    tuple(draft.evidence_refs),
                )
            )
        changes.append(KnowledgeChange(change.operation, affected, tuple(narratives)))
        first = narratives[0] if narratives else None
        proposals.append(
            NarrativeProposal(
                first.id if first else affected[0].id if affected else "invalid",
                first.prose if first else "",
                affected[0].version if affected else None,
                basis=first.basis if first else "EXPLICIT",
                fidelity_accepted=True,
                operation=change.operation,
                affected=affected,
                applicability=first.applicability if first else "",
                evidence_refs=first.evidence_refs
                if first
                else tuple(change.supporting_evidence_refs),
                additional_narratives=tuple(narratives[1:]),
            )
        )
    try:
        apply_changes(current, tuple(changes))
    except (ValueError, KnowledgeConflict):
        raise invalid("LEARNING_BATCH_INVALID") from None
    return tuple(proposals)


class KnowledgeLearningAgent:
    def __init__(self, model: ModelPort, max_output_tokens: int = 2500) -> None:
        self.model = model
        self.max_output_tokens = max_output_tokens
        # Instance is scoped to one Runtime step, never shared across runs.
        self.response: ModelResponse | None = None

    async def evaluate(
        self, principal: Principal, signal: LearningSignal
    ) -> tuple[NarrativeProposal, ...]:
        self.response = None
        if not signal.evidence_refs and signal.mode != "CORRECTION":
            return ()
        self.response = await self.model.generate(
            prepare_request(signal, self.max_output_tokens), LearningResponse
        )
        try:
            value = LearningResponse.model_validate(self.response.output)
        except ValidationError:
            raise invalid("LEARNING_SCHEMA_INVALID") from None
        if signal.mode == "CORRECTION":
            # The wire schema requires grounding refs. This fixed invocation-local
            # label represents explicit management authority, never stored learning evidence.
            proposals = proposals_from_response(
                value, principal, replace(signal, evidence_refs=("owner-correction",))
            )
            return tuple(
                replace(
                    p,
                    evidence_refs=(),
                    additional_narratives=tuple(
                        replace(n, evidence_refs=()) for n in p.additional_narratives
                    ),
                )
                for p in proposals
            )
        return proposals_from_response(value, principal, signal)
