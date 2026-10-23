"""PII-owned narrative knowledge, continuity and change contracts v0.1."""

import hashlib
import json
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.types import Contract

WORLD_RETRIEVAL_VERSION = "v0.3"
WORLD_CONTEXT_VERSION = "v0.2"
WORLD_CONTEXT_MAX_BYTES = 50000


def merge_world_context(
    previous: tuple["WorldRevision", ...], incoming: tuple["WorldRevision", ...]
) -> tuple["WorldRevision", ...]:
    """Keep every consulted exact revision; never evict context to fit a later lookup."""
    records: dict[tuple[str, int], WorldRevision] = {}
    for item in (*previous, *incoming):
        key = (item.update.identity_ref, item.revision)
        if key in records and records[key] != item:
            raise ValueError("world revision changed within consulted context")
        records[key] = item
    result = tuple(records.values())
    if (
        len(result) > 12
        or sum(len(x.model_dump_json().encode()) for x in result) > WORLD_CONTEXT_MAX_BYTES
    ):
        raise ValueError("cumulative world context exceeds bound")
    return result


WorldRef = Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[\w:./-]+$")]
WorldIdentity = Annotated[str, Field(pattern=r"^wld_[a-f0-9]{32}$")]
Narrative = Annotated[str, Field(min_length=1, max_length=6000, pattern=r"\S")]
WorldKind = Literal["KNOWLEDGE", "ENTITY", "RELATIONSHIP", "SIGNAL", "EVENT", "CHANGE"]
ChangeKind = Literal[
    "WORLD_CHANGE",
    "KNOWLEDGE_CHANGE",
    "SOURCE_CORRECTION",
    "REPEATED_INFORMATION",
    "HISTORICAL_DISCOVERY",
    "NO_CHANGE",
    "INDETERMINATE",
]


class WorldTime(Contract):
    state: Literal["EFFECTIVE", "PLANNED", "CANCELLED", "UNKNOWN"] = "UNKNOWN"
    effective_from: AwareDatetime | None = None
    effective_until: AwareDatetime | None = None
    planned_for: AwareDatetime | None = None
    source_published_at: AwareDatetime | None = None
    source_corrected_at: AwareDatetime | None = None
    qualification: Narrative

    @model_validator(mode="after")
    def coherent(self) -> "WorldTime":
        if self.state != "EFFECTIVE" and (
            self.effective_from is not None or self.effective_until is not None
        ):
            raise ValueError("uneffective state cannot claim historical validity")
        if self.effective_until and (
            self.effective_from is None or self.effective_until < self.effective_from
        ):
            raise ValueError("invalid effective interval")
        return self


class WorldLink(Contract):
    target_ref: WorldIdentity
    target_version: int = Field(ge=1)
    relation: Literal[
        "SUPPORTS",
        "CONTRADICTS",
        "QUALIFIES",
        "RELATED",
        "SUPERSEDES",
        "SAME_IDENTITY",
        "DISTINCT_IDENTITY",
        "PART_OF",
        "INVESTIGATE",
    ]
    status: Literal["EVIDENCED", "HYPOTHESIS"]
    rationale: Narrative


class WorldUpdate(Contract):
    identity_ref: WorldIdentity
    expected_version: int = Field(ge=0)
    kind: WorldKind
    title: Annotated[str, Field(min_length=1, max_length=250, pattern=r"\S")]
    understanding: Narrative
    uncertainty: Narrative
    applicability: Narrative
    reason: Narrative
    evolution: Literal[
        "ESTABLISH",
        "CORROBORATE",
        "REFINE",
        "CONTRADICT",
        "CORRECT",
        "INVALIDATE",
        "SUPERSEDE",
        "NO_SUBSTANTIVE_CHANGE",
    ]
    status: Literal["CURRENT", "DISPUTED", "INVALID", "SUPERSEDED"] = "CURRENT"
    temporal: WorldTime
    evidence_refs: tuple[WorldRef, ...] = Field(min_length=1, max_length=20)
    links: tuple[WorldLink, ...] = Field(default=(), max_length=20)
    aliases: tuple[Annotated[str, Field(min_length=1, max_length=250)], ...] = Field(
        default=(), max_length=20
    )
    change_kinds: tuple[ChangeKind, ...] = Field(default=(), max_length=7)
    previous_understanding: Narrative | None = None
    revalidate_after: AwareDatetime

    @model_validator(mode="after")
    def coherent(self) -> "WorldUpdate":
        if self.evolution == "INVALIDATE" and self.status != "INVALID":
            raise ValueError("invalidation must invalidate the current interpretation")
        if self.evolution == "SUPERSEDE" and self.status != "SUPERSEDED":
            raise ValueError("superseded interpretation must be marked superseded")
        if (self.expected_version == 0) != (self.evolution == "ESTABLISH"):
            raise ValueError("establishment requires a new identity")
        if self.kind == "EVENT" and not any(
            x.relation == "PART_OF" and x.status == "EVIDENCED" for x in self.links
        ):
            raise ValueError("development needs situation continuity")
        if self.kind == "RELATIONSHIP" and not self.links:
            raise ValueError("relationship needs endpoints")
        if self.kind == "CHANGE" and not self.change_kinds:
            raise ValueError("change assessment needs an explicit disposition")
        if "WORLD_CHANGE" in self.change_kinds and self.temporal.state != "EFFECTIVE":
            raise ValueError("world change needs effective temporal meaning")
        if "NO_CHANGE" in self.change_kinds and "WORLD_CHANGE" in self.change_kinds:
            raise ValueError("no-change and world-change conflict")
        if "INDETERMINATE" in self.change_kinds and "NO_CHANGE" in self.change_kinds:
            raise ValueError("insufficiency is not no-change")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("duplicate evidence")
        return self


