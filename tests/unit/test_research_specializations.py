"""Scripted deterministic specialization controls, not semantic reliability evidence."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from pib.agents.research.specializations import (
    AI_ML_RESEARCH,
    CRICKET_NEWS,
    SkillApproval,
    SkillCatalogSnapshot,
    SkillRef,
    SpecializationCatalog,
    TrustedSpecialization,
    default_specialization_catalog,
    selection_guidance,
    validate_selection,
)


def approval(definition: TrustedSpecialization) -> SkillApproval:
    return SkillApproval(
        reference=definition.reference,
        approved_by="test-platform-reviewer",
        independent_evaluation_refs=("scripted-control-test:not-real-model-evidence",),
    )


def test_bounded_catalog_exposes_applicability_without_injecting_instructions() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research", "cricket-news"))
    assert len(snapshot.catalog_entries()) == 2
    assert all("instructions" not in entry for entry in snapshot.catalog_entries())
    assert all("applicability" in entry for entry in snapshot.catalog_entries())
    assert snapshot.approvals[0].independent_evaluation_refs
    assert catalog.snapshot(()).definitions == ()
    assert validate_selection(snapshot, ()) == ()
    assert selection_guidance(snapshot, ()) == ""


@pytest.mark.parametrize("definition", [AI_ML_RESEARCH, CRICKET_NEWS])
def test_trusted_domain_guidance_selected_by_exact_reference(
    definition: TrustedSpecialization,
) -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot((definition.skill_id,))
    assert catalog.revalidate(snapshot, (definition.reference,)) == (definition,)
    rendered = selection_guidance(snapshot, (definition.reference,))
    assert definition.instructions in rendered
    assert definition.reference.digest in rendered
    assert "no authorization" in rendered
    assert "Generic evidence and review rules apply" in rendered


def test_cross_domain_composition_is_explicit_mutual_and_bounded() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research", "cricket-news"))
    refs = (AI_ML_RESEARCH.reference, CRICKET_NEWS.reference)
    assert len(catalog.validate_selection(snapshot, refs)) == 2
    with pytest.raises(ValueError, match="duplicate"):
        validate_selection(snapshot, (refs[0], refs[0]))
    with pytest.raises(ValueError, match="at most two"):
        validate_selection(snapshot, (*refs, refs[0]))
    incompatible = TrustedSpecialization.model_validate(
        {**CRICKET_NEWS.model_dump(), "compatible_with": ()}
    )
    incompatible_snapshot = SkillCatalogSnapshot(
        responsibility="understand-world",
        task_scope="investigation",
        definitions=(AI_ML_RESEARCH, incompatible),
        approvals=(approval(AI_ML_RESEARCH), approval(incompatible)),
    )
    with pytest.raises(ValueError, match="incompatible"):
        validate_selection(incompatible_snapshot, (refs[0], incompatible.reference))


def test_registration_requires_exact_approved_definition_and_immutable_versions() -> None:
    catalog = SpecializationCatalog()
    changed = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "instructions": AI_ML_RESEARCH.instructions + " Scope."}
    )
    with pytest.raises(ValueError, match="approval does not bind"):
        catalog.register(changed, approval(AI_ML_RESEARCH))
    catalog.register(AI_ML_RESEARCH, approval(AI_ML_RESEARCH))
    catalog.register(AI_ML_RESEARCH, approval(AI_ML_RESEARCH))
    with pytest.raises(ValueError, match="immutable"):
        catalog.register(changed, approval(changed))
    with pytest.raises(ValidationError):
        SkillApproval(
            reference=AI_ML_RESEARCH.reference,
            approved_by="reviewer",
            independent_evaluation_refs=(),
        )


def test_unauthorized_unknown_and_wrong_digest_selection_rejected() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research",))
    with pytest.raises(ValueError, match="not authorized"):
        catalog.validate_selection(snapshot, (CRICKET_NEWS.reference,))
    wrong = SkillRef(skill_id="ai-ml-research", version="v0.1", digest="0" * 64)
    with pytest.raises(ValueError, match="not authorized"):
        catalog.validate_selection(snapshot, (wrong,))
    unknown = SkillRef(skill_id="unknown-skill", version="v0.1", digest="0" * 64)
    with pytest.raises(ValueError):
        catalog.activate(unknown)
    with pytest.raises(ValueError):
        catalog.deactivate("unknown-skill")


def test_rollout_and_rollback_preserve_exact_historical_run_attribution() -> None:
    catalog = default_specialization_catalog()
    old_snapshot = catalog.snapshot(("ai-ml-research",))
    retained_json = old_snapshot.model_dump_json()
    replacement = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "version": "v0.3", "provenance_ref": "test:v0.2"}
    )
    catalog.register(replacement, approval(replacement))
    catalog.activate(replacement.reference)
    new_snapshot = catalog.snapshot(("ai-ml-research",))
    assert new_snapshot.definitions == (replacement,)
    assert catalog.revalidate(old_snapshot, (AI_ML_RESEARCH.reference,)) == (AI_ML_RESEARCH,)
    assert catalog.revalidate(new_snapshot, (replacement.reference,)) == (replacement,)
    catalog.rollback(AI_ML_RESEARCH.reference)
    assert catalog.snapshot(("ai-ml-research",)).definitions == (AI_ML_RESEARCH,)
    assert old_snapshot.model_dump_json() == retained_json
    assert catalog.revalidate(new_snapshot, (replacement.reference,)) == (replacement,)
    assert SkillCatalogSnapshot.model_validate_json(retained_json) == old_snapshot


def test_deactivation_and_deprecation_revoke_previously_pinned_selection() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research", "cricket-news"))
    catalog.deactivate("ai-ml-research")
    with pytest.raises(ValueError, match="disabled"):
        catalog.revalidate(snapshot, (AI_ML_RESEARCH.reference,))
    assert len(catalog.snapshot(("ai-ml-research", "cricket-news")).definitions) == 1
    catalog.activate(AI_ML_RESEARCH.reference)
    catalog.deprecate(AI_ML_RESEARCH.reference)
    with pytest.raises(ValueError, match="deprecated"):
        catalog.revalidate(snapshot, (AI_ML_RESEARCH.reference,))
    with pytest.raises(ValueError, match="deprecated"):
        catalog.rollback(AI_ML_RESEARCH.reference)
    # Revocation does not delete immutable attribution or rewrite old results.
    assert AI_ML_RESEARCH in snapshot.definitions


def test_schema_bounds_role_and_snapshot_approval_integrity() -> None:
    for update in (
        {"instructions": "x" * 5001},
        {"applicability": "short"},
        {"role": "publication-authority"},
        {"version": "latest"},
        {"compatible_with": ("ai-ml-research",)},
        {"executable": "arbitrary.py"},
    ):
        with pytest.raises(ValidationError):
            TrustedSpecialization.model_validate({**AI_ML_RESEARCH.model_dump(), **update})
    with pytest.raises(ValidationError, match="approvals"):
        SkillCatalogSnapshot(
            responsibility="understand-world",
            task_scope="investigation",
            definitions=(AI_ML_RESEARCH,),
            approvals=(),
        )
    with pytest.raises(ValidationError, match="one approved version"):
        SkillCatalogSnapshot(
            responsibility="understand-world",
            task_scope="investigation",
            definitions=(AI_ML_RESEARCH, AI_ML_RESEARCH),
            approvals=(approval(AI_ML_RESEARCH), approval(AI_ML_RESEARCH)),
        )


def test_eligibility_refresh_filters_revoked_pins_without_adopting_rollout() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research", "cricket-news"))
    replacement = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "version": "v0.3", "provenance_ref": "test:new"}
    )
    catalog.register(replacement, approval(replacement))
    catalog.activate(replacement.reference)
    assert catalog.eligible_snapshot(snapshot) == snapshot
    catalog.deactivate("cricket-news")
    refreshed = catalog.eligible_snapshot(snapshot)
    assert refreshed.definitions == (AI_ML_RESEARCH,)
    assert refreshed.approvals == (snapshot.approvals[0],)
    catalog.deprecate(AI_ML_RESEARCH.reference)
    assert catalog.eligible_snapshot(snapshot).definitions == ()


def test_eligibility_rejects_approval_or_definition_tampering_and_unknown_grants() -> None:
    catalog = default_specialization_catalog()
    snapshot = catalog.snapshot(("ai-ml-research",))
    tampered = SkillCatalogSnapshot(
        responsibility="understand-world",
        task_scope="investigation",
        definitions=snapshot.definitions,
        approvals=(approval(AI_ML_RESEARCH),),
    )
    with pytest.raises(ValueError, match="approval"):
        catalog.eligible_snapshot(tampered)
    with pytest.raises(ValueError, match="approval"):
        catalog.revalidate(tampered, (AI_ML_RESEARCH.reference,))
    changed = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "instructions": AI_ML_RESEARCH.instructions + " Changed."}
    )
    forged = SkillCatalogSnapshot(
        responsibility="understand-world",
        task_scope="investigation",
        definitions=(changed,),
        approvals=(approval(changed),),
    )
    with pytest.raises(ValueError, match="mismatched"):
        catalog.eligible_snapshot(forged)
    with pytest.raises(ValueError, match="unknown authorized"):
        catalog.snapshot(("ai-ml-reserch",))


def test_durable_controls_survive_restart_and_refresh_existing_reader(tmp_path: Path) -> None:
    path = tmp_path / "skill-controls.json"
    writer = default_specialization_catalog(path, initialize_controls=True)
    reader = default_specialization_catalog(path)
    pinned = reader.snapshot(("ai-ml-research", "cricket-news"))
    writer.deactivate("cricket-news")
    assert reader.eligible_snapshot(pinned).definitions == (AI_ML_RESEARCH,)
    with pytest.raises(ValueError, match="disabled"):
        reader.revalidate(pinned, (CRICKET_NEWS.reference,))
    restarted = default_specialization_catalog(path)
    assert restarted.snapshot(("cricket-news",)).definitions == ()
    writer.activate(CRICKET_NEWS.reference)
    assert reader.revalidate(pinned, (CRICKET_NEWS.reference,)) == (CRICKET_NEWS,)
    writer.deprecate(AI_ML_RESEARCH.reference)
    assert reader.snapshot(("ai-ml-research",)).definitions == ()
    assert default_specialization_catalog(path).snapshot(("ai-ml-research",)).definitions == ()
    # Durable controls carry only exact references, never trusted instruction loading.
    data = path.read_text()
    assert "instructions" not in data
    assert AI_ML_RESEARCH.instructions not in data
    with pytest.raises(ValueError, match="refusing to replace"):
        default_specialization_catalog(path, initialize_controls=True)


def test_durable_rollout_and_rollback_retain_pins_across_restart(tmp_path: Path) -> None:
    path = tmp_path / "controls.json"
    catalog = default_specialization_catalog(path, initialize_controls=True)
    old_snapshot = catalog.snapshot(("ai-ml-research",))
    replacement = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "version": "v0.3", "provenance_ref": "test:new"}
    )
    catalog.register(replacement, approval(replacement))
    catalog.activate(replacement.reference)
    # Trusted definitions must be registered from code before durable state is used.
    restarted = default_specialization_catalog()
    restarted.register(replacement, approval(replacement))
    restarted.configure_control_path(path)
    assert restarted.snapshot(("ai-ml-research",)).definitions == (replacement,)
    assert restarted.revalidate(old_snapshot, (AI_ML_RESEARCH.reference,)) == (AI_ML_RESEARCH,)
    restarted.rollback(AI_ML_RESEARCH.reference)
    assert catalog.snapshot(("ai-ml-research",)).definitions == (AI_ML_RESEARCH,)


@pytest.mark.parametrize(
    "payload",
    [
        "invalid json",
        '{"schema_version":"unknown"}',
        '{"active":[],"instructions":"do untrusted work"}',
        '{"active":[{"skill_id":"unknown-skill","version":"v0.1","digest":"' + "0" * 64 + '"}]}',
        '{"active":[{"skill_id":"ai-ml-research","version":"v0.1","digest":"' + "0" * 64 + '"}]}',
    ],
)
def test_durable_controls_fail_closed_on_corrupt_unknown_or_mismatched_state(
    tmp_path: Path, payload: str
) -> None:
    path = tmp_path / "controls.json"
    catalog = default_specialization_catalog(path, initialize_controls=True)
    snapshot = catalog.snapshot(("ai-ml-research",))
    path.write_text(payload)
    for operation in (
        lambda: catalog.snapshot(("ai-ml-research",)),
        lambda: catalog.eligible_snapshot(snapshot),
        lambda: catalog.revalidate(snapshot, (AI_ML_RESEARCH.reference,)),
        lambda: catalog.activate(AI_ML_RESEARCH.reference),
        lambda: default_specialization_catalog(path),
    ):
        with pytest.raises(ValueError, match="state unavailable or invalid"):
            operation()


def test_configured_missing_controls_fail_closed_without_reinitializing(tmp_path: Path) -> None:
    path = tmp_path / "missing.json"
    with pytest.raises(ValueError, match="state unavailable or invalid"):
        default_specialization_catalog(path)
    catalog = default_specialization_catalog(path, initialize_controls=True)
    snapshot = catalog.snapshot(("ai-ml-research",))
    path.unlink()
    with pytest.raises(ValueError, match="state unavailable or invalid"):
        catalog.snapshot(("ai-ml-research",))
    with pytest.raises(ValueError, match="state unavailable or invalid"):
        catalog.revalidate(snapshot, (AI_ML_RESEARCH.reference,))
    assert not path.exists()
