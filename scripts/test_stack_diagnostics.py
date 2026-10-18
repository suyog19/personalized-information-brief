"""Opt-in TEST observer: bounded numeric timings, never payloads or exception text."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import pytest

MAX_BYTES = 512_000


def event(kind: str, **values: object) -> None:
    # Observer failure must not alter application/test outcomes.
    try:
        path = Path(os.environ["PII_TEST_EVIDENCE"]) / "timings.jsonl"
        if path.exists() and path.stat().st_size >= MAX_BYTES:
            return
        row = {"format_version": 1, "event": kind, "monotonic_ns": time.monotonic_ns(), **values}
        with path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(row, sort_keys=True) + "\n")
    except (OSError, KeyError, TypeError, ValueError):
        pass


def pytest_runtest_logreport(report):
    # Hash parameterized node IDs; do not publish arbitrary fixture parameters.
    if report.when in {"setup", "call", "teardown"}:
        event(
            "pytest_phase",
            node_sha256=hashlib.sha256(report.nodeid.encode()).hexdigest(),
            phase=report.when,
            seconds=report.duration,
            outcome=report.outcome,
        )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    result = yield
    report = result.get_result()
    report.sections = []
    if report.failed:
        # Preserve FAIL and phase, omit payload-bearing traceback/captured streams.
        report.longrepr = "TEST failure; diagnostic payload deliberately omitted"
