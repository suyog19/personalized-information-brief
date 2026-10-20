"""Trusted, versioned instruction-only research specializations.

Application/platform code owns this catalog. Model output can select pinned references,
but cannot register, activate or change a definition. Authorization inputs come from
application admission; this module neither authenticates principals nor grants tools.
"""

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from pib.core.types import Contract, Text

SkillId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{1,63}$")]
SkillVersion = Annotated[str, StringConstraints(pattern=r"^v[0-9]+\.[0-9]+(?:\.[0-9]+)?$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
BoundedText = Annotated[str, StringConstraints(min_length=20, max_length=5000, pattern=r"\S")]
MAX_SPECIALIZATIONS = 2
MAX_CATALOG_SIZE = 8


class SkillRef(Contract):
    skill_id: SkillId
    version: SkillVersion
    digest: Digest


class TrustedSpecialization(Contract):
    skill_id: SkillId
    version: SkillVersion
    applicability: Annotated[str, StringConstraints(min_length=20, max_length=1000, pattern=r"\S")]
    instructions: BoundedText
    provenance_ref: Text
    compatible_with: tuple[SkillId, ...] = Field(default=(), max_length=MAX_CATALOG_SIZE - 1)
    role: str = Field(default="research-instructions-only", pattern=r"^research-instructions-only$")

    @model_validator(mode="after")
    def valid_compatibility(self) -> "TrustedSpecialization":
        if self.skill_id in self.compatible_with or len(set(self.compatible_with)) != len(
            self.compatible_with
        ):
            raise ValueError("compatibility must name distinct other skills")
        return self

    @property
    def reference(self) -> SkillRef:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return SkillRef(
            skill_id=self.skill_id,
            version=self.version,
            digest=hashlib.sha256(payload.encode()).hexdigest(),
        )


class SkillApproval(Contract):
    reference: SkillRef
    approved_by: Text
    independent_evaluation_refs: tuple[Text, ...] = Field(min_length=1, max_length=8)


class SkillCatalogSnapshot(Contract):
    """Application-owned per-run input; persist alongside the selected references."""

    catalog_version: str = Field(default="research-specializations-v0.1")
    definitions: tuple[TrustedSpecialization, ...] = Field(max_length=MAX_CATALOG_SIZE)
    approvals: tuple[SkillApproval, ...] = Field(max_length=MAX_CATALOG_SIZE)

    @model_validator(mode="after")
    def unique_ids(self) -> "SkillCatalogSnapshot":
        ids = [definition.skill_id for definition in self.definitions]
        if len(ids) != len(set(ids)):
            raise ValueError("snapshot must contain one approved version per skill")
        if {a.reference for a in self.approvals} != {d.reference for d in self.definitions}:
            raise ValueError("snapshot approvals must bind every exact definition")
        if len(self.approvals) != len(self.definitions):
            raise ValueError("snapshot requires one approval per definition")
        return self

    def catalog_entries(self) -> tuple[dict[str, object], ...]:
        """Bounded descriptions for LLM choice; no keyword routing or classifier."""
        return tuple(
            {
                "reference": definition.reference.model_dump(mode="json"),
                "applicability": definition.applicability,
                "compatible_with": list(definition.compatible_with),
            }
            for definition in self.definitions
        )


class SkillControlState(Contract):
    """Instruction-free single-writer platform lifecycle state."""

    schema_version: Literal["research-skill-controls-v0.1"] = "research-skill-controls-v0.1"
    active: tuple[SkillRef, ...] = Field(default=(), max_length=MAX_CATALOG_SIZE)
    disabled: tuple[SkillRef, ...] = ()
    deprecated: tuple[SkillRef, ...] = ()

    @model_validator(mode="after")
    def consistent_controls(self) -> "SkillControlState":
        if len({ref.skill_id for ref in self.active}) != len(self.active):
            raise ValueError("duplicate active skill identity")
        for refs in (self.disabled, self.deprecated):
            if len(set(refs)) != len(refs):
                raise ValueError("duplicate lifecycle reference")
        if {ref.skill_id for ref in self.active} & {ref.skill_id for ref in self.disabled}:
            raise ValueError("disabled skill cannot be active")
        if set(self.active) & set(self.deprecated):
            raise ValueError("deprecated skill cannot be active")
        return self


class SpecializationCatalog:
    """Platform-controlled trusted registry with immutable versions and run pinning.

    Mutators are application configuration operations, never agent tools. Callers
    must admit their platform operator separately. Evaluation references identify
    review evidence; they do not claim real-model semantic reliability.
    """

    def __init__(self, control_path: Path | None = None) -> None:
        self._control_path = control_path
        self._definitions: dict[tuple[str, str], TrustedSpecialization] = {}
        self._approvals: dict[tuple[str, str], SkillApproval] = {}
        self._active: dict[str, str] = {}
        self._disabled: set[str] = set()
        self._deprecated: set[tuple[str, str]] = set()

    def configure_control_path(self, path: Path, *, initialize: bool = False) -> None:
        """Bind operator-owned state; initialization is an explicit one-time operation.

        A single authorized writer owns this file. Concurrent readers reload atomically
        replaced state. Multiwriter/distributed administration is outside this contract.
        """
        self._control_path = path
        if initialize:
            if path.exists():
                raise ValueError("refusing to replace existing specialization control state")
            self._write_controls()
        self._reload_controls()

    def _reload_controls(self) -> None:
        if self._control_path is None:
            return
        try:
            controls = SkillControlState.model_validate_json(self._control_path.read_text())
            for reference in (*controls.active, *controls.disabled, *controls.deprecated):
                self._registered(reference)
        except (OSError, ValueError) as exc:
            raise ValueError("specialization control state unavailable or invalid") from exc
        self._active = {reference.skill_id: reference.version for reference in controls.active}
        self._disabled = {reference.skill_id for reference in controls.disabled}
        self._deprecated = {(r.skill_id, r.version) for r in controls.deprecated}

    def _write_controls(self) -> None:
        if self._control_path is None:
            return
        controls = SkillControlState(
            active=tuple(
                self._definitions[(skill_id, version)].reference
                for skill_id, version in sorted(self._active.items())
            ),
            disabled=tuple(
                definition.reference
                for key, definition in sorted(self._definitions.items())
                if key[0] in self._disabled
            ),
            deprecated=tuple(self._definitions[key].reference for key in sorted(self._deprecated)),
        )
        # Same-directory replace is atomic for readers; no half-written JSON is exposed.
        path = self._control_path
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, delete=False
            ) as handle:
                temporary = handle.name
                handle.write(controls.model_dump_json())
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            temporary = None
        except OSError as exc:
            raise ValueError("cannot persist specialization control state") from exc
        finally:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)

    def register(self, definition: TrustedSpecialization, approval: SkillApproval) -> None:
        definition = TrustedSpecialization.model_validate(definition.model_dump())
        approval = SkillApproval.model_validate(approval.model_dump())
        if approval.reference != definition.reference:
            raise ValueError("approval does not bind this exact skill definition")
        key = (definition.skill_id, definition.version)
        if key in self._definitions:
            if self._definitions[key] != definition or self._approvals[key] != approval:
                raise ValueError("registered skill versions and approvals are immutable")
            return
        if len({item[0] for item in self._definitions} | {definition.skill_id}) > MAX_CATALOG_SIZE:
            raise ValueError("trusted catalog size exceeded")
        self._definitions[key] = definition
        self._approvals[key] = approval

    def activate(self, reference: SkillRef) -> None:
        self._reload_controls()
        self._registered(reference)
        if (reference.skill_id, reference.version) in self._deprecated:
            raise ValueError("deprecated version cannot be activated")
        self._active[reference.skill_id] = reference.version
        self._disabled.discard(reference.skill_id)
        self._write_controls()

    def deactivate(self, skill_id: str) -> None:
        self._reload_controls()
        if skill_id not in {key[0] for key in self._definitions}:
            raise ValueError("unknown skill")
        self._disabled.add(skill_id)
        self._active.pop(skill_id, None)
        self._write_controls()

    def deprecate(self, reference: SkillRef) -> None:
        self._reload_controls()
        self._registered(reference)
        self._deprecated.add((reference.skill_id, reference.version))
        if self._active.get(reference.skill_id) == reference.version:
            self._active.pop(reference.skill_id)
        self._write_controls()

    def rollback(self, reference: SkillRef) -> None:
        """Activate a previously approved, nondeprecated exact version."""
        self.activate(reference)

    def snapshot(self, authorized_skill_ids: tuple[str, ...]) -> SkillCatalogSnapshot:
        self._reload_controls()
        authorized = set(authorized_skill_ids)
        known_ids = {key[0] for key in self._definitions}
        if not authorized <= known_ids:
            raise ValueError("unknown authorized specialization identifier")
        definitions = tuple(
            definition
            for (skill_id, version), definition in sorted(self._definitions.items())
            if skill_id in authorized
            and skill_id not in self._disabled
            and self._active.get(skill_id) == version
            and (skill_id, version) not in self._deprecated
        )
        return SkillCatalogSnapshot(
            definitions=definitions,
            approvals=tuple(self._approvals[(d.skill_id, d.version)] for d in definitions),
        )

    def eligible_snapshot(self, snapshot: SkillCatalogSnapshot) -> SkillCatalogSnapshot:
        """Refresh revocations without replacing the run's exact approved versions."""
        self._reload_controls()
        snapshot = SkillCatalogSnapshot.model_validate(snapshot.model_dump())
        approvals = {a.reference: a for a in snapshot.approvals}
        definitions = []
        for definition in snapshot.definitions:
            reference = definition.reference
            key = (reference.skill_id, reference.version)
            if (
                self._registered(reference) != definition
                or self._approvals[key] != approvals[reference]
            ):
                raise ValueError("pinned definition or approval does not match trusted registry")
            if reference.skill_id not in self._disabled and key not in self._deprecated:
                definitions.append(definition)
        return SkillCatalogSnapshot(
            definitions=tuple(definitions),
            approvals=tuple(approvals[d.reference] for d in definitions),
        )

    def revalidate(
        self, snapshot: SkillCatalogSnapshot, references: tuple[SkillRef, ...]
    ) -> tuple[TrustedSpecialization, ...]:
        return self.validate_selection(snapshot, references)

    def validate_selection(
        self, snapshot: SkillCatalogSnapshot, references: tuple[SkillRef, ...]
    ) -> tuple[TrustedSpecialization, ...]:
        self.eligible_snapshot(snapshot)
        selected = validate_selection(snapshot, references)
        for definition in selected:
            reference = definition.reference
            registered = self._registered(reference)
            if (
                registered != definition
                or reference.skill_id in self._disabled
                or (reference.skill_id, reference.version) in self._deprecated
            ):
                raise ValueError("skill is disabled or deprecated")
        return selected

    def render_selection(
        self, snapshot: SkillCatalogSnapshot, references: tuple[SkillRef, ...]
    ) -> str:
        self.validate_selection(snapshot, references)
        return selection_guidance(snapshot, references)

    def _registered(self, reference: SkillRef) -> TrustedSpecialization:
        definition = self._definitions.get((reference.skill_id, reference.version))
        if definition is None or definition.reference != reference:
            raise ValueError("unknown skill or mismatched version digest")
        return definition


