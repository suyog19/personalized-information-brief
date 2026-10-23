"""Trusted, versioned instruction-only specializations shared across responsibilities.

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
MAX_REGISTERED_SKILLS = 64
Responsibility = Literal[
    "understand-need",
    "plan-fulfilment",
    "understand-world",
    "recognize-meaningful-change",
    "decide-what-matters",
    "learn-and-adapt",
]
TaskScope = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{1,63}$")]


class SkillRef(Contract):
    skill_id: SkillId
    version: SkillVersion
    digest: Digest


class TrustedSpecialization(Contract):
    domain_id: SkillId
    responsibility: Responsibility
    task_scope: tuple[TaskScope, ...] = Field(min_length=1, max_length=8)
    governance_status: Literal["draft", "approved", "retired"]
    instruction_purpose: Literal["actor", "evaluator"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    skill_id: SkillId
    version: SkillVersion
    applicability: Annotated[str, StringConstraints(min_length=20, max_length=1000, pattern=r"\S")]
    instructions: BoundedText
    provenance_ref: Text
    compatible_with: tuple[SkillId, ...] = Field(default=(), max_length=MAX_CATALOG_SIZE - 1)
    role: Literal["instructions-only"] = "instructions-only"

    @model_validator(mode="after")
    def valid_compatibility(self) -> "TrustedSpecialization":
        if (
            tuple(int(part) for part in self.version[1:].split(".")) >= (0, 3)
            and self.instruction_purpose is None
        ):
            raise ValueError("v0.3 and newer definitions require explicit instruction purpose")
        if self.instruction_purpose is not None:
            evaluator_tasks = [task.endswith("-evaluation") for task in self.task_scope]
            if self.instruction_purpose == "evaluator" and not all(evaluator_tasks):
                raise ValueError("evaluator instructions require evaluation-only task scope")
            if self.instruction_purpose == "actor" and any(evaluator_tasks):
                raise ValueError("actor instructions cannot enter evaluator task scopes")
        if len(set(self.task_scope)) != len(self.task_scope):
            raise ValueError("task scope must contain distinct tasks")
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

    catalog_version: Literal["specialization-catalog-v0.2", "specialization-catalog-v0.3"] = (
        "specialization-catalog-v0.3"
    )
    responsibility: Responsibility
    task_scope: TaskScope
    definitions: tuple[TrustedSpecialization, ...] = Field(max_length=MAX_CATALOG_SIZE)
    approvals: tuple[SkillApproval, ...] = Field(max_length=MAX_CATALOG_SIZE)

    @model_validator(mode="after")
    def unique_ids(self) -> "SkillCatalogSnapshot":
        for definition in self.definitions:
            if (
                definition.responsibility != self.responsibility
                or self.task_scope not in definition.task_scope
                or definition.governance_status != "approved"
            ):
                raise ValueError("skill is not approved for this responsibility and task scope")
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
                "domain_id": definition.domain_id,
                "responsibility": definition.responsibility,
                "task_scope": list(definition.task_scope),
                "governance_status": definition.governance_status,
                "instruction_purpose": definition.instruction_purpose,
                "applicability": definition.applicability,
                "compatible_with": list(definition.compatible_with),
            }
            for definition in self.definitions
        )


class SkillControlState(Contract):
    """Instruction-free single-writer platform lifecycle state."""

    schema_version: Literal["specialization-controls-v0.2"] = "specialization-controls-v0.2"
    active: tuple[SkillRef, ...] = Field(default=(), max_length=MAX_REGISTERED_SKILLS)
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
            if any(self._registered(r).governance_status != "approved" for r in controls.active):
                raise ValueError("active skill is not approved")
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
        if (
            len({item[0] for item in self._definitions} | {definition.skill_id})
            > MAX_REGISTERED_SKILLS
        ):
            raise ValueError("trusted catalog size exceeded")
        self._definitions[key] = definition
        self._approvals[key] = approval

    def activate(self, reference: SkillRef) -> None:
        self._reload_controls()
        self._registered(reference)
        if self._registered(reference).governance_status != "approved":
            raise ValueError("only approved skills may be activated")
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

    def registered_skill_ids(
        self,
        *,
        responsibility: Responsibility,
        task_scope: TaskScope,
        purpose: Literal["actor", "evaluator"] | None = None,
    ) -> tuple[str, ...]:
        """Trusted discovery metadata, never authorization or a permanent routing table.

        The caller intersects this with current platform grants before snapshotting.
        No cache hides newly registered definitions; disabled records remain visible
        as registration metadata but cannot enter an eligible snapshot.
        """
        self._reload_controls()
        return tuple(
            sorted(
                {
                    definition.skill_id
                    for definition in self._definitions.values()
                    if definition.responsibility == responsibility
                    and task_scope in definition.task_scope
                    and definition.governance_status == "approved"
                    and (purpose is None or definition.instruction_purpose == purpose)
                }
            )
        )

    def snapshot(
        self,
        authorized_skill_ids: tuple[str, ...],
        *,
        responsibility: Responsibility,
        task_scope: TaskScope,
    ) -> SkillCatalogSnapshot:
        self._reload_controls()
        authorized = set(authorized_skill_ids)
        known_ids = {key[0] for key in self._definitions}
        if not authorized <= known_ids:
            raise ValueError("unknown authorized specialization identifier")
        definitions = tuple(
            definition
            for (skill_id, version), definition in sorted(self._definitions.items())
            if skill_id in authorized
            and definition.responsibility == responsibility
            and task_scope in definition.task_scope
            and definition.governance_status == "approved"
            and skill_id not in self._disabled
            and self._active.get(skill_id) == version
            and (skill_id, version) not in self._deprecated
        )
        return SkillCatalogSnapshot(
            responsibility=responsibility,
            task_scope=task_scope,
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
            catalog_version=snapshot.catalog_version,
            responsibility=snapshot.responsibility,
            task_scope=snapshot.task_scope,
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
