"""Exact admitted-reference projection for closed research output schemas."""

from typing import Any

from pydantic import BaseModel

from pib.agents.research.models import (
    DirectoryResearchDecision,
    ResearchDecision,
    ResearchInput,
    WorldResearchSynthesis,
)
from pib.core.research_review import ResearchReviewResponse, SufficiencyResearchReviewResponse
from pib.memory.task_privacy import Path, TaskPrivacyBuilder, TaskPrivacyDocument
from pib.persistence.research import ResearchPublication
from pib.runtime.policy import fingerprint


def research_output_document(
    output_type: type[BaseModel],
    output: Any,
    context: ResearchInput,
    *,
    preserve_original: bool = False,
) -> TaskPrivacyDocument:
    """Only existing exact records become metadata; every other field is scanned.

    Legacy task-output review uses the original JSON for its unchanged semantic
    request and identity. Preserve those bytes' parsed source for the technical
    projection instead of introducing schema defaults into its source binding.
    """
    if not issubclass(
        output_type,
        (ResearchDecision, ResearchPublication, ResearchReviewResponse, WorldResearchSynthesis),
    ):
        raise ValueError("unsupported focused privacy output schema")
    value = output_type.model_validate(output)
    body = output if preserve_original else value.model_dump(mode="json")
    bindings: dict[Path, str] = {}
    observed = {o.observation_ref for o in context.observations}

    def resolve(path: Path, ref: str, allowed: set[str]) -> None:
        if ref not in allowed:
            raise ValueError("output reference outside admitted resources")
        bindings[path] = ref

    if isinstance(value, DirectoryResearchDecision):
        for i, ref in enumerate(value.curated_source_ids):
            resolve(
                ("curated_source_ids", i),
                ref,
                {s.source_id for s in context.curated_sources.sources}
                if context.curated_sources is not None
                else set(),
            )
    elif isinstance(value, (ResearchPublication, WorldResearchSynthesis)):
        for field in ("outcome", "briefing"):
            resolve((field, "run_ref"), getattr(value, field).run_ref, {context.run_ref})
            resolve(
                (field, "intent", "canonical_ref"),
                getattr(value, field).intent.canonical_ref,
                {context.intent.canonical_ref},
            )
        for i, assessment in enumerate(value.assessments):
            resolve(("assessments", i, "observation_ref"), assessment.observation_ref, observed)
            for j, ref in enumerate(assessment.competing_observation_refs):
                resolve(("assessments", i, "competing_observation_refs", j), ref, observed)
        for i, finding in enumerate(value.briefing.findings):
            for j, ref in enumerate(finding.citation_observation_refs):
                resolve(("briefing", "findings", i, "citation_observation_refs", j), ref, observed)
    elif isinstance(value, ResearchReviewResponse):
        for i, checkpoint in enumerate(value.checkpoints):
            resolve(
                ("checkpoints", i, "action_ref"),
                checkpoint.action_ref,
                {h.action_ref for h in context.history},
            )
        for i, issue in enumerate(value.issues):
            for j, ref in enumerate(issue.observation_refs):
                resolve(("issues", i, "observation_refs", j), ref, observed)
        if isinstance(value, SufficiencyResearchReviewResponse):
            for field in ("requirements", "claims", "source_origins"):
                for i, item in enumerate(getattr(value.sufficiency, field)):
                    for j, ref in enumerate(item.observation_refs):
                        resolve(("sufficiency", field, i, "observation_refs", j), ref, observed)
    # All generated local IDs, rationale, source/user quotations and free text stay
    # narrative. Never promote model strings merely because they look like IDs.
    builder = TaskPrivacyBuilder()
    builder.add("MODEL_OUTPUT", body, bindings)
    return builder.build("TASK_RESPONSE", fingerprint(body))
