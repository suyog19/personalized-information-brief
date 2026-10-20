"""Integrity checks for the lightweight TC companion to the existing QE registry."""

from __future__ import annotations

import json

import pytest

from scripts.quality.execution import encoded, sha
from scripts.quality.traceability import ROOT, digest, validate

QUALITY = ROOT / "docs/quality"


@pytest.mark.parametrize("number", range(1, 25), ids=lambda n: f"TC-RES05-{n:03d}")
def test_case_identity_and_component_links(number: int) -> None:
    cases = json.loads((QUALITY / "res05-checkpoint1-cases.json").read_text(encoding="utf-8"))
    registry = json.loads((QUALITY / "registry-v0.1.json").read_text(encoding="utf-8"))
    record = cases["cases"][number - 1]
    assert record["id"] == f"TC-RES05-{number:03d}"
    assert record["behavior_id"] == f"RES-05-B{(number + 1) // 2:02d}"
    assert record["approved_description"] and record["limitation"]
    assert record["classification"] in {
        "EXISTING",
        "EXTEND",
        "NEW_DETERMINISTIC",
        "SEMANTIC_PENDING",
    }
    assert record["adequacy"] in {"GAP", "DETERMINISTIC_GUARD_ONLY"}
    if "SEMANTIC" in record["verification_dimensions"]:
        assert record["semantic_execution"] == "NOT_RUN"
        assert record["adequacy"] == "GAP"
    if "INTEGRATION" in record["verification_dimensions"]:
        assert record["integration_execution"] == "NOT_RUN"
    mappings = {m["id"]: m for m in registry["mappings"]}
    assert len(record["implementation_selectors"]) == len(record["mapping_ids"])
    for mid, node in zip(record["mapping_ids"], record["implementation_selectors"], strict=True):
        assert node.split("[", 1)[0] == mappings[mid]["path"] + "::" + mappings[mid]["selector"]
    for mid in record["mapping_ids"]:
        mapping = mappings[mid]
        assert digest(ROOT / mapping["path"]) == mapping["sha256"]
        if mapping["coverage_role"] == "SCENARIO_CONTRIBUTION":
            behaviors = {b["id"]: b for b in registry["behaviors"]}
            # Cross-behavior reuse contributes only its declared assertion scope.
            assert all("RES-05" in behaviors[bid]["parents"] for bid in mapping["behavior_ids"])
        else:
            assert mapping["capability_ids"] == ["RES-05"]
            assert not mapping["behavior_ids"] and not mapping["scenario_ids"]
    # This test verifies attribution integrity only, never the functional TC outcome.


def test_owner_approval_and_semantic_gaps_are_not_promoted() -> None:
    cases = json.loads((QUALITY / "res05-checkpoint1-cases.json").read_text(encoding="utf-8"))
    registry = json.loads((QUALITY / "registry-v0.1.json").read_text(encoding="utf-8"))
    assert len(cases["cases"]) == 24
    assert cases["capability_status"] == "Partial"
    assert cases["independent_review"] == cases["functional_acceptance"] == "NOT_RECORDED"
    assert digest(ROOT / cases["specification"]) == cases["specification_sha256"]
    review = next(r for r in registry["reviews"] if r["id"] == "REV-RES05-OWNER-SPEC-01")
    assert review["independence"] == "NOT_INDEPENDENT"
    assert review["method"] == "OWNER_FUNCTIONAL_SPECIFICATION_APPROVAL_RECORDED"
    assert "no independent engineering review" in review["reviewed_scope"]
    report = validate()
    assert report["valid"], report["errors"]
    assert report["metrics"]["current_registry_passes"] == 0
    scenarios = [s for s in registry["scenarios"] if s["id"].startswith("SCN-RES05-FOUNDATION-")]
    assert len(scenarios) == 8
    assert all(s["state"] == "GAP" and not s["evidence_ids"] for s in scenarios)


def test_normalized_execution_keeps_current_mapping_attribution() -> None:
    # Re-importing raw receipts is a separate check; this is summary integrity only.
    execution = json.loads(
        (QUALITY / "reports/res05-checkpoint1-execution.json").read_text(encoding="utf-8")
    )
    registry_path = QUALITY / "registry-v0.1.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    mappings = {m["id"]: m for m in registry["mappings"]}
    # This immutable Checkpoint 1 receipt remains attributed to its recorded source,
    # even when subsequent functional implementation changes current registry hashes.
    recorded_version = execution["run"]["registry_sha256"]
    assert len(recorded_version) == 64
    assert execution["run"]["source"]["dirty"] is True
    for result in execution["results"]:
        mapping = mappings[result["mapping_id"]]
        assert result["mapping_version"] == recorded_version
        if recorded_version == digest(registry_path):
            assert result["mapping_sha256"] == sha(encoded(mapping))
        assert mapping["sha256"] == digest(ROOT / mapping["path"])
        assert result["nodeid"].split("[", 1)[0] == mapping["path"] + "::" + mapping["selector"]
        if mapping["coverage_role"] == "COMPONENT_ONLY":
            assert result["contributes"] is False
