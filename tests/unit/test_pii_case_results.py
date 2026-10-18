"""Offline unit proofs that case IDs do not turn incomplete JUnit into green coverage."""

from __future__ import annotations

import copy
from xml.etree import ElementTree as ET

import pytest

from scripts.quality.pii_case_results import report

REVISION = "a" * 40
MANIFEST = {
    "capability_id": "INT-01",
    "cases": [
        {
            "id": "INT-01-TC-001",
            "behavior_id": "INT-01-B01",
            "path": "tests/unit/test_int01_capture.py",
            "function": "test_one",
            "expected_variants": ["default"],
        },
        {
            "id": "INT-01-TC-002",
            "behavior_id": "INT-01-B02",
            "path": "tests/unit/test_int01_capture.py",
            "function": "test_two",
            "expected_variants": ["first", "second"],
        },
    ],
}


def junit(rows: list[tuple[str, str, str]]) -> ET.Element:
    root = ET.Element("testsuites")
    suite = ET.SubElement(root, "testsuite")
    for case_id, variant_id, outcome in rows:
        case = ET.SubElement(suite, "testcase")
        properties = ET.SubElement(case, "properties")
        case_def = next(x for x in MANIFEST["cases"] if x["id"] == case_id)
        nodeid = (
            case_def["path"]
            + "::"
            + case_def["function"]
            + ("" if variant_id == "default" else f"[{variant_id}]")
        )
        for name, value in (
            ("pii_case_id", case_id),
            ("pii_behavior_id", case_def["behavior_id"]),
            ("pii_capability_id", "INT-01"),
            ("pii_nodeid", nodeid),
        ):
            ET.SubElement(properties, "property", name=name, value=value)
        if outcome != "PASS":
            ET.SubElement(case, {"FAIL": "failure", "ERROR": "error", "SKIP": "skipped"}[outcome])
    return root


def test_complete_tagged_receipt_aggregates_all_invocations() -> None:
    result = report(
        MANIFEST,
        junit(
            [
                ("INT-01-TC-001", "default", "PASS"),
                ("INT-01-TC-002", "first", "PASS"),
                ("INT-01-TC-002", "second", "PASS"),
            ]
        ),
        REVISION,
    )
    assert result["case_totals"] == {"PASS": 2}
    assert result["actual_tagged_invocations"] == result["expected_invocations"] == 3
    assert all(row["test_outcome"] == "PASS" for row in result["behaviors"])


@pytest.mark.parametrize("bad", ["FAIL", "ERROR", "SKIP"])
def test_bad_invocation_does_not_become_pass(bad: str) -> None:
    result = report(
        MANIFEST,
        junit(
            [
                ("INT-01-TC-001", "default", "PASS"),
                ("INT-01-TC-002", "first", "PASS"),
                ("INT-01-TC-002", "second", bad),
            ]
        ),
        REVISION,
    )
    assert next(r for r in result["tests"] if r["case_id"].endswith("002"))["result"] == bad
    assert next(r for r in result["behaviors"] if r["behavior_id"].endswith("B02"))[
        "test_outcome"
    ] != "PASS"


def test_missing_variant_and_missing_case_are_not_pass() -> None:
    result = report(MANIFEST, junit([("INT-01-TC-002", "first", "PASS")]), REVISION)
    statuses = {row["case_id"]: row["result"] for row in result["tests"]}
    assert statuses == {"INT-01-TC-001": "NOT_RUN", "INT-01-TC-002": "INCOMPLETE"}
    assert result["actual_tagged_invocations"] == 1


def test_unrecognized_test_case_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unexpected tagged case"):
        report(
            MANIFEST,
            _change_id(),
            REVISION,
        )


def _change_id() -> ET.Element:
    root = junit([("INT-01-TC-001", "default", "PASS")])
    root.find(".//property[@name='pii_case_id']").set("value", "INT-01-TC-099")
    return root


def test_mismatched_capability_or_behavior_is_rejected() -> None:
    root = junit([("INT-01-TC-001", "default", "PASS")])
    root.find(".//property[@name='pii_behavior_id']").set("value", "INT-01-B99")
    with pytest.raises(ValueError, match="Inconsistent"):
        report(MANIFEST, root, REVISION)


def test_duplicate_case_variant_is_rejected() -> None:
    with pytest.raises(ValueError, match="Duplicate execution"):
        report(
            MANIFEST,
            junit(
                [
                    ("INT-01-TC-001", "default", "PASS"),
                    ("INT-01-TC-001", "default", "PASS"),
                ]
            ),
            REVISION,
        )


def test_invalid_version_and_manifest_are_rejected() -> None:
    with pytest.raises(ValueError, match="40-hex"):
        report(MANIFEST, junit([]), "not-a-sha")
    bad = copy.deepcopy(MANIFEST)
    bad["cases"].append(copy.deepcopy(bad["cases"][0]))
    with pytest.raises(ValueError, match="Duplicate"):
        report(bad, junit([]), REVISION)
