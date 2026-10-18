"""Summarize explicitly tagged pytest cases from ordinary JUnit XML.

This is a small read-only reporting adapter, not a new test runner or semantic
evaluator. The manifest is the denominator; missing/partial test collections
cannot turn into a green result.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

_HEX_SHA = re.compile(r"^[a-f0-9]{40}$")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status(case: ET.Element) -> str:
    if case.find("error") is not None:
        return "ERROR"
    if case.find("failure") is not None:
        return "FAIL"
    if case.find("skipped") is not None:
        return "SKIP"
    return "PASS"


def variant(nodeid: str) -> str:
    return nodeid.rsplit("[", 1)[1][:-1] if nodeid.endswith("]") and "[" in nodeid else "default"


def report(manifest: dict[str, Any], root: ET.Element, executed_sha: str) -> dict[str, Any]:
    if not _HEX_SHA.fullmatch(executed_sha):
        raise ValueError("Expected full 40-hex executed revision")
    if manifest.get("capability_id") != "INT-01":
        raise ValueError("INT-01 reporting requires an INT-01 case manifest")
    planned = manifest.get("cases")
    if not isinstance(planned, list) or not planned:
        raise ValueError("No expected test cases in manifest")
    expected: dict[str, dict[str, Any]] = {}
    for case in planned:
        case_id = case["id"]
        if case_id in expected or not case_id.startswith("INT-01-TC-"):
            raise ValueError("Duplicate or invalid planned case")
        if not case["behavior_id"].startswith("INT-01-B"):
            raise ValueError("Invalid planned behavior")
        variants = case["expected_variants"]
        if not isinstance(variants, list) or not variants or len(variants) != len(set(variants)):
            raise ValueError("Invalid planned variants")
        expected[case_id] = case
    records: dict[str, dict[str, str]] = {cid: {} for cid in expected}
    for test in root.iter("testcase"):
        properties = {
            x.attrib.get("name"): x.attrib.get("value", "")
            for x in test.findall("./properties/property")
        }
        case_id = properties.get("pii_case_id")
        if case_id is None:
            continue
        if case_id not in expected:
            raise ValueError("Unexpected tagged case: " + case_id)
        planned_case = expected[case_id]
        if (
            properties.get("pii_capability_id") != "INT-01"
            or properties.get("pii_behavior_id") != planned_case["behavior_id"]
        ):
            raise ValueError("Inconsistent tagged case/behavior identity")
        nodeid = properties.get("pii_nodeid", "")
        if not nodeid.startswith(planned_case["path"] + "::" + planned_case["function"]):
            raise ValueError("Tagged test-case node does not match frozen selector")
        case_variant = variant(nodeid)
        if case_variant not in planned_case["expected_variants"]:
            raise ValueError("Unexpected test variant: " + case_variant)
        if case_variant in records[case_id]:
            raise ValueError("Duplicate execution of a test case/variant")
        records[case_id][case_variant] = status(test)

    case_summaries = []
    for case_id, planned_case in expected.items():
        executed = records[case_id]
        missing = [v for v in planned_case["expected_variants"] if v not in executed]
        results = list(executed.values())
        if "ERROR" in results:
            outcome = "ERROR"
        elif "FAIL" in results:
            outcome = "FAIL"
        elif "SKIP" in results:
            outcome = "SKIP"
        elif missing and executed:
            outcome = "INCOMPLETE"
        elif missing:
            outcome = "NOT_RUN"
        else:
            outcome = "PASS"
        case_summaries.append(
            {
                "case_id": case_id,
                "behavior_id": planned_case["behavior_id"],
                "result": outcome,
                "expected_variants": planned_case["expected_variants"],
                "observed_variants": executed,
                "missing_variants": missing,
                "native_selector": planned_case["path"] + "::" + planned_case["function"],
            }
        )
    groups: dict[str, list[str]] = {}
    for c in case_summaries:
        groups.setdefault(c["behavior_id"], []).append(c["result"])
    behavior_summaries = []
    for behavior, outcomes in sorted(groups.items()):
        verdict = (
            "PASS"
            if all(x == "PASS" for x in outcomes)
            else "ERROR"
            if "ERROR" in outcomes
            else "FAIL"
            if "FAIL" in outcomes
            else "INCOMPLETE"
        )
        behavior_summaries.append(
            {"behavior_id": behavior, "test_outcome": verdict, "case_count": len(outcomes)}
        )
    return {
        "schema_version": "pii-tagged-junit-summary-v0.1",
        "capability_id": "INT-01",
        "executed_revision": executed_sha,
        "tests": case_summaries,
        "behaviors": behavior_summaries,
        "case_totals": dict(Counter(c["result"] for c in case_summaries)),
        "invocation_totals": dict(Counter(s for r in records.values() for s in r.values())),
        "test_case_count": len(expected),
        "expected_invocations": sum(len(c["expected_variants"]) for c in planned),
        "actual_tagged_invocations": sum(len(r) for r in records.values()),
        "interpretation": (
            "Deterministic test outcomes only. No semantic correctness, user benefit, "
            "NFR acceptance or workbook status promotion."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--executed-sha", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.manifest.stat().st_size > 100_000 or args.junit.stat().st_size > 20_000_000:
        parser.error("Input exceeds bounded receipt size")
    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    tree = ET.parse(args.junit)
    result = report(data, tree.getroot(), args.executed_sha)
    result["provenance"] = {
        "manifest_sha256": sha256(args.manifest),
        "junit_sha256": sha256(args.junit),
        "junit_path": str(args.junit),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if any(c["result"] != "PASS" for c in result["tests"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