def validate_selection(
    snapshot: SkillCatalogSnapshot, references: tuple[SkillRef, ...]
) -> tuple[TrustedSpecialization, ...]:
    """Validate model references against the application-owned, admitted run snapshot.

    This pure check does not replace live catalog revocation or fresh admission.
    """
    snapshot = SkillCatalogSnapshot.model_validate(snapshot.model_dump())
    if len(references) > MAX_SPECIALIZATIONS:
        raise ValueError("at most two specializations may be composed")
    if len({reference.skill_id for reference in references}) != len(references):
        raise ValueError("duplicate skill selection")
    eligible = {definition.reference: definition for definition in snapshot.definitions}
    selected = []
    for reference in references:
        if reference not in eligible:
            raise ValueError("skill is not authorized and pinned for this run")
        selected.append(eligible[reference])
    for first in selected:
        for second in selected:
            if first != second and second.skill_id not in first.compatible_with:
                raise ValueError("selected skills are incompatible")
    return tuple(selected)


def selection_guidance(snapshot: SkillCatalogSnapshot, references: tuple[SkillRef, ...]) -> str:
    selected = validate_selection(snapshot, references)
    if not selected:
        return ""
    return (
        "Trusted specialization instructions: these grant no authorization, provider, "
        "financial, consent, or publication authority. Generic evidence and review rules apply.\n"
        + "\n\n".join(
            f"{item.skill_id}@{item.version} sha256:{item.reference.digest}\n{item.instructions}"
            for item in selected
        )
    )


