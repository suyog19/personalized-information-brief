"""Mutation-based checks for the read-only registry's evidence and authority fences."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import pytest

from scripts.quality.traceability import ROOT, local_path, markdown, validate, workbook_rows


@pytest.fixture
def registry_copy(tmp_path: Path) -> Path:
    # Copy only declared inputs, never corpora, live data or shared test infrastructure.
    registry = json.loads((ROOT / "docs/quality/registry-v0.1.json").read_text())
    paths = {registry["workbook"]["path"], "scripts/quality/traceability.py"}
    for group in ("mappings", "reviews", "evidence"):
        paths.update(item["path"] for item in registry[group])
    paths.update(ref["path"] for b in registry["behaviors"] for ref in b["sources"])
    paths.update(
        str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "docs/quality").rglob("*.json")
    )
    for relative in paths:
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, dest)
    return tmp_path


def load(root: Path, name: str = "registry") -> dict[str, Any]:
    return cast(dict[str, Any], json.loads((root / f"docs/quality/{name}-v0.1.json").read_text()))


def save(root: Path, data: dict[str, Any], name: str = "registry") -> None:
    (root / f"docs/quality/{name}-v0.1.json").write_text(json.dumps(data), encoding="utf-8")


def test_baseline_denominators_and_read_only_repeatability(registry_copy: Path) -> None:
    before = {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in registry_copy.rglob("*")
        if p.is_file()
    }
    first = validate(registry_copy)
    assert first == validate(registry_copy)
    assert first["valid"] and not first["errors"]
    assert first["metrics"]["functional_denominator"] == 78
    assert first["metrics"]["definition_states"] == {"DEFINED": 3, "TO_DEFINE": 75}
    assert first["metrics"]["mapped_behaviors"] == 9
    assert first["metrics"]["mappings"] == 37
    assert first["metrics"]["scenario_mappings"] == 14
    assert first["metrics"]["component_only_mappings"] == 23
    assert first["metrics"]["current_registry_passes"] == 0
    assert first["metrics"]["nfr_denominator"] == 11
    assert all(s["static_exists"] for s in first["selectors"])
    assert all(s["collection"] == "UNVERIFIED" for s in first["selectors"])
    assert "78/78" in markdown(first)
    assert before == {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in registry_copy.rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize(
    "mutation,expected",
    [
        ("missing_capability", "unaccounted workbook capability"),
        ("duplicate", "duplicate behavior"),
        ("stale_row", "stale workbook row"),
        ("unknown_parent", "orphan reference"),
        ("unknown_scenario", "orphan reference"),
        ("unknown_review", "unknown capability review"),
        ("unknown_evidence", "orphan reference"),
        ("undefined", "behavior attached to undefined"),
        ("exclusion", "unreviewed exclusion"),
        ("empty_definition", "DEFINED capability has no behavior"),
        ("missing_selector", "missing selector"),
        ("missing_file", "missing file"),
        ("stale_file", "stale file digest"),
        ("wrong_mapping", "mapping behavior/scenario mismatch"),
        ("unsubstantiated_judgment", "assessment requires retained evidence"),
        ("invented_pass", "schema"),
        ("invented_acceptance", "schema"),
        ("extra_field", "schema"),
    ],
)
def test_invalid_claims_are_rejected(registry_copy: Path, mutation: str, expected: str) -> None:
    r = load(registry_copy)
    if mutation == "missing_capability":
        r["capabilities"].pop(0)
    elif mutation == "duplicate":
        r["behaviors"].append(r["behaviors"][0])
    elif mutation == "stale_row":
        r["capabilities"][0]["row"] = 999
    elif mutation == "unknown_parent":
        r["behaviors"][0]["parents"] = ["UNKNOWN-01"]
    elif mutation == "unknown_scenario":
        r["mappings"][0]["scenario_ids"] = ["SCN-UNKNOWN-01@v1"]
    elif mutation == "unknown_review":
        r["capabilities"][0]["review_ids"] = ["REV-UNKNOWN"]
    elif mutation == "unknown_evidence":
        r["scenarios"][0]["evidence_ids"] = ["EVD-UNKNOWN"]
    elif mutation == "undefined":
        next(c for c in r["capabilities"] if c["id"] == "RES-05")["state"] = "TO_DEFINE"
    elif mutation == "exclusion":
        r["capabilities"][0]["state"] = "OUT_OF_SCOPE"
    elif mutation == "empty_definition":
        r["capabilities"][0]["state"] = "DEFINED"
    elif mutation == "missing_selector":
        r["mappings"][0]["selector"] = "test_does_not_exist"
    elif mutation == "missing_file":
        r["mappings"][0]["path"] = "tests/unit/absent.py"
    elif mutation == "stale_file":
        (registry_copy / r["evidence"][0]["path"]).write_text("changed historical evidence")
    elif mutation == "wrong_mapping":
        r["mappings"][0]["behavior_ids"] = ["USR-09-B01"]
    elif mutation == "unsubstantiated_judgment":
        r["scenarios"][0]["state"] = "INVALID_EVALUATION"
    elif mutation == "invented_pass":
        r["scenarios"][0]["state"] = "PASS"
    elif mutation == "invented_acceptance":
        r["scenarios"][0]["owner_acceptance"] = "ACCEPTED"
    else:
        r["capabilities"][0]["workbook_status"] = "Complete"
    save(registry_copy, r)
    result = validate(registry_copy)
    assert not result["valid"]
    assert any(expected in error for error in result["errors"]), result["errors"]


def test_workbook_drift_and_unapproved_nfr_targets_fail(registry_copy: Path) -> None:
    r = load(registry_copy)
    r["workbook"]["sha256"] = "0" * 64
    save(registry_copy, r)
    assert any("workbook digest changed" in e for e in validate(registry_copy)["errors"])
    nfr = load(registry_copy, "nfr")
    nfr["requirements"][0]["target_state"] = "APPROVED"
    save(registry_copy, nfr, "nfr")
    assert not validate(registry_copy)["valid"]


def test_gaps_and_orphan_evidence_are_warnings_not_passes(registry_copy: Path) -> None:
    r = load(registry_copy)
    for s in r["scenarios"]:
        s["evidence_ids"] = []
        s["state"] = "GAP"
    r["mappings"] = []
    save(registry_copy, r)
    result = validate(registry_copy)
    assert result["valid"]
    assert result["metrics"]["mapped_behaviors"] == 0
    assert any("orphan historical evidence" in w for w in result["warnings"])
    assert any("verification gap" in w for w in result["warnings"])


def test_many_to_many_links_do_not_inflate_behavior_denominator(registry_copy: Path) -> None:
    r = load(registry_copy)
    r["scenarios"][0]["behavior_ids"].append("RES-05-B02")
    r["mappings"][0]["behavior_ids"].append("RES-05-B02")
    r["mappings"][0]["scenario_ids"].append(r["scenarios"][1]["id"])
    save(registry_copy, r)
    result = validate(registry_copy)
    assert result["valid"]
    assert result["metrics"]["defined_behaviors"] == 20
    assert result["metrics"]["mapped_behaviors"] == 9


def test_unrelated_extra_scenario_edge_cannot_hide_gap(registry_copy: Path) -> None:
    r = load(registry_copy)
    sid = "SCN-RES05-SEMANTIC-03@v1"
    r["mappings"][0]["scenario_ids"].append(sid)
    save(registry_copy, r)
    result = validate(registry_copy)
    assert not result["valid"]
    assert f"mapping behavior/scenario mismatch: MAP-001/{sid}" in result["errors"]
    assert f"scenario without executable mapping: {sid}" in result["warnings"]
    assert result["metrics"]["mapped_behaviors"] == 8
    assert "scenario without executable mapping: SCN-RES05-POSITIVE-01@v1" in result["warnings"]
    assert f"WARNING: scenario without executable mapping: {sid}" in markdown(result)


@pytest.mark.parametrize("fault", ["selector", "digest"])
def test_stale_mapping_does_not_count_as_coverage(registry_copy: Path, fault: str) -> None:
    r = load(registry_copy)
    r["mappings"][0][fault if fault == "selector" else "sha256"] = (
        "test_absent" if fault == "selector" else "0" * 64
    )
    save(registry_copy, r)
    result = validate(registry_copy)
    assert not result["valid"]
    assert result["metrics"]["mapped_behaviors"] == 8
    assert "scenario without executable mapping: SCN-RES05-POSITIVE-01@v1" in result["warnings"]


def test_default_send_is_component_only_not_optional_scenario_coverage(registry_copy: Path) -> None:
    r = load(registry_copy)
    component = next(m for m in r["mappings"] if m["id"] == "MAP-014")
    assert component["coverage_role"] == "COMPONENT_ONLY"
    assert component["capability_ids"] == ["BRF-06"]
    assert not component["scenario_ids"] and not component["behavior_ids"]
    sid = "SCN-BRF06-POSITIVE-01@v1"
    r["mappings"] = [m for m in r["mappings"] if sid not in m["scenario_ids"]]
    save(registry_copy, r)
    result = validate(registry_copy)
    assert result["valid"]
    assert f"scenario without executable mapping: {sid}" in result["warnings"]
    assert result["metrics"]["mapped_behaviors"] == 8
    assert result["metrics"]["component_only_mappings"] == 23
    assert "component-only context, excluded from coverage" in markdown(result)


def test_component_only_cannot_claim_scenario_edges(registry_copy: Path) -> None:
    r = load(registry_copy)
    next(m for m in r["mappings"] if m["id"] == "MAP-014")["scenario_ids"] = [
        "SCN-BRF06-POSITIVE-01@v1"
    ]
    save(registry_copy, r)
    assert not validate(registry_copy)["valid"]


def test_optional_send_mapping_keeps_integration_and_execution_limits(registry_copy: Path) -> None:
    r = load(registry_copy)
    mapping = next(m for m in r["mappings"] if m["id"] == "MAP-015")
    assert mapping["scenario_ids"] == ["SCN-BRF06-POSITIVE-01@v1"]
    assert mapping["level"] == "INTEGRATION" and mapping["kind"] == "DETERMINISTIC"
    report = validate(registry_copy)
    selector = next(s for s in report["selectors"] if s["id"] == mapping["id"])
    assert selector["static_exists"] and selector["counts_for_coverage"]
    assert selector["collection"] == "UNVERIFIED" and selector["execution"] == "NOT_RUN"
    scenario = next(s for s in report["scenario_gaps"] if s["id"] == mapping["scenario_ids"][0])
    assert scenario["state"] == "NOT_RUN"
    assert "No dedicated OPTIONAL SEND unit selector verified" in scenario["gap"]


def test_unknown_review_capability_is_rejected(registry_copy: Path) -> None:
    r = load(registry_copy)
    r["reviews"][0]["capability_ids"].append("UNKNOWN-01")
    save(registry_copy, r)
    result = validate(registry_copy)
    assert not result["valid"]
    assert "orphan reference: REV-PILOT-01 -> UNKNOWN-01" in result["errors"]


@pytest.mark.parametrize(
    "fault", ["unrelated", "wrong_capability", "wrong_scope", "wrong_decision", "none"]
)
def test_exclusion_requires_matching_scoped_decision(registry_copy: Path, fault: str) -> None:
    r = load(registry_copy)
    cap = r["capabilities"][0]
    cap.update(state="OUT_OF_SCOPE", review_ids=["REV-PILOT-01"])
    rev = r["reviews"][0]
    if fault != "unrelated":
        rev.update(
            capability_ids=[cap["id"]],
            scope_kind="CAPABILITY_EXCLUSION",
            decision="EXCLUDE_FROM_SCOPE",
        )
    if fault == "wrong_capability":
        rev["capability_ids"] = ["INT-02"]
    elif fault == "wrong_scope":
        rev["scope_kind"] = "BEHAVIOR_SUBSET"
    elif fault == "wrong_decision":
        rev["decision"] = "CHANGES_REQUIRED"
    elif fault == "none":
        cap["review_ids"] = []
    save(registry_copy, r)
    result = validate(registry_copy)
    assert not result["valid"]
    assert f"unreviewed exclusion: {cap['id']}" in result["errors"]


def test_matching_exclusion_review_is_recordable_without_acceptance(registry_copy: Path) -> None:
    r = load(registry_copy)
    cap = r["capabilities"][0]
    path = "docs/quality/synthetic-exclusion-review.md"
    receipt = registry_copy / path
    receipt.write_text(f"Synthetic fixture reviewer excludes {cap['id']} from this QA scope.\n")
    review = {
        **r["reviews"][0],
        "id": "REV-EXCLUSION-01",
        "path": path,
        "sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
        "author": "Synthetic human reviewer",
        "method": "DOMAIN_REVIEW",
        "independence": "INDEPENDENT",
        "capability_ids": [cap["id"]],
        "scope_kind": "CAPABILITY_EXCLUSION",
        "decision": "EXCLUDE_FROM_SCOPE",
        "reviewed_scope": f"Synthetic QA inventory exclusion for {cap['id']}; not acceptance.",
    }
    r["reviews"].append(review)
    cap.update(state="OUT_OF_SCOPE", review_ids=[review["id"]])
    save(registry_copy, r)
    result = validate(registry_copy)
    assert result["valid"], result["errors"]
    assert result["metrics"]["functional_denominator"] == 78
    assert result["metrics"]["accounted"] == 78
    assert result["metrics"]["current_registry_passes"] == 0


def test_negative_semantic_longitudinal_dimensions_can_coexist(registry_copy: Path) -> None:
    r = load(registry_copy)
    r["scenarios"][0].update(orientation="NEGATIVE", dimensions=["SEMANTIC", "LONGITUDINAL"])
    save(registry_copy, r)
    result = validate(registry_copy)
    assert result["valid"], result["errors"]
    assert result["scenario_gaps"][0]["orientation"] == "NEGATIVE"
    assert result["scenario_gaps"][0]["dimensions"] == ["SEMANTIC", "LONGITUDINAL"]


@pytest.mark.parametrize(
    "path", ["../outside", "C:/private", "/absolute", "docs/../../private", "docs\\private"]
)
def test_paths_cannot_escape_checkout(tmp_path: Path, path: str) -> None:
    with pytest.raises(ValueError):
        local_path(tmp_path, path)


def test_declared_test_module_is_parsed_without_execution(registry_copy: Path) -> None:
    r = load(registry_copy)
    path = r["mappings"][0]["path"]
    file = registry_copy / path
    file.write_text(
        "raise RuntimeError('must never import')\n" + file.read_text(), encoding="utf-8"
    )
    new_hash = hashlib.sha256(file.read_bytes()).hexdigest()
    for m in r["mappings"]:
        if m["path"] == path:
            m["sha256"] = new_hash
    save(registry_copy, r)
    assert validate(registry_copy)["valid"]


def test_authoritative_workbook_statuses_are_derived() -> None:
    rows = workbook_rows(ROOT / "docs/product/pii-functional-capability-baseline.xlsx")
    assert len(rows) == 78
    assert {r["id"]: r["status"] for r in rows if r["id"] in {"RES-05", "BRF-06", "USR-09"}} == {
        "RES-05": "Complete",
        "BRF-06": "Partial",
        "USR-09": "Partial",
    }


def test_derived_reports_match_authoritative_inputs() -> None:
    report = validate()
    saved = json.loads((ROOT / "docs/quality/reports/coverage-v0.1.json").read_text())
    assert saved == report
    saved_md = (ROOT / "docs/quality/reports/coverage-v0.1.md").read_text(encoding="utf-8")
    assert saved_md == markdown(report)


def test_cli_returns_nonzero_for_corrupt_workbook(registry_copy: Path) -> None:
    r = load(registry_copy)
    (registry_copy / r["workbook"]["path"]).write_bytes(b"invalid zip")
    result = subprocess.run(
        [sys.executable, str(registry_copy / "scripts/quality/traceability.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert not json.loads(result.stdout)["valid"]
    assert "invalid input" in result.stdout
