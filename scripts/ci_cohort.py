"""One bounded Foundation cohort execution on owned disposable TEST resources."""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts import local_test_stack as stack

PERSONAS = (
    "PER-TECH-01",
    "PER-LEADER-02",
    "PER-MLSTUDENT-03",
    "PER-CRICKET-01",
    "PER-STATS-05",
    "PER-REGIONAL-06",
    "PER-EDSTUDENT-07",
    "PER-RESKILL-08",
)
JOURNEYS = {
    "tests/local_cohort/test_journeys.py::test_eight_interactions[" + p + "]" for p in PERSONAS
}
RESTART = {"tests/local_cohort/test_restart.py::test_all_owners_after_runner_restart"}


def require_native(directory: Path, prefix: str, expected: set[str]) -> None:
    phases = json.loads(stack.read(directory / "evidence" / (prefix + "phases.json")))
    if phases["exit_code"] != 0 or Counter(phases["collected"]) != Counter(expected):
        raise stack.Rejected("Required cohort selectors missing, duplicated or unsuccessful")
    actual = Counter((row["nodeid"], row["when"], row["outcome"]) for row in phases["phases"])
    wanted = Counter(
        (node, phase, "passed") for node in expected for phase in ("setup", "call", "teardown")
    )
    if actual != wanted:
        raise stack.Rejected("Required cohort setup/call/teardown did not all pass exactly once")
    raw = stack.read(directory / "evidence" / (prefix + "junit.xml"), 1_000_000)
    if b"<!" in raw:
        raise stack.Rejected("Invalid cohort XML")
    suite = ET.fromstring(raw).find("testsuite")
    if suite is None or int(suite.attrib["tests"]) != len(expected):
        raise stack.Rejected("Required cohort JUnit count mismatch")
    if any(int(suite.attrib[key]) != 0 for key in ("errors", "failures", "skipped")):
        raise stack.Rejected("Required cohort JUnit has failures/errors/skips")
    nodes = [
        case.find("properties/property[@name='qe_nodeid']") for case in suite.findall("testcase")
    ]
    if any(node is None for node in nodes) or Counter(
        node.attrib["value"] for node in nodes if node is not None
    ) != Counter(expected):
        raise stack.Rejected("Required cohort JUnit identities mismatch")


def require_sessions(directory: Path) -> None:
    users = json.loads(stack.read(directory / "evidence/cohort.json"))["users"]
    if set(users) != set(PERSONAS):
        raise stack.Rejected("Cohort identity population mismatch")
    for user in users.values():
        if [s["interaction"] for s in user["steps"]] != list(range(1, 9)) or any(
            s["outcome"] != "PASS" for s in user["steps"]
        ):
            raise stack.Rejected("Required 64 cohort sessions did not complete")


def require_browser(directory: Path) -> None:
    result = json.loads(stack.read(directory / "evidence/browser.json"))
    if (
        result["status"] != "passed"
        or result["passed"] != 2
        or result["failed"] != 0
        or result["skipped"] != 0
    ):
        raise stack.Rejected("Required two cohort browser tests did not pass without skips")


def main() -> None:
    # create performs real local-daemon, port, source, ACL and ownership checks.
    path = stack.create("ci99", None, "cohort-v1")
    directory, manifest = stack.owned_path(path)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write("directory=" + str(directory) + "\n")
    try:
        with stack.locked(directory):
            stack.verify_daemon(manifest)
            stack.up(directory, manifest)
            stack.run(directory, manifest)
            require_native(directory, "qe-", JOURNEYS)
            require_sessions(directory)
            stack.fault(directory, manifest, "runner", "stop")
            stack.fault(directory, manifest, "runner", "start")
            stack.run(directory, manifest, after_restart=True)
            require_native(directory, "restart-", RESTART)
            stack.browser(directory, manifest)
            require_browser(directory)
            print(
                json.dumps(
                    {
                        "cohort_journeys": 8,
                        "chronological_sessions": 64,
                        "restart_tests": 1,
                        "browser_tests": 2,
                        "skipped": 0,
                        "run_id": manifest["run"],
                    }
                ),
                flush=True,
            )
    finally:
        # Re-read authority and validate exact owned resources before disposal.
        directory, manifest = stack.owned_path(path)
        with stack.locked(directory):
            stack.verify_daemon(manifest)
            stack.cleanup(directory, manifest, discard=True)


if __name__ == "__main__":
    main()
