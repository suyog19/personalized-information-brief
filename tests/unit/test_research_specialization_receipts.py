"""Publication receipt corruption controls, complementary to PostgreSQL/Dapr journeys."""

import copy

import pytest

from pib.adapters.postgres.research_execution import (
    validate_generic_research_skill_context,
    validate_platform_skill_receipt,
)
from pib.core.errors import PortError
from pib.runtime.policy import fingerprint
from pib.runtime.records import RuntimeOperationRecord
from pib.specialization.domains import AI_ML_RESEARCH, domain_skill_catalog


def selection_operation(*, selected=True):
    catalog = domain_skill_catalog()
    snapshot = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,),
        responsibility="understand-world",
        task_scope="investigation",
    )
    return RuntimeOperationRecord(
        agent_run_id="runtime:owned",
        operation_ref="selection:owned",
        kind="MODEL",
        status="SUCCEEDED",
        request_fingerprint="a" * 64,
        result={
            "output": {
                "references": [AI_ML_RESEARCH.reference.model_dump(mode="json")]
                if selected
                else [],
                "rationale": "Scripted selection receipt control, not a semantic judgment.",
            }
        },
        attribution={
            "specialization": {
                "phase": "selection",
                "evaluator": False,
                "catalog": snapshot.model_dump(mode="json"),
                "granted_skill_ids": [AI_ML_RESEARCH.skill_id],
            }
        },
    )


@pytest.mark.parametrize("selected", [False, True])
def test_publication_receipt_preserves_exact_selection_or_valid_generic_choice(selected):
    operation = selection_operation(selected=selected)
    snapshot, refs = validate_platform_skill_receipt(operation, "runtime:owned")
    assert snapshot.definitions == (AI_ML_RESEARCH,)
    assert refs == ((AI_ML_RESEARCH.reference,) if selected else ())


@pytest.mark.parametrize(
    "change",
    ["owner", "kind", "unresolved", "missing", "phase", "grants", "role", "reference", "snapshot"],
)
def test_publication_rejects_foreign_ambiguous_or_unauthorized_skill_receipts(change):
    data = copy.deepcopy(selection_operation().model_dump(mode="json"))
    metadata = data["attribution"]["specialization"]
    if change == "owner":
        data["agent_run_id"] = "runtime:foreign"
    elif change == "kind":
        data["kind"] = "TOOL"
    elif change == "unresolved":
        data["status"] = "STARTED"
    elif change == "missing":
        data["result"] = None
    elif change == "phase":
        metadata["phase"] = "application"
    elif change == "grants":
        metadata["granted_skill_ids"] = []
    elif change == "role":
        metadata["evaluator"] = True
    elif change == "reference":
        data["result"]["output"]["references"][0]["digest"] = "0" * 64
    else:
        metadata["catalog"]["task_scope"] = "intent-formation"
    with pytest.raises((PortError, ValueError)):
        validate_platform_skill_receipt(
            RuntimeOperationRecord.model_validate(data), "runtime:owned"
        )


@pytest.mark.parametrize(
    "case",
    [
        "absent",
        "empty",
        "phantom",
        "nonempty",
        "selected",
        "changed",
        "empty_missing",
        "nonempty_missing",
    ],
)
def test_no_selector_is_only_valid_for_absent_or_exact_empty_admitted_coverage(case):
    catalog = domain_skill_catalog()
    catalog.deactivate(AI_ML_RESEARCH.skill_id)
    empty = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,),
        responsibility="understand-world",
        task_scope="investigation",
    )
    pinned = empty
    refs = ()
    claimed = fingerprint(empty.model_dump(mode="json"))
    if case == "absent":
        pinned, claimed = None, None
    elif case == "phantom":
        pinned = None
    elif case in {"nonempty", "nonempty_missing"}:
        catalog.activate(AI_ML_RESEARCH.reference)
        pinned = catalog.snapshot(
            (AI_ML_RESEARCH.skill_id,),
            responsibility="understand-world",
            task_scope="investigation",
        )
        claimed = fingerprint(pinned.model_dump(mode="json"))
        if case == "nonempty_missing":
            claimed = None
    elif case == "empty_missing":
        claimed = None
    elif case == "selected":
        refs = (AI_ML_RESEARCH.reference,)
    elif case == "changed":
        claimed = "0" * 64
    if case in {"absent", "empty"}:
        validate_generic_research_skill_context(pinned, refs, claimed)
    else:
        with pytest.raises(PortError, match="RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH"):
            validate_generic_research_skill_context(pinned, refs, claimed)


@pytest.mark.parametrize("fault", [None, "role", "fingerprint", "prior-selected"])
def test_empty_eligibility_receipt_preserves_normal_generic_without_erasing_prior_selection(fault):
    catalog = domain_skill_catalog()
    pinned = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,),
        responsibility="understand-world",
        task_scope="investigation",
    )
    catalog.deactivate(AI_ML_RESEARCH.skill_id)
    empty = catalog.eligible_snapshot(pinned)
    assert pinned.definitions and not empty.definitions
    claimed = fingerprint(empty.model_dump(mode="json"))
    refs = ()
    if fault == "role":
        empty = empty.model_copy(update={"task_scope": "planning"})
        claimed = fingerprint(empty.model_dump(mode="json"))
    elif fault == "fingerprint":
        claimed = "0" * 64
    elif fault == "prior-selected":
        refs = (AI_ML_RESEARCH.reference,)
    if fault is None:
        validate_generic_research_skill_context(pinned, refs, claimed, empty)
    else:
        with pytest.raises(PortError, match="RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH"):
            validate_generic_research_skill_context(pinned, refs, claimed, empty)
