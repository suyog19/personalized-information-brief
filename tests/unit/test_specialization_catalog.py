"""Shared specialization contracts with hypothetical consumers, no app integrations."""

import ast
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from pib.specialization import (
    SkillApproval,
    SkillCatalogSnapshot,
    SpecializationCatalog,
    TrustedSpecialization,
    validate_selection,
)


def definition(skill_id: str, responsibility: str, task: str, status: str = "approved"):
    return TrustedSpecialization.model_validate(
        {
            "domain_id": "cricket",
            "skill_id": skill_id,
            "version": "v0.2",
            "responsibility": responsibility,
            "task_scope": [task],
            "governance_status": status,
            "applicability": "Trusted cricket guidance for this exact responsibility and task.",
            "instructions": "Inspect admitted context and preserve uncertainty in this task.",
            "provenance_ref": "scripted-shared-contract:not-a-real-consumer-integration",
        }
    )


def register(catalog, item):
    catalog.register(
        item,
        SkillApproval(
            reference=item.reference,
            approved_by="scripted-platform-review",
            independent_evaluation_refs=("scripted-shared-control-only",),
        ),
    )


def test_one_domain_multiple_responsibility_skills_without_fixed_agent_architecture():
    catalog = SpecializationCatalog()
    need = definition("cricket-need", "understand-need", "clarification")
    attention = definition("cricket-attention", "decide-what-matters", "selection")
    research = definition("cricket-investigate", "understand-world", "investigation")
    for item in (need, attention, research):
        register(catalog, item)
        catalog.activate(item.reference)
    grants = tuple(item.skill_id for item in (need, attention, research))
    for item in (need, attention, research):
        snapshot = catalog.snapshot(
            grants, responsibility=item.responsibility, task_scope=item.task_scope[0]
        )
        assert snapshot.definitions == (item,)
        assert validate_selection(snapshot, (item.reference,)) == (item,)
        wrong = attention if item != attention else need
        with pytest.raises(ValueError, match="not authorized"):
            validate_selection(snapshot, (wrong.reference,))
        assert snapshot.catalog_entries()[0]["domain_id"] == "cricket"
    # A consumer must explicitly identify its admitted responsibility/task.
    with pytest.raises(TypeError):
        catalog.snapshot(grants)


def test_scope_validation_rejects_wrong_task_responsibility_or_governance():
    item = definition("cricket-need", "understand-need", "clarification")
    catalog = SpecializationCatalog()
    register(catalog, item)
    catalog.activate(item.reference)
    original = catalog.snapshot(
        (item.skill_id,), responsibility="understand-need", task_scope="clarification"
    )
    assert (
        catalog.snapshot(
            (item.skill_id,), responsibility="understand-need", task_scope="selection"
        ).definitions
        == ()
    )
    for update in (
        {"responsibility": "decide-what-matters"},
        {"task_scope": "selection"},
        {"catalog_version": "research-specializations-v0.1"},
    ):
        with pytest.raises(ValidationError):
            SkillCatalogSnapshot.model_validate({**original.model_dump(), **update})
    for status in ("draft", "retired"):
        unapproved = definition("cricket-" + status, "understand-need", "clarification", status)
        register(catalog, unapproved)
        with pytest.raises(ValueError, match="only approved"):
            catalog.activate(unapproved.reference)
        assert (
            catalog.snapshot(
                (unapproved.skill_id,), responsibility="understand-need", task_scope="clarification"
            ).definitions
            == ()
        )
        with pytest.raises(ValidationError, match="not approved"):
            SkillCatalogSnapshot.model_validate(
                {
                    **original.model_dump(),
                    "definitions": [unapproved.model_dump()],
                    "approvals": [
                        {
                            "reference": unapproved.reference.model_dump(),
                            "approved_by": "scripted",
                            "independent_evaluation_refs": ["scripted"],
                        }
                    ],
                }
            )


def test_scope_and_governance_are_digest_bound_and_legacy_controls_fail_closed(tmp_path):
    item = definition("cricket-need", "understand-need", "clarification")
    for update in (
        {"domain_id": "ai-ml"},
        {"responsibility": "plan-fulfilment"},
        {"task_scope": ["selection"]},
        {"governance_status": "draft"},
    ):
        changed = TrustedSpecialization.model_validate({**item.model_dump(), **update})
        assert changed.reference.digest != item.reference.digest
    with pytest.raises(ValidationError):
        TrustedSpecialization.model_validate(
            {**item.model_dump(), "task_scope": ["selection", "selection"]}
        )
    path = tmp_path / "controls.json"
    path.write_text(json.dumps({"schema_version": "research-skill-controls-v0.1"}))
    catalog = SpecializationCatalog()
    register(catalog, item)
    with pytest.raises(ValueError, match="state unavailable or invalid"):
        catalog.configure_control_path(path)


def test_shared_core_has_no_research_or_agent_implementation_dependency():
    path = Path(__file__).parents[2] / "src/pib/specialization/catalog.py"
    imports = [
        node.module
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.ImportFrom)
    ]
    assert not any(module and "pib.agents" in module for module in imports)
