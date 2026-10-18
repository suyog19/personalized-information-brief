"""Verify INT-01 prospective test IDs against the actual tagged test source.

Mapping integrity is not capability behavior verification.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_int01_cases_are_defined_once_in_code_and_manifest() -> None:
    manifest = json.loads(
        (ROOT / "docs/quality/INT-01-test-cases-v0.1.json").read_text(encoding="utf-8")
    )
    path = ROOT / "tests/unit/test_int01_capture.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: dict[str, tuple[str, str]] = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            fn = decorator.func
            if not (
                isinstance(fn, ast.Attribute)
                and fn.attr == "pii_case"
                and isinstance(fn.value, ast.Attribute)
                and fn.value.attr == "mark"
            ):
                continue
            case_id = ast.literal_eval(decorator.args[0])
            behavior = ast.literal_eval(
                next(k.value for k in decorator.keywords if k.arg == "behavior")
            )
            assert case_id not in found, "Duplicate test case marker"
            found[case_id] = behavior, node.name

    expected = {c["id"]: (c["behavior_id"], c["function"]) for c in manifest["cases"]}
    assert len(expected) == len(manifest["cases"]) == 13
    assert found == expected
    assert {c["behavior_id"] for c in manifest["cases"]} == {
        f"INT-01-B{i:02d}" for i in range(1, 10)
    }
    assert all(c["path"] == "tests/unit/test_int01_capture.py" for c in manifest["cases"])
    assert all(c["expected_variants"] for c in manifest["cases"])