AI_ML_RESEARCH = TrustedSpecialization(
    skill_id="ai-ml-research",
    version="v0.1",
    applicability=(
        "Research about AI/ML papers, models, datasets, benchmarks or experimental findings, "
        "including comparisons and disputed scientific conclusions."
    ),
    provenance_ref="repository:research-specializations-v0.1:ai-ml-research",
    compatible_with=("cricket-news",),
    instructions=(
        "Discover original papers, proceedings, official dataset/model documentation and "
        "authoritative correction notices within admitted sources. Inspect methods and results, "
        "not only abstracts or press summaries. Distinguish preprints from peer-reviewed versions; "
        "inspect publication dates, versions, retractions and corrections. Compare benchmark "
        "versions, dataset splits, contamination risks, metrics and units, experimental settings, "
        "compute budgets and evaluated populations before treating reported scores as comparable. "
        "Inspect baselines, uncertainty and reproducibility details such as released code, data "
        "and evaluation protocols; absence of available artifacts limits reproducibility claims. "
        "A benchmark advantage in one setting does not establish general superiority or causal "
        "claims. Investigate conflicting conclusions through original methods and follow-up "
        "evidence; scope differences can explain apparent disagreement. Prefer a correction or "
        "stronger applicable experiment only with inspected justification, retaining superseded "
        "claims and provenance. Preserve genuine unresolved disagreement and material limitations "
        "for sufficiency review. Syndicated paper summaries are one origin, "
        "not independent replication."
    ),
)

