"""In-memory task privacy projection. Only owning services may attest paths.

No JSON ingress parser or field-name heuristic grants identity trust. Bindings are
exact structural paths resolved by the owning application from admitted records.
The original objects, identities and provenance remain unchanged outside this view.
"""

import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Literal, Protocol, runtime_checkable

from pib.core.canonicalization import CanonicalIntent
from pib.core.research import EvidenceAssessment, SourceObservation
from pib.core.world import WorldRevision
from pib.identity.models import Principal
from pib.memory.technical_privacy import (
    contains_obvious_credential_data,
    contains_obvious_secret_or_payment_data,
)
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research_execution import SourcePermit, utc_now
from pib.runtime.policy import fingerprint

Path = tuple[str | int, ...]
TaskPurpose = Literal["CONVERSATION_CONTEXT", "FOCUSED_CONTEXT", "TASK_RESPONSE"]


TASK_PRIVACY_VERSION = "typed-task-privacy-v0.2"


@dataclass(frozen=True)
class TaskPrivacyBoundary:
    """App-issued assessment context, never a resource or provider authorization.

    Owning services resolve records/rights first. No ingress JSON can restore this
    authority. Even PUBLIC_RESEARCH is fully screened for leaks/secrets/injection.
    """

    classification: Literal[
        "PUBLIC_RESEARCH",
        "OWNER_PRIVATE_TASK",
        "SHARED_WORLD",
        "OTHER_OWNER_PRIVATE",
        "UNAUTHORIZED",
        "UNKNOWN",
    ] = "UNKNOWN"
    provenance: Literal[
        "UNVERIFIED", "ADMITTED_INTERNET_SOURCE", "OWNED_TASK_RECORD", "ADMITTED_SHARED_WORLD"
    ] = "UNVERIFIED"
    provider_processing: Literal["EXISTING_NON_SENSITIVE_TASK", "UNSUPPORTED"] = (
        "EXISTING_NON_SENSITIVE_TASK"
    )
    release_audience: Literal["ORIGINATING_OWNER", "UNSUPPORTED"] = "ORIGINATING_OWNER"

    def denial(self) -> str | None:
        if self.classification in {"OTHER_OWNER_PRIVATE", "UNAUTHORIZED"}:
            return "UNAUTHORIZED_CONTEXT"
        if self.provider_processing != "EXISTING_NON_SENSITIVE_TASK":
            return "PROVIDER_PROCESSING_UNSUPPORTED"
        if self.release_audience != "ORIGINATING_OWNER":
            return "DISCLOSURE_NOT_PERMITTED"
        required = {
            "PUBLIC_RESEARCH": "ADMITTED_INTERNET_SOURCE",
            "OWNER_PRIVATE_TASK": "OWNED_TASK_RECORD",
            "SHARED_WORLD": "ADMITTED_SHARED_WORLD",
            "UNKNOWN": "UNVERIFIED",
        }
        if required.get(self.classification) != self.provenance:
            return "UNAUTHORIZED_CONTEXT"
        return None


def public_research_boundary(
    observation: SourceObservation, permit: SourcePermit, *, internal: bool = False
) -> TaskPrivacyBoundary:
    """Only after an owning reader revalidates the exact stored observation/permit.

    PUBLIC default/URL is insufficient. The existing anonymous Internet tool's
    admitted original-source provenance and live retention permit provide the
    internal evidence boundary. Ordinary context release still requires display
    permission; internal research processing is separately screened for privacy.
    Neither establishes that content is privacy-permissible.
    """
    if (
        observation.observation_ref != permit.observation_ref
        or (not internal and not permit.display_excerpt)
        or permit.expires_at <= utc_now()
    ):
        raise ValueError("source privacy boundary lacks live admitted permit")
    if (
        observation.information_boundary == "PUBLIC"
        and permit.acquisition_origin == "INDEPENDENT_ORIGINAL"
        and (
            permit.license_url
            or (
                internal
                and any(
                    p.basis == "ADMIN_PUBLIC"
                    and p.operation == "store"
                    and str(p.source_url) == str(observation.source_url)
                    and p.authorization_ref == permit.rights_ref
                    for p in permit.operation_permissions
                )
            )
        )
        and permit.attribution_notice
    ):
        return TaskPrivacyBoundary("PUBLIC_RESEARCH", "ADMITTED_INTERNET_SOURCE")
    return TaskPrivacyBoundary()  # Legacy/fixture provenance is never promoted.


def shared_world_boundary(revision: WorldRevision) -> TaskPrivacyBoundary:
    """Only for exact revisions returned by the existing rights-revalidating owner."""
    if revision.expires_at <= utc_now() or not revision.sources:
        raise ValueError("shared world privacy boundary unavailable")
    return TaskPrivacyBoundary("SHARED_WORLD", "ADMITTED_SHARED_WORLD")


@dataclass(frozen=True)
class TaskPrivacyDocument:
    purpose: TaskPurpose
    source_fingerprint: str
    projected_json: str
    version: str = TASK_PRIVACY_VERSION
    boundaries: tuple[TaskPrivacyBoundary, ...] = ()

    @property
    def digest(self) -> str:
        return fingerprint(
            [
                self.version,
                self.purpose,
                self.source_fingerprint,
                self.projected_json,
                [asdict(boundary) for boundary in self.boundaries],
            ]
        )

    def boundary_denial(self) -> str | None:
        parts = json.loads(self.projected_json)["parts"]
        if self.version != TASK_PRIVACY_VERSION or len(parts) != len(self.boundaries):
            return "UNAUTHORIZED_CONTEXT"
        for part, boundary in zip(parts, self.boundaries, strict=True):
            if part.get("boundary") != asdict(boundary):
                return "UNAUTHORIZED_CONTEXT"
            if denied := boundary.denial():
                return denied
        return None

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
        self.boundaries: list[TaskPrivacyBoundary] = []
        self._aliases: dict[str, str] = {}

    def add(
        self,
        role: str,
        body: Any,
        bindings: dict[Path, str] | None = None,
        *,
        boundary: TaskPrivacyBoundary | None = None,
    ) -> None:
        boundary = boundary or TaskPrivacyBoundary()
        if not isinstance(boundary, TaskPrivacyBoundary):
            raise ValueError("task boundary must be application issued")
        self.boundaries.append(boundary)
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
                "boundary": asdict(boundary),
                "content": value,
                "verified_paths": [list(path) for path in (bindings or {})],
            }
        )

    def build(self, purpose: TaskPurpose, source_fingerprint: str) -> TaskPrivacyDocument:
        return TaskPrivacyDocument(
            purpose,
            source_fingerprint,
            json.dumps({"parts": self.parts}, ensure_ascii=False, separators=(",", ":")),
            boundaries=tuple(self.boundaries),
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
