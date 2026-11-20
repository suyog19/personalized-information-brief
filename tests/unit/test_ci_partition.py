"""Scheduling never changes eligibility; real pytest receipts prove exact-once coverage."""

import json
import os
import re
import subprocess
import sys
from collections import Counter

import pytest

from scripts import ci_partition as ci


def test_balancing_is_order_independent_and_keeps_new_parameter_cases():
    nodes = [f"tests/integration/test_new.py::test_new[{i}]" for i in range(61)]
    timing = {"default_seconds": 10, "module_case_seconds": {}}
    groups, totals = ci.assign(nodes, 6, timing)
    assert ci.assign(list(reversed(nodes)), 6, timing) == (groups, totals)
    assert Counter(n for group in groups for n in group) == Counter(nodes)
    assert max(totals) - min(totals) <= 10
    with pytest.raises(ValueError, match="duplicate"):
        ci.assign(nodes + [nodes[0]], 6, timing)


def test_serial_overhead_reserves_capacity_without_omitting_cases():
    nodes = [f"tests/integration/test_new.py::test_new[{i}]" for i in range(72)]
    timing = {"default_seconds": 10, "module_case_seconds": {}}
    overhead = [90, 0, 0, 0, 0, 0]
    groups, totals = ci.assign(nodes, 6, timing, overhead=overhead)
    assert ci.assign(list(reversed(nodes)), 6, timing, overhead=overhead) == (groups, totals)
    assert overhead == [90, 0, 0, 0, 0, 0]
    assert all(groups) and len(groups[0]) < min(map(len, groups[1:]))
    assert Counter(n for group in groups for n in group) == Counter(nodes)
    assert max(totals) - min(totals) <= 10
    assert sum(totals) == 810


@pytest.mark.parametrize(
    "overhead", [[0], [-1] * 6, [float("nan")] * 6, [float("inf")] * 6, [True] * 6]
)
def test_invalid_serial_overhead_fails_closed(overhead):
    with pytest.raises(ValueError, match="overhead"):
        ci.assign(["tests/integration/test_new.py::test_new"], 6, overhead=overhead)


@pytest.mark.parametrize("dsn,dapr", [("", "1"), ("synthetic-test-only", "0")])
def test_run_refuses_missing_test_environment_before_collection(monkeypatch, tmp_path, dsn, dapr):
    monkeypatch.setenv("PIB_TEST_POSTGRES_DSN", dsn)
    monkeypatch.setenv("PIB_TEST_DAPR", dapr)
    with pytest.raises(ValueError, match="explicit disposable"):
        ci.run("postgres", 0, tmp_path)


@pytest.fixture(scope="module")
def receipts(tmp_path_factory):
    directory = tmp_path_factory.mktemp("ci-partition")
    (directory / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    for suite, root in ci.ROOTS.items():
        path = directory / root / "test_sample.py"
        path.parent.mkdir(parents=True)
        # Enough estimated work to populate all shards after the real serial reserve.
        count = 72 if suite == "postgres" else 9
        path.write_text(
            "import pytest\n"
            f"@pytest.mark.parametrize('number', range({count}))\n"
            "def test_sample(number, tmp_path):\n"
            "    assert tmp_path.is_dir()\n"
            "    if number == 0: pytest.skip('Explicit environment fixture')\n"
            "    assert number > 0\n",
            encoding="utf-8",
        )
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PIB_", "AWS_", "OPENAI_", "ANTHROPIC_", "EXA_", "TAVILY_"))
    }
    env.update(
        PYTHONPATH=str(ci.ROOT),
        GITHUB_SHA="a" * 40,
        PIB_CI_HEAD_SHA="a" * 40,
        GITHUB_RUN_ID="unit-fixture",
        GITHUB_RUN_ATTEMPT="1",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PIB_TEST_POSTGRES_DSN="synthetic-unit-fixture-no-network",
        PIB_TEST_DAPR="1",
    )
    output = directory / "receipts"
    for suite, count in ci.PARTITIONS.items():
        for index in range(count):
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.ci_partition",
                    "run",
                    "--suite",
                    suite,
                    "--index",
                    str(index),
                    "--directory",
                    str(output / f"{suite}-{index}"),
                ],
                cwd=directory,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            assert completed.returncode == 0, completed.stdout + completed.stderr
    return [json.loads(p.read_text()) for p in output.rglob("*-manifest.json")]


def expected(attempt=1):
    return {
        "head": "a" * 40,
        "tested_revision": "a" * 40,
        "run_id": "unit-fixture",
        "attempt": attempt,
    }


