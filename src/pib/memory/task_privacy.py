"""In-memory task privacy projection. Only owning services may attest paths.

No JSON ingress parser or field-name heuristic grants identity trust. Bindings are
exact structural paths resolved by the owning application from admitted records.
The original objects, identities and provenance remain unchanged outside this view.
"""

import json
import re
from dataclasses import dataclass
from typing import Any, Literal, Protocol, runtime_checkable

from pib.core.canonicalization import CanonicalIntent
from pib.core.research import EvidenceAssessment, SourceObservation
from pib.identity.models import Principal
from pib.memory.technical_privacy import (
    contains_obvious_credential_data,
    contains_obvious_secret_or_payment_data,
)
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research_execution import SourcePermit
from pib.runtime.policy import fingerprint

Path = tuple[str | int, ...]
TaskPurpose = Literal["CONVERSATION_CONTEXT", "FOCUSED_CONTEXT", "TASK_RESPONSE"]


@dataclass(frozen=True)
class TaskPrivacyDocument:
    purpose: TaskPurpose
    source_fingerprint: str
    projected_json: str
    version: str = "typed-task-privacy-v0.1"

    @property
    def digest(self) -> str:
        return fingerprint(
            [self.version, self.purpose, self.source_fingerprint, self.projected_json]
        )

    def technical_denied(self) -> bool:
        return contains_obvious_secret_or_payment_data(self.projected_json)


@runtime_checkable
class TypedTaskPrivacyReview(Protocol):
    async def permit_task_context(
        self, principal: Principal, document: TaskPrivacyDocument
    ) -> bool: ...


class TaskPrivacyBuilder:
    """Trusted application helper, never an API deserializer or authorization grant."""

    def __init__(self) -> None:
        self.parts: list[Any] = []
        self._aliases: dict[str, str] = {}

    def add(self, role: str, body: Any, bindings: dict[Path, str] | None = None) -> None:
        # Copy only JSON-compatible values; preserve every unbound value and key.
        value = json.loads(json.dumps(body, ensure_ascii=False, allow_nan=False))
        for path, expected in (bindings or {}).items():
            if contains_obvious_credential_data(expected) or (
                re.fullmatch(r"[\d -]+", expected)
                and contains_obvious_secret_or_payment_data(expected)
            ):
                raise ValueError("unsafe structural identity")
            if not path or not expected:
                raise ValueError("invalid structural attestation")
            parent = value
            for segment in path[:-1]:
                parent = parent[segment]
            if parent[path[-1]] != expected:
                raise ValueError("structural attestation differs from resolved record")
            alias = self._aliases.setdefault(expected, f"reference-{len(self._aliases) + 1}")
            parent[path[-1]] = {"verified_reference": alias}
        self.parts.append(
            {
                "role": role,
                "content": value,
                "verified_paths": [list(path) for path in (bindings or {})],
            }
        )

    def build(self, purpose: TaskPurpose, source_fingerprint: str) -> TaskPrivacyDocument:
        return TaskPrivacyDocument(
            purpose,
            source_fingerprint,
            json.dumps({"parts": self.parts}, ensure_ascii=False, separators=(",", ":")),
        )


def observation_bindings(observation: SourceObservation, permit: SourcePermit) -> dict[Path, str]:
    """Call only with the exact live observation/permit loaded by its owner."""
    if observation.observation_ref != permit.observation_ref:
        raise ValueError("source permit association differs")
    result: dict[Path, str] = {
        ("observation_ref",): observation.observation_ref,
        ("tool_operation_ref",): observation.tool_operation_ref,
    }
    if observation.content_sha256:
        result[("content_sha256",)] = observation.content_sha256
    if observation.source_origin_ref == permit.rights_ref:
        result[("source_origin_ref",)] = permit.rights_ref
    return result


def canonical_bindings(intent: CanonicalIntent) -> dict[Path, str]:
    # Exact accepted canonical and its committed provenance, not model/user JSON.
    return {
        ("canonical_ref",): intent.canonical_ref,
        ("authority_fingerprint",): fingerprint(intent.model_dump(mode="json")),
        **{("provenance_refs", i): ref for i, ref in enumerate(intent.provenance_refs)},
    }


def admitted_evidence_bindings(
    observation: SourceObservation,
    permit: SourcePermit,
    assessments: tuple[EvidenceAssessment, ...],
    allowed_sources: set[str],
) -> dict[Path, str]:
    """Exact references from already admitted source/evaluation records only."""
    result = {
        ("observation", *path): value
        for path, value in observation_bindings(observation, permit).items()
    }
    result[("attribution", "observation_ref")] = permit.observation_ref
    result[("attribution", "rights_ref")] = permit.rights_ref
    # source_lineage contains URLs, not identities: always screen them in full.
    for field in ("lineage_rights_refs",):
        for i, ref in enumerate(getattr(permit, field)):
            result[("attribution", field, i)] = ref
    for i, assessment in enumerate(assessments):
        if assessment.observation_ref != observation.observation_ref:
            raise ValueError("assessment source differs")
        result[("assessments", i, "assessment_ref")] = assessment.assessment_ref
        result[("assessments", i, "observation_ref")] = observation.observation_ref
        for j, ref in enumerate(assessment.competing_observation_refs):
            if ref not in allowed_sources:
                raise ValueError("counterevidence outside admitted sources")
            result[("assessments", i, "competing_observation_refs", j)] = ref
    return result


def published_content_bindings(brief: PublishedBrief) -> dict[Path, str]:
    result: dict[Path, str] = {}
    findings = {f.finding_ref for f in brief.outcome.findings}
    observations = {o.observation_ref for o in brief.observations}
    for i, finding in enumerate(brief.content.findings):
        if finding.finding_ref not in findings or not set(
            finding.citation_observation_refs
        ).issubset(observations):
            raise ValueError("published content association differs")
        result[("findings", i, "finding_ref")] = finding.finding_ref
        for j, ref in enumerate(finding.citation_observation_refs):
            result[("findings", i, "citation_observation_refs", j)] = ref
    for j, ref in enumerate(brief.content.summary.finding_refs):
        if ref not in findings:
            raise ValueError("summary association differs")
        result[("summary", "finding_refs", j)] = ref
    for i, block in enumerate(brief.content.explanation):
        for j, ref in enumerate(block.finding_refs):
            if ref not in findings:
                raise ValueError("explanation association differs")
            result[("explanation", i, "finding_refs", j)] = ref
    return result
