#!/usr/bin/env python3
"""Offline structural validation of UUP scenario fixtures; never calls models."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "fixtures-v0.1.json"
VALID_SPLITS = {"DEV": 32, "VAL": 8, "HOLDOUT": 8}
REQUIRED = {
    "id",
    "split",
    "area",
    "scenario",
    "expected_behavior",
    "initial_state",
    "status",
    "synthetic",
}


def validate() -> None:
    obj = json.loads(DATA.read_text(encoding="utf-8"))
    assert obj["schema_version"] == "uup-eval-fixtures-v0.1"
    cases = obj["cases"]
    assert isinstance(cases, list) and len(cases) == 48
    counts = Counter()
    ids = set()
    for item in cases:
        assert isinstance(item, dict) and REQUIRED <= item.keys()
        assert re.fullmatch(r"UUP-\d{3}", item["id"])
        assert item["id"] not in ids
        ids.add(item["id"])
        assert item["split"] in VALID_SPLITS
        counts[item["split"]] += 1
        for name in ("area", "scenario", "expected_behavior"):
            assert isinstance(item[name], str) and item[name].strip()
        assert item["synthetic"] is True
        assert item["status"] == "DESIGN_SPEC_PENDING_ADJUDICATION"
    assert dict(counts) == VALID_SPLITS, (counts, VALID_SPLITS)
    assert ids == {f"UUP-{i:03}" for i in range(1, 49)}
    print(f"PASS: {len(cases)} offline fixture specifications, splits {dict(counts)}")
    print("NOTE: Structural check only; no semantic labels are adjudicated or model-tested.")


if __name__ == "__main__":
    validate()