def write_receipts(directory, rows):
    for i, row in enumerate(rows):
        (directory / f"{i}-manifest.json").write_text(json.dumps(row), encoding="utf-8")


def test_real_pytest_partitions_cover_all_cases_and_preserve_explicit_skips(receipts, tmp_path):
    write_receipts(tmp_path, receipts)
    assert ci.verify(tmp_path, expected()) == {"postgres": 72, "runtime": 9}
    assert sum(p["outcome"] == "skipped" for r in receipts for p in r["phases"]) == 2


@pytest.mark.parametrize(
    "defect",
    [
        "missing",
        "duplicate",
        "head",
        "run",
        "planner",
        "timings",
        "exit",
        "collection",
        "selection",
        "missing_call",
        "duplicate_phase",
        "failed_phase",
        "newer_attempt",
    ],
)
def test_receipt_tampering_and_incomplete_execution_fail_closed(receipts, tmp_path, defect):
    rows = json.loads(json.dumps(receipts))
    record = next(r for r in rows if any(p["when"] == "call" for p in r["phases"]))
    if defect == "missing":
        rows.remove(record)
    elif defect == "duplicate":
        rows.append(record)
    elif defect in ("head", "run"):
        record["source"]["head" if defect == "head" else "run_id"] = "foreign"
    elif defect in ("planner", "timings"):
        record[defect + "_sha256"] = "b" * 64
    elif defect == "exit":
        record["exit_code"] = 1
    elif defect == "collection":
        record["collected"].append("tests/integration/test_new.py::test_unexecuted")
    elif defect == "selection":
        record["selected"] = record["selected"][:-1]
    elif defect == "missing_call":
        record["phases"].remove(next(p for p in record["phases"] if p["when"] == "call"))
    elif defect == "duplicate_phase":
        record["phases"].append(record["phases"][0])
    elif defect == "failed_phase":
        record["phases"][0]["outcome"] = "failed"
    else:
        record["source"]["attempt"] = 2
    write_receipts(tmp_path, rows)
    with pytest.raises(ValueError):
        ci.verify(tmp_path, expected())


def test_partial_rerun_retains_old_attempt_but_requires_latest_success(receipts, tmp_path):
    rows = json.loads(json.dumps(receipts))
    retry = json.loads(json.dumps(rows[0]))
    rows[0]["exit_code"] = 1
    retry["source"]["attempt"] = 2
    rows.append(retry)
    write_receipts(tmp_path, rows)
    assert ci.verify(tmp_path, expected(2)) == {"postgres": 72, "runtime": 9}
    retry["exit_code"] = 1
    write_receipts(tmp_path, rows)
    with pytest.raises(ValueError, match="failed"):
        ci.verify(tmp_path, expected(2))


def test_workflow_parallelism_gate_and_runner_budget():
    workflow = (ci.ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
    names = list(re.finditer(r"^  ([a-z-]+):\n", workflow, re.MULTILINE))
    blocks = {
        m[1]: workflow[m.end() : names[i + 1].start() if i + 1 < len(names) else None]
        for i, m in enumerate(names)
    }
    integration = (
        "postgres-integration",
        "durable-runtime",
        "recurring-runtime",
        "browser",
        "cohort",
    )
    caps = {}
    for name, block in blocks.items():
        caps[name] = int(re.search(r"^    timeout-minutes: (\d+)", block, re.MULTILINE)[1])
    for name in integration:
        assert "needs: [scope]" in blocks[name]
        assert "needs.fast-python" not in blocks[name] and "needs.fast-web" not in blocks[name]
        assert "needs.scope.outputs.integration == 'true'" in blocks[name]
        assert "continue-on-error" not in blocks[name]
    for name, suite in (("postgres-integration", "postgres"), ("durable-runtime", "runtime")):
        assert "fail-fast: false" in blocks[name]
        assert "run --suite " + suite in blocks[name]
        assert "*-manifest.json" in blocks[name]
    assert "if: matrix.shard == 0" in blocks["postgres-integration"]
    assert "ci_partition verify" in blocks["gate"]
    assert "BROWSER_RESULT: ${{ needs.browser.result }}" in blocks["gate"]
    assert 6 + 3 + 1 + 1 + 1 + 2 == 14  # Peak below the Free plan's 20-job limit.
    budget = sum(caps.values()) + 5 * caps["postgres-integration"] + 2 * caps["durable-runtime"]
    assert caps["postgres-integration"] == caps["durable-runtime"] == 15
    assert budget == 177  # Authorized shard and cohort headroom, excluding onboarding.