class WorldProposal(Contract):
    version: Literal["world-proposal-v0.1"] = "world-proposal-v0.1"
    updates: tuple[WorldUpdate, ...] = Field(default=(), max_length=12)
    context: tuple["WorldRevision", ...] = Field(default=(), max_length=12)

    @model_validator(mode="after")
    def distinct(self) -> "WorldProposal":
        if len({u.identity_ref for u in self.updates}) != len(self.updates):
            raise ValueError("one update per identity per batch")
        if merge_world_context((), self.context) != self.context:
            raise ValueError("duplicate consulted world revision")
        return self


class WorldSource(Contract):
    observation_ref: WorldRef
    source_url: HttpUrl
    observed_at: AwareDatetime
    origin_ref: WorldRef
    attribution: Narrative
    license_url: HttpUrl | None = None


class WorldRevision(Contract):
    version: Literal["world-revision-v0.1"] = "world-revision-v0.1"
    update: WorldUpdate
    revision: int = Field(ge=1)
    run_ref: WorldRef
    source_run_refs: tuple[WorldRef, ...] = Field(min_length=1, max_length=100)
    recorded_at: AwareDatetime
    observed_at: AwareDatetime
    expires_at: AwareDatetime
    review_ref: WorldRef
    sources: tuple[WorldSource, ...] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def coherent(self) -> "WorldRevision":
        if self.revision != self.update.expected_version + 1:
            raise ValueError("revision lineage mismatch")
        if self.expires_at <= self.recorded_at or self.observed_at > self.recorded_at:
            raise ValueError("invalid recording/retention times")
        if self.run_ref not in self.source_run_refs or len(set(self.source_run_refs)) != len(
            self.source_run_refs
        ):
            raise ValueError("incomplete or duplicate source-run lineage")
        if {s.observation_ref for s in self.sources} != set(self.update.evidence_refs):
            raise ValueError("source attribution differs from supporting evidence")
        if any(s.observed_at > self.recorded_at for s in self.sources):
            raise ValueError("source observation follows recording")
        return self


class WorldQuery(Contract):
    text: str = Field(default="", max_length=500)
    identity_refs: tuple[WorldIdentity, ...] = Field(default=(), max_length=20)
    related_to: WorldIdentity | None = None
    kinds: tuple[WorldKind, ...] = Field(default=(), max_length=6)
    effective_at: AwareDatetime | None = None
    recorded_before: AwareDatetime | None = None
    include_history: bool = False
    require_fresh: bool = False
    limit: int = Field(default=8, ge=1, le=12)


WorldProposal.model_rebuild()


def allocated_world_refs(run_ref: str) -> tuple[str, ...]:
    """Opaque application identities, independent of model/source narrative content."""
    return tuple(
        "wld_" + hashlib.sha256(f"world-v0.1:{run_ref}:{i}".encode()).hexdigest()[:32]
        for i in range(12)
    )


def world_fingerprint(context: tuple[WorldRevision, ...]) -> str:
    if len(context) > 12:
        raise ValueError("world context exceeds bound")
    return hashlib.sha256(
        json.dumps(
            [x.model_dump(mode="json") for x in context], sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def validate_world_proposal(
    proposal: WorldProposal,
    evidence_refs: set[str],
    context: tuple[WorldRevision, ...],
) -> None:
    """Reference/version checks, never semantic entailment or identity similarity."""
    known = {(x.update.identity_ref, x.revision): x.update for x in context}
    proposed = {(x.identity_ref, x.expected_version + 1): x for x in proposal.updates}
    for update in proposal.updates:
        if not set(update.evidence_refs).issubset(evidence_refs):
            raise ValueError("world proposal lacks current inspected evidence")
        if update.expected_version:
            prior = known.get((update.identity_ref, update.expected_version))
            if prior is None or prior.kind != update.kind:
                raise ValueError("world revision lacks exact prior understanding")
            if update.previous_understanding != prior.understanding:
                raise ValueError("previous understanding differs from exact prior revision")
        for link in update.links:
            target = proposed.get((link.target_ref, link.target_version)) or known.get(
                (link.target_ref, link.target_version)
            )
            if target is None:
                raise ValueError("world relationship has missing exact endpoint")
            if update.kind == "EVENT" and link.relation == "PART_OF" and target.kind != "SIGNAL":
                raise ValueError("event continuity endpoint is not a situation")
