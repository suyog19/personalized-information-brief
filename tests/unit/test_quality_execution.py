"""Synthetic importer contracts; these are not underlying capability evidence."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import pytest

from scripts.quality import execution as ex
from scripts.quality.capability_report import build, render
from scripts.quality.traceability import ROOT, digest

REVISION = "a" * 40
NODE = "tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome"


@pytest.fixture
def bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    frozen = {
        "revision": REVISION,
        "dirty": True,
        "status_sha256": "b" * 64,
        "patch_sha256": "c" * 64,
        "files": {"src/example.py": "d" * 64},
    }
    frozen["context_sha256"] = ex.sha(ex.encoded(frozen["files"]))
    monkeypatch.setattr(ex, "source", lambda root: copy.deepcopy(frozen))
    (tmp_path / "pytest.log").write_text("Synthetic importer fixture only\n")
    data = {
        "version": ex.VERSION,
        "run_id": "1" * 32,
        "started_at": "2026-01-01T10:00:00+00:00",
        "finished_at": "2026-01-01T10:00:01+00:00",
        "source": frozen,
        "source_stable": True,
        "registry_sha256": digest(ROOT / ex.REGISTRY),
        "mapping_ids": ["MAP-001"],
        "command": ["python", "-m", "pytest"],
        "environment": {
            "name": "LOCAL_SYNTHETIC_UNIT",
            "python": "3.11.9",
            "platform": "synthetic",
            "packages": {n: "1" for n in ("pytest", "pydantic", "jsonschema")},
        },
        "profile": "TARGETED_DETERMINISTIC_UNIT",
        "exit_code": 0,
        "artifacts": {},
    }
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(data))
    write_cases(path, [(NODE, "PASS")])
    return path


def write_cases(path: Path, cases: list[tuple[str, str]]) -> None:
    p = json.loads(path.read_text())
    outcomes = [o for _, o in cases]
    p["exit_code"] = int(any(o in {"FAIL", "ERROR"} for o in outcomes))
    tree = ET.Element("testsuites")
    suite = ET.SubElement(
        tree,
        "testsuite",
        tests=str(len(cases)),
        failures=str(outcomes.count("FAIL")),
        errors=str(outcomes.count("ERROR")),
        skipped=str(outcomes.count("SKIP")),
    )
    phases = []
    for node, outcome in cases:
        case = ET.SubElement(suite, "testcase", name=node.split("::")[-1], time="0.123")
        props = ET.SubElement(case, "properties")
        ET.SubElement(props, "property", name="qe_nodeid", value=node)
        if outcome != "PASS":
            ET.SubElement(case, {"FAIL": "failure", "SKIP": "skipped", "ERROR": "error"}[outcome])
        phases.extend(
            [
                {"nodeid": node, "when": "setup", "outcome": "passed"},
                {
                    "nodeid": node,
                    "when": "call",
                    "outcome": "failed"
                    if outcome == "FAIL"
                    else "skipped"
                    if outcome == "SKIP"
                    else "passed",
                },
                {
                    "nodeid": node,
                    "when": "teardown",
                    "outcome": "failed" if outcome == "ERROR" else "passed",
                },
            ]
        )
    ET.ElementTree(tree).write(path.parent / "junit.xml")
    (path.parent / "phases.json").write_text(
        json.dumps(
            {"collected": [n for n, _ in cases], "phases": phases, "exit_code": p["exit_code"]}
        )
    )
    p["artifacts"] = {
        n: digest(path.parent / n) for n in ("junit.xml", "phases.json", "pytest.log")
    }
    path.write_text(json.dumps(p))


def mutate(path: Path, change: Any) -> None:
    p = json.loads(path.read_text())
    change(p)
    path.write_text(json.dumps(p))


@pytest.mark.parametrize("outcome", ["PASS", "FAIL", "SKIP", "ERROR"])
def test_actual_outcome_preserved(bundle: Path, outcome: str) -> None:
    write_cases(bundle, [(NODE, outcome)])
    result = ex.import_run(ROOT, bundle, REVISION)
    assert result["eligible"], result["errors"]
    assert result["results"][0]["outcome"] == outcome
    assert result["results"][0]["contributes"]
    report = build(ROOT, [result])
    assert report["outcomes"] == {outcome: 1}
    assert {c["id"]: c["status"] for c in report["capabilities"]} == {
        "RES-05": "Complete",
        "BRF-06": "Partial",
        "USR-09": "Partial",
    }
    assert "**" + outcome + "**" in render(report, "RES-05")
    assert report["functional_denominator"] == 78 and report["scenario_denominator"] == 20
    missing = report["capabilities"][0]["mappings"][1]
    assert missing["execution"] == "NOT_RUN" and not missing["latest_cases"]


def test_parameter_cases_retain_individual_identity(bundle: Path) -> None:
    write_cases(bundle, [(NODE + "[PARTIAL]", "PASS"), (NODE + "[INCONCLUSIVE]", "FAIL")])
    result = ex.import_run(ROOT, bundle, REVISION)
    assert result["eligible"], result["errors"]
    assert [x["nodeid"] for x in result["results"]] == [NODE + "[PARTIAL]", NODE + "[INCONCLUSIVE]"]
    assert [x["outcome"] for x in result["results"]] == ["PASS", "FAIL"]


def test_unmapped_and_component_only_never_create_scenario_coverage(bundle: Path) -> None:
    component = (
        "tests/unit/test_attention.py::test_holistic_two_calls_and_input_identity_minimization"
    )
    mutate(bundle, lambda p: p.update(mapping_ids=["MAP-014"]))
    write_cases(bundle, [(component, "PASS"), ("tests/unit/unknown.py::test_unmapped", "PASS")])
    result = ex.import_run(ROOT, bundle, REVISION)
    assert result["eligible"], result["errors"]
    assert all(not x["contributes"] and not x["scenario_ids"] for x in result["results"])
    assert result["results"][1]["mapping_id"] is None
    assert all(
        m["execution"] == "NOT_RUN"
        for c in build(ROOT, [result])["capabilities"]
        for m in c["mappings"]
        if m["coverage_role"] == "SCENARIO_CONTRIBUTION"
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("registry_sha256", "f" * 64),
        ("source_stable", False),
        ("run_id", "bad"),
        ("environment", {}),
        ("profile", "SEMANTIC"),
        ("source", {}),
        ("started_at", "2026-01-01T10:00:00"),
        ("finished_at", "2025-01-01T10:00:00+00:00"),
        ("finished_at", "2099-01-01T10:00:00+00:00"),
        ("mapping_ids", ["UNKNOWN"]),
        ("mapping_ids", ["MAP-001", "MAP-001"]),
        ("exit_code", 2),
        ("command", []),
    ],
)
def test_invalid_provenance_quarantined(bundle: Path, field: str, value: Any) -> None:
    mutate(bundle, lambda p: p.update({field: value}))
    result = ex.import_run(ROOT, bundle, REVISION)
    assert not result["eligible"] and result["errors"] and not result["results"]
    report = build(ROOT, [result])
    assert report["outcomes"] == {}
    assert all(m["execution"] == "NOT_RUN" for c in report["capabilities"] for m in c["mappings"])


@pytest.mark.parametrize(
    "key,value",
    [
        ("revision", "e" * 40),
        ("patch_sha256", "bad"),
        ("files", {"src/example.py": "e" * 64}),
        ("context_sha256", "e" * 64),
    ],
)
def test_incompatible_revision_or_patch(bundle: Path, key: str, value: Any) -> None:
    mutate(bundle, lambda p: p["source"].update({key: value}))
    assert not ex.import_run(ROOT, bundle, REVISION)["eligible"]


@pytest.mark.parametrize(
    "defect",
    [
        "malformed",
        "duplicate",
        "missing_node",
        "wrong_total",
        "nan_duration",
        "negative_duration",
        "truncated",
        "missing_call",
        "bad_phase",
        "bad_digest",
        "dtd",
    ],
)
def test_invalid_junit_or_phase_receipt(bundle: Path, defect: str) -> None:
    xml = bundle.parent / "junit.xml"
    if defect == "duplicate":
        write_cases(bundle, [(NODE, "PASS"), (NODE, "PASS")])
    elif defect == "malformed":
        xml.write_text("<broken")
    elif defect == "dtd":
        xml.write_text("<!DOCTYPE x><testsuites/>")
    elif defect == "bad_digest":
        xml.write_text(xml.read_text() + " ")
    elif defect in {"truncated", "missing_call", "bad_phase"}:
        file = bundle.parent / "phases.json"
        phases = json.loads(file.read_text())
        if defect == "truncated":
            phases["collected"].append(NODE + "[missing]")
        elif defect == "missing_call":
            phases["phases"] = [x for x in phases["phases"] if x["when"] != "call"]
        else:
            phases["phases"][0]["outcome"] = "invented"
        file.write_text(json.dumps(phases))
    else:
        tree = ET.parse(xml)
        if defect == "missing_node":
            element = tree.find(".//property")
            assert element is not None
            element.set("name", "something_else")
        elif defect == "wrong_total":
            element = tree.find(".//testsuite")
            assert element is not None
            element.set("tests", "99")
        else:
            element = tree.find(".//testcase")
            assert element is not None
            element.set("time", "nan" if defect == "nan_duration" else "-1")
        tree.write(xml)
    if defect != "bad_digest":
        mutate(
            bundle,
            lambda p: p.update(
                artifacts={
                    n: digest(bundle.parent / n) for n in ("junit.xml", "phases.json", "pytest.log")
                }
            ),
        )
    assert not ex.import_run(ROOT, bundle, REVISION)["eligible"]


def test_repeated_runs_preserve_failure_and_duplicate_ids_rejected(bundle: Path) -> None:
    write_cases(bundle, [(NODE, "FAIL")])
    failed = ex.import_run(ROOT, bundle, REVISION)
    write_cases(bundle, [(NODE, "PASS")])
    mutate(
        bundle,
        lambda p: p.update(
            run_id="2" * 32,
            started_at="2026-01-02T10:00:00+00:00",
            finished_at="2026-01-02T10:00:01+00:00",
        ),
    )
    passed = ex.import_run(ROOT, bundle, REVISION)
    report = build(ROOT, [failed, passed])
    m = report["capabilities"][0]["mappings"][0]
    assert [x["outcome"] for x in m["attempts"]] == ["FAIL", "PASS"]
    assert m["latest_cases"][0]["outcome"] == "PASS"
    with pytest.raises(ValueError, match="duplicate run"):
        build(ROOT, [passed, passed])


def test_malformed_receipt_and_missing_artifact(bundle: Path) -> None:
    (bundle.parent / "pytest.log").unlink()
    assert not ex.import_run(ROOT, bundle, REVISION)["eligible"]
    bundle.write_text("{")
    assert not ex.import_run(ROOT, bundle, REVISION)["eligible"]


def test_stale_mapping_validation_cannot_establish_verification(
    bundle: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        ex, "validate", lambda root: {"valid": False, "errors": ["stale file digest: MAP-001"]}
    )
    result = ex.import_run(ROOT, bundle, REVISION)
    assert not result["eligible"] and "stale" in result["errors"][0]
    assert not result["results"]


@pytest.mark.parametrize("outcome", ["SKIP", "ERROR"])
def test_setup_skip_or_error_is_not_an_executed_assertion(bundle: Path, outcome: str) -> None:
    write_cases(bundle, [(NODE, outcome)])
    file = bundle.parent / "phases.json"
    p = json.loads(file.read_text())
    p["phases"] = [
        {"nodeid": NODE, "when": "setup", "outcome": "skipped" if outcome == "SKIP" else "failed"},
        {"nodeid": NODE, "when": "teardown", "outcome": "passed"},
    ]
    file.write_text(json.dumps(p))
    mutate(bundle, lambda p: p["artifacts"].update({"phases.json": digest(file)}))
    result = ex.import_run(ROOT, bundle, REVISION)
    assert result["eligible"], result["errors"]
    assert result["results"][0]["outcome"] == outcome
    assert result["results"][0]["call_executed"] is False
