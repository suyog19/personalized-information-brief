"""Duration-balanced CI partitions and exact-once collection/execution receipts.

Timing estimates affect assignment only. Tests are always collected from the
current checkout, including new and parameterized cases. Each job owns its SQL
and Dapr stack; no parallel execution occurs inside a shared database.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMINGS = ROOT / "scripts/ci-timings-v1.json"
VERSION = "ci-partitions-v1"
PARTITIONS = {"postgres": 6, "runtime": 3}
ROOTS = {"postgres": "tests/integration", "runtime": "tests/runtime"}
RECURRING = (
    "tests/runtime/test_recurring_fulfilment_workflow.py",
    "tests/runtime/test_admin_recurring_workflow.py",
)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def estimates():
    value = json.loads(TIMINGS.read_text(encoding="utf-8"))
    if value["version"] != "ci-timings-v1":
        raise ValueError("Unsupported CI scheduling estimates")
    for seconds in [value["default_seconds"], *value["module_case_seconds"].values()]:
        if type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("CI estimates must be finite and positive")
    for suite, count in PARTITIONS.items():
        overhead = value["partition_overhead_seconds"][suite]
        validate_overhead(overhead, count)
    return value


def validate_overhead(overhead, count):
    if len(overhead) != count or any(
        type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds < 0
        for seconds in overhead
    ):
        raise ValueError(
            "CI partition overhead must be finite, nonnegative and match partition count"
        )


def assign(nodes, count, timing=None, *, overhead=None):
    """Longest-estimated-first, stable ties; exhaustive even without old timings."""
    if not nodes or len(set(nodes)) != len(nodes) or count < 1:
        raise ValueError("Empty/duplicate CI collection or invalid partition count")
    timing = estimates() if timing is None else timing

    def seconds(node):
        return timing["module_case_seconds"].get(node.split("::", 1)[0], timing["default_seconds"])

    groups = [[] for _ in range(count)]
    # Reserve capacity for required serial work outside ordinary pytest collection.
    # This affects placement only; every collected item is still assigned once.
    overhead = [0.0] * count if overhead is None else overhead
    validate_overhead(overhead, count)
    totals = list(overhead)
    for node in sorted(nodes, key=lambda n: (-seconds(n), hashlib.sha256(n.encode()).hexdigest())):
        index = min(range(count), key=lambda i: (totals[i], i))
        groups[index].append(node)
        totals[index] += seconds(node)
    return [sorted(group) for group in groups], totals


def source():
    tested = (
        os.environ.get("GITHUB_SHA")
        or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    )
    return {
        "head": os.environ.get("PIB_CI_HEAD_SHA", tested),
        "tested_revision": tested,
        "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
        "attempt": int(os.environ.get("GITHUB_RUN_ATTEMPT", "1")),
    }


class Receipt:
    def __init__(self, suite, index, directory):
        if suite not in PARTITIONS or not 0 <= index < PARTITIONS[suite]:
            raise ValueError("Invalid CI suite/partition")
        self.suite, self.index, self.directory = suite, index, Path(directory)
        self.nodes, self.selected, self.phases = [], [], []
        self.attribution = source()
        self.timing = estimates()

    def pytest_collection_modifyitems(self, session, config, items):
        self.nodes = sorted(item.nodeid for item in items)
        if any(not n.startswith(ROOTS[self.suite] + "/") for n in self.nodes):
            raise ValueError("CI collection contains a foreign test root")
        groups, totals = assign(
            self.nodes,
            PARTITIONS[self.suite],
            self.timing,
            overhead=self.timing["partition_overhead_seconds"][self.suite],
        )
        self.selected = groups[self.index]
        if not self.selected:
            raise ValueError("Empty CI partition cannot satisfy Foundation")
        keep = set(self.selected)
        omitted = [item for item in items if item.nodeid not in keep]
        items[:] = [item for item in items if item.nodeid in keep]
        config.hook.pytest_deselected(items=omitted)
        print(
            f"CI {self.suite} {self.index}: {len(items)} cases; estimate {totals[self.index]:.1f}s"
        )

    def pytest_runtest_logreport(self, report):
        self.phases.append(
            {"nodeid": report.nodeid, "when": report.when, "outcome": report.outcome}
        )

    def pytest_sessionfinish(self, session, exitstatus):
        record = {
            "version": VERSION,
            "suite": self.suite,
            "index": self.index,
            "partitions": PARTITIONS[self.suite],
            "source": self.attribution,
            "planner_sha256": file_digest(Path(__file__)),
            "timings_sha256": file_digest(TIMINGS),
            "collected": self.nodes,
            "selected": self.selected,
            "phases": self.phases,
            "exit_code": int(exitstatus),
        }
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / (
            f"{self.suite}-{self.index}-{self.attribution['attempt']}-manifest.json"
        )
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def run(suite, index, directory):
    if not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1":
        raise ValueError(
            "CI partitions require the explicit disposable PostgreSQL/Dapr environment"
        )
    import pytest

    receipt = Receipt(suite, index, directory)
    # pytest creates basetemp itself, but requires its parent to already exist.
    # Create it before any fixture asks for tmp_path, not only at session finish.
    receipt.directory.mkdir(parents=True, exist_ok=True)
    arguments = [
        ROOTS[suite],
        "-q",
        "-p",
        "no:cacheprovider",
        "--tb=short",
        "--junitxml=" + str(Path(directory) / f"{suite}-{index}-results.xml"),
        "--basetemp=" + str(Path(directory) / "pytest"),
    ]
    if suite == "runtime":
        arguments += ["--ignore=" + module for module in RECURRING]
    return int(pytest.main(arguments, plugins=[receipt]))


def verify(directory, expected_source):
    """Fail closed on missing/foreign receipts, missing/duplicate tests or phases.

    Prior attempts remain retained. A successful retry uses its latest receipt,
    while successful partitions from an earlier attempt of the same run remain
    eligible, matching GitHub's partial-rerun behavior.
    """
    latest = {}
    attempts = 0
    for path in Path(directory).rglob("*-manifest.json"):
        if path.stat().st_size > 5_000_000:
            raise ValueError("Oversized CI receipt")
        record = json.loads(path.read_text(encoding="utf-8"))
        suite, index = record["suite"], record["index"]
        if (
            record["version"] != VERSION
            or suite not in PARTITIONS
            or type(index) is not int
            or not 0 <= index < PARTITIONS[suite]
            or record["partitions"] != PARTITIONS[suite]
            or any(
                record["source"][key] != expected_source[key]
                for key in ("head", "tested_revision", "run_id")
            )
            or type(record["source"]["attempt"]) is not int
            or not 1 <= record["source"]["attempt"] <= expected_source["attempt"]
            or record["planner_sha256"] != file_digest(Path(__file__))
            or record["timings_sha256"] != file_digest(TIMINGS)
        ):
            raise ValueError("Foreign/incompatible CI receipt")
        attempts += 1
        key = suite, index
        prior = latest.get(key)
        if prior and prior["source"]["attempt"] == record["source"]["attempt"]:
            raise ValueError("Duplicate CI partition receipt")
        if not prior or prior["source"]["attempt"] < record["source"]["attempt"]:
            latest[key] = record
    required = {(suite, i) for suite, count in PARTITIONS.items() for i in range(count)}
    if set(latest) != required:
        raise ValueError("Missing CI partition receipts")
    counts = {}
    for suite, count in PARTITIONS.items():
        records = [latest[suite, i] for i in range(count)]
        nodes = records[0]["collected"]
        timing = estimates()
        groups, _ = assign(
            nodes, count, timing, overhead=timing["partition_overhead_seconds"][suite]
        )
        if any(not n.startswith(ROOTS[suite] + "/") for n in nodes):
            raise ValueError("Foreign CI collection root")
        if suite == "runtime" and any(n.split("::", 1)[0] in RECURRING for n in nodes):
            raise ValueError("Recurring cases duplicated into ordinary Runtime shards")
        observed = Counter()
        for i, record in enumerate(records):
            if (
                record["collected"] != nodes
                or record["selected"] != groups[i]
                or not record["selected"]
                or record["exit_code"] != 0
            ):
                raise ValueError("Incomplete/failed CI partition or inconsistent collection")
            selected = set(record["selected"])
            phases = Counter((p["nodeid"], p["when"], p["outcome"]) for p in record["phases"])
            if any(
                n not in selected
                or w not in ("setup", "call", "teardown")
                or o not in ("passed", "skipped")
                for n, w, o in phases
            ):
                raise ValueError("Foreign/failed CI execution phase")
            for node in selected:

                def outcomes(when, phases=phases, node=node):
                    return [
                        o
                        for (n, w, o), times in phases.items()
                        for _ in range(times)
                        if n == node and w == when
                    ]

                setup, call, teardown = (outcomes(w) for w in ("setup", "call", "teardown"))
                if teardown != ["passed"] or not (
                    setup == ["skipped"]
                    and not call
                    or setup == ["passed"]
                    and call in (["passed"], ["skipped"])
                ):
                    raise ValueError("Missing/duplicate CI execution phases")
            observed.update(record["selected"])
        if observed != Counter(nodes):
            raise ValueError("Missing/duplicate CI test execution")
        counts[suite] = len(nodes)
    print(json.dumps({"exact_once": counts, "retained_attempt_receipts": attempts}))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    execute = commands.add_parser("run")
    execute.add_argument("--suite", choices=PARTITIONS, required=True)
    execute.add_argument("--index", type=int, required=True)
    execute.add_argument("--directory", type=Path, required=True)
    check = commands.add_parser("verify")
    check.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "run":
        return run(args.suite, args.index, args.directory)
    verify(args.directory, source())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