CRICKET_NEWS = TrustedSpecialization(
    skill_id="cricket-news",
    version="v0.1",
    applicability=(
        "Cricket match news, schedules, scores, results or player reporting, including temporal "
        "updates and reconciliation of conflicting match accounts."
    ),
    provenance_ref="repository:research-specializations-v0.1:cricket-news",
    compatible_with=("ai-ml-research",),
    instructions=(
        "Identify format, tournament, season, teams, venue and match date with timezone before "
        "joining reports; similar team names and repeated fixtures are not identical matches. "
        "Distinguish scheduled, live, interrupted, abandoned and completed states. Seek official "
        "scorecards and competition notices within authorized sources, inspecting innings, player "
        "identity, score units and match status. Secondary reporting may add context but does not "
        "replace an inspected scorecard for exact results. Check report/update times and "
        "revised targets, corrected scores and late results; a live innings score and final "
        "result can both be accurate at their respective times. Preserve prior accounts with "
        "timestamps when a later correction supersedes them. Do not infer a winner from a "
        "scheduled, interrupted or incomplete state. Inspect original notices to reconcile "
        "conflicting results; authority alone does not erase a material unexplained discrepancy. "
        "Group syndicated wire stories by common origin. Preserve unresolved identity, temporal "
        "or contextual disagreement and qualify output rather than manufacturing a final result."
    ),
)


def default_specialization_catalog(
    control_path: Path | None = None, *, initialize_controls: bool = False
) -> SpecializationCatalog:
    """Development trusted configuration with scripted independent-review evidence only."""
    catalog = SpecializationCatalog()
    for definition in (AI_ML_RESEARCH, CRICKET_NEWS):
        catalog.register(
            definition,
            SkillApproval(
                reference=definition.reference,
                approved_by="platform-code-review:development-only-res-architecture-v0.1",
                independent_evaluation_refs=(
                    "tests/unit/test_research_specializations.py",
                    "docs/implementation/cluster7-specialization-behaviors-v0.1.md",
                    "docs/implementation/cluster7-res-module-independent-review-v0.1.md",
                ),
            ),
        )
        catalog.activate(definition.reference)
    if control_path is not None:
        catalog.configure_control_path(control_path, initialize=initialize_controls)
    elif initialize_controls:
        raise ValueError("control path is required for initialization")
    return catalog
