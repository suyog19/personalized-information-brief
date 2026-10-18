"""Exact collected IDs and phase receipts alongside standard pytest JUnit XML."""

import json
import os
from pathlib import Path

import pytest

COLLECTED: list[str] = []
PHASES: list[dict[str, str]] = []


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        item.user_properties.append(("qe_nodeid", item.nodeid))
        COLLECTED.append(item.nodeid)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    PHASES.append({"nodeid": report.nodeid, "when": report.when, "outcome": report.outcome})


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    Path(os.environ["PII_QE_PHASES"]).write_text(
        json.dumps({"collected": COLLECTED, "phases": PHASES, "exit_code": int(exitstatus)}),
        encoding="utf-8",
    )
