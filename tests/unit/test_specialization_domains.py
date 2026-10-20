"""Deterministic role/domain/lifecycle controls; no real-model semantic assurance."""

import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from pib.specialization.catalog import (
    SkillApproval,
    SkillCatalogSnapshot,
    SkillRef,
    SpecializationCatalog,
    TrustedSpecialization,
    selection_guidance,
    validate_selection,
)
from pib.specialization.domains import (
    AI_ML_RESEARCH,
    DOMAIN_SPECIALIZATIONS,
    LEGACY_AI_ML_RESEARCH,
    LEGACY_CRICKET_NEWS,
    domain_skill_catalog,
    domain_skill_ids,
)


def test_each_defined_role_has_distinct_compatible_domain_guidance():
    catalog = domain_skill_catalog()
    assert len(DOMAIN_SPECIALIZATIONS) == 34
    scopes = {
        (d.responsibility, d.task_scope[0], d.instruction_purpose) for d in DOMAIN_SPECIALIZATIONS
    }
    assert len(scopes) == 17
    assert len({d.instructions for d in DOMAIN_SPECIALIZATIONS}) == 34
    for responsibility, task, purpose in scopes:
        ids = domain_skill_ids(responsibility, task, purpose=purpose)
        assert len(ids) == 2
        snapshot = catalog.snapshot(ids, responsibility=responsibility, task_scope=task)
        assert {d.domain_id for d in snapshot.definitions} == {"ai-ml", "cricket"}
        refs = tuple(d.reference for d in snapshot.definitions)
        assert len(catalog.revalidate(snapshot, refs)) == 2
        assert all(d.version == "v0.3" for d in snapshot.definitions)
        assert all(d.instruction_purpose == purpose for d in snapshot.definitions)
        assert snapshot.catalog_version == "specialization-catalog-v0.3"


def test_evaluator_criteria_are_separate_and_actor_selection_cannot_enter_review_scope():
    catalog = domain_skill_catalog()
    actor_ids = domain_skill_ids("understand-world", "investigation", purpose="actor")
    reviewer_ids = domain_skill_ids("understand-world", "research-evaluation", purpose="evaluator")
    snapshot = catalog.snapshot(
        (*actor_ids, *reviewer_ids),
        responsibility="understand-world",
        task_scope="research-evaluation",
    )
    assert {d.skill_id for d in snapshot.definitions} == set(reviewer_ids)
    assert all(d.instructions != AI_ML_RESEARCH.instructions for d in snapshot.definitions)
    assert all("Independently" in d.instructions for d in snapshot.definitions)
    with pytest.raises(ValueError, match="not authorized"):
        validate_selection(snapshot, (AI_ML_RESEARCH.reference,))
    for update in (
        {"instruction_purpose": "evaluator"},
        {"task_scope": ["research-evaluation"]},
        {"instruction_purpose": None},
    ):
        with pytest.raises(ValidationError):
            TrustedSpecialization.model_validate({**AI_ML_RESEARCH.model_dump(), **update})


def test_research_only_coverage_and_empty_other_scope_are_normal_generic():
    catalog = SpecializationCatalog()
    catalog.register(
        AI_ML_RESEARCH,
        SkillApproval(
            reference=AI_ML_RESEARCH.reference,
            approved_by="scripted-test",
            independent_evaluation_refs=("scripted-control-only",),
        ),
    )
    catalog.activate(AI_ML_RESEARCH.reference)
    empty = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,), responsibility="understand-need", task_scope="intent-formation"
    )
    assert empty.definitions == ()
    assert catalog.revalidate(empty, ()) == ()
    assert selection_guidance(empty, ()) == ""
    assert (
        catalog.registered_skill_ids(
            responsibility="understand-need", task_scope="intent-formation"
        )
        == ()
    )
    generic = catalog.snapshot((), responsibility="understand-world", task_scope="investigation")
    assert generic.definitions == ()
    assert selection_guidance(generic, ()) == ""


