"""Privacy-only aliases for exact references in closed learning output schemas."""

import json
import re
from typing import Any

from pydantic import BaseModel

from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.feedback import FeedbackReview
from pib.memory.learning import LearningSignal
from pib.memory.task_privacy import Path, TaskPrivacyBuilder
from pib.model.models import ModelRequest
from pib.runtime.policy import fingerprint

_EVIDENCE_REFERENCE = re.compile(r"(?:feedback-learning|learning-source):[a-f0-9]{64}")
_NARRATIVE_REFERENCE = re.compile(r"knowledge:[a-f0-9]{32}")


def learning_output_privacy_text(
    request: ModelRequest,
    output: Any,
    output_type: type[BaseModel],
    signal: LearningSignal,
) -> str:
    """Keep prose/unknown refs strict; never modify the output or its durable receipt.

    Complete issued formats also require exact membership in the revalidated
    learning signal. Downstream grounding and independent review still
    validate the original output and retain their veto.
    """
    if output_type is not LearningResponse and output_type is not FeedbackReview:
        return json.dumps(output, ensure_ascii=False)
    value = output_type.model_validate(output)
    body = value.model_dump(mode="json")
    bindings: dict[Path, str] = {}
    evidence = {ref for ref in signal.evidence_refs if _EVIDENCE_REFERENCE.fullmatch(ref)}
    current = {n.id: n for n in signal.current_narratives}

    def bind(path: Path, ref: str, allowed: set[str]) -> None:
        if ref in allowed:
            bindings[path] = ref

    if isinstance(value, LearningResponse):
        for i, change in enumerate(value.changes):
            allowed = set(evidence)
            for j, affected in enumerate(change.affected_refs):
                narrative = current.get(affected.id)
                if (
                    narrative is not None
                    and narrative.version == affected.version
                    and _NARRATIVE_REFERENCE.fullmatch(narrative.id)
                ):
                    bind(("changes", i, "affected_refs", j, "id"), affected.id, {narrative.id})
                    allowed.update(
                        ref for ref in narrative.evidence_refs if _EVIDENCE_REFERENCE.fullmatch(ref)
                    )
            for j, ref in enumerate(change.supporting_evidence_refs):
                bind(("changes", i, "supporting_evidence_refs", j), ref, evidence)
            for j, draft in enumerate(change.proposed_narratives):
                for k, ref in enumerate(draft.evidence_refs):
                    bind(("changes", i, "proposed_narratives", j, "evidence_refs", k), ref, allowed)
    elif isinstance(value, FeedbackReview):
        digest = json.loads(request.input_json).get("input_fingerprint")
        if value.input_fingerprint == digest:
            bindings[("input_fingerprint",)] = value.input_fingerprint
        for i, objection in enumerate(value.objections):
            for j, ref in enumerate(objection.basis_refs):
                bind(
                    ("objections", i, "basis_refs", j),
                    ref,
                    evidence | {ref for ref in current if _NARRATIVE_REFERENCE.fullmatch(ref)},
                )
    builder = TaskPrivacyBuilder()
    builder.add("MODEL_OUTPUT", body, bindings)
    return builder.build("TASK_RESPONSE", fingerprint(body)).projected_json
