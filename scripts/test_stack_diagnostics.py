"""Opt-in TEST observer: bounded numeric timings, never payloads or exception text."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

import pytest

from scripts.test_stack_files import append_bounded, atomic_write

MAX_BYTES = 512_000
REPORTS = {}


def event(kind: str, **values: object) -> None:
    # Observer failure must not alter application/test outcomes.
    try:
        path = Path(os.environ["PII_TEST_EVIDENCE"]) / "timings.jsonl"
        row = {"format_version": 1, "event": kind, "monotonic_ns": time.monotonic_ns(), **values}
        append_bounded(path, (json.dumps(row, sort_keys=True) + "\n").encode(), MAX_BYTES)
    except (OSError, KeyError, TypeError, ValueError):
        pass


def pytest_runtest_logreport(report):
    # Hash parameterized node IDs; do not publish arbitrary fixture parameters.
    if report.when in {"setup", "call", "teardown"}:
        node = hashlib.sha256(report.nodeid.encode()).hexdigest()
        if node in REPORTS or len(REPORTS) < 200:
            REPORTS.setdefault(node, []).append((report.when, report.duration, report.outcome))
        event(
            "pytest_phase",
            node_sha256=hashlib.sha256(report.nodeid.encode()).hexdigest(),
            phase=report.when,
            seconds=report.duration,
            outcome=report.outcome,
        )


def pytest_sessionfinish(session, exitstatus):
    suite = Element("testsuite", tests=str(len(REPORTS)), exitstatus=str(int(exitstatus)))
    for node, phases in REPORTS.items():
        case = SubElement(suite, "testcase", name=node, time=str(sum(p[1] for p in phases)))
        for phase, _, outcome in phases:
            if outcome in {"failed", "skipped"}:
                SubElement(
                    case,
                    "failure" if outcome == "failed" else "skipped",
                    message="TEST " + outcome + " in " + phase,
                )
    atomic_write(Path(os.environ["PII_TEST_EVIDENCE"]) / "junit.xml", tostring(suite), MAX_BYTES)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    result = yield
    report = result.get_result()
    report.sections = []
    if report.failed:
        # Preserve FAIL and phase, omit payload-bearing traceback/captured streams.
        report.longrepr = "TEST failure; diagnostic payload deliberately omitted"