def test_new_registration_activation_and_rollout_do_not_need_consumer_routing_change():
    catalog = SpecializationCatalog()
    args = {"responsibility": "understand-need", "task_scope": "intent-formation"}
    assert catalog.registered_skill_ids(**args) == ()
    item = TrustedSpecialization.model_validate(
        {
            **AI_ML_RESEARCH.model_dump(),
            "domain_id": "astronomy",
            "skill_id": "astronomy-intent",
            "responsibility": args["responsibility"],
            "task_scope": [args["task_scope"]],
            "compatible_with": [],
            "applicability": "Astronomy need formation under the admitted intent role.",
            "instructions": "Preserve observation target and dates; ask only material questions.",
        }
    )
    approved = SkillApproval(
        reference=item.reference,
        approved_by="scripted-platform",
        independent_evaluation_refs=("scripted-controls-not-model-evidence",),
    )
    catalog.register(item, approved)
    # Registry discovery metadata grants no activation or authorization.
    assert catalog.registered_skill_ids(**args) == (item.skill_id,)
    assert catalog.snapshot((item.skill_id,), **args).definitions == ()
    catalog.activate(item.reference)
    old = catalog.snapshot((item.skill_id,), **args)
    assert old.definitions == (item,)
    assert catalog.snapshot((), **args).definitions == ()
    replacement = TrustedSpecialization.model_validate({**item.model_dump(), "version": "v0.4"})
    catalog.register(
        replacement,
        SkillApproval.model_validate(
            {**approved.model_dump(), "reference": replacement.reference.model_dump()}
        ),
    )
    catalog.activate(replacement.reference)
    assert catalog.snapshot((item.skill_id,), **args).definitions == (replacement,)
    assert catalog.revalidate(old, (item.reference,)) == (item,)
    unknown = SkillRef(skill_id="unknown-domain", version="v0.3", digest="0" * 64)
    with pytest.raises(ValueError, match="not authorized"):
        validate_selection(old, (unknown,))
    catalog.deactivate(item.skill_id)
    with pytest.raises(ValueError, match="disabled"):
        catalog.revalidate(old, (item.reference,))


def test_legacy_definitions_approvals_and_v02_pins_remain_exact():
    catalog = domain_skill_catalog()
    catalog.rollback(LEGACY_AI_ML_RESEARCH.reference)
    snapshot = catalog.snapshot(
        ("ai-ml-research",), responsibility="understand-world", task_scope="investigation"
    )
    old = SkillCatalogSnapshot.model_validate(
        {**snapshot.model_dump(), "catalog_version": "specialization-catalog-v0.2"}
    )
    old_json = old.model_dump_json()
    assert "instruction_purpose" not in LEGACY_AI_ML_RESEARCH.model_dump()
    for definition in (LEGACY_AI_ML_RESEARCH, LEGACY_CRICKET_NEWS):
        # Recompute the exact legacy canonical payload without the optional metadata.

        payload = json.dumps(
            definition.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
        )
        assert definition.reference.digest == hashlib.sha256(payload.encode()).hexdigest()
    catalog.activate(AI_ML_RESEARCH.reference)
    assert catalog.revalidate(old, (LEGACY_AI_ML_RESEARCH.reference,)) == (LEGACY_AI_ML_RESEARCH,)
    assert catalog.eligible_snapshot(old).catalog_version == "specialization-catalog-v0.2"
    assert old.model_dump_json() == old_json
    assert old.approvals[0].approved_by.endswith("specialization-v0.2")


def test_large_registry_remains_bounded_per_consumer_and_durable(tmp_path: Path):
    path = tmp_path / "controls.json"
    catalog = domain_skill_catalog(path, initialize_controls=True)
    controls = json.loads(path.read_text())
    assert len(controls["active"]) == 34
    assert controls["schema_version"] == "specialization-controls-v0.2"
    ids = catalog.registered_skill_ids(
        responsibility="decide-what-matters", task_scope="attention", purpose="actor"
    )
    snapshot = catalog.snapshot(ids, responsibility="decide-what-matters", task_scope="attention")
    assert len(snapshot.definitions) == 2
    catalog.deactivate(ids[0])
    restarted = domain_skill_catalog(path)
    assert len(restarted.eligible_snapshot(snapshot).definitions) == 1
    with pytest.raises(ValueError):
        restarted.revalidate(snapshot, (snapshot.definitions[0].reference,))
    path.write_text("corrupt")
    with pytest.raises(ValueError, match="state unavailable or invalid"):
        restarted.snapshot((), responsibility="understand-need", task_scope="intent-formation")
