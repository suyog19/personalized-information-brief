"""Mandatory CI cohort selection/count gates and Linux filesystem prerequisites."""

import json
from collections import Counter
from xml.etree.ElementTree import Element, SubElement, tostring

import pytest

from scripts import ci_cohort as ci
from scripts import local_test_stack as stack


def native(directory, expected, mutation=None):
    evidence = directory / "evidence"
    evidence.mkdir()
    phases = {
        "exit_code": 0,
        "collected": sorted(expected),
        "phases": [
            {"nodeid": node, "when": phase, "outcome": "passed"}
            for node in sorted(expected)
            for phase in ("setup", "call", "teardown")
        ],
    }
    root = Element("testsuites")
    suite = SubElement(
        root, "testsuite", tests=str(len(expected)), failures="0", errors="0", skipped="0"
    )
    for node in sorted(expected):
        case = SubElement(suite, "testcase")
        props = SubElement(case, "properties")
        SubElement(props, "property", name="qe_nodeid", value=node)
    if mutation == "missing":
        phases["collected"].pop()
    if mutation == "skip":
        phases["phases"][1]["outcome"] = "skipped"
    if mutation == "duplicate":
        phases["phases"].append(phases["phases"][0])
    if mutation == "xml-skip":
        suite.set("skipped", "1")
    if mutation == "xml-identity":
        suite.find("testcase/properties/property").set("value", "unrelated")
    (evidence / "qe-phases.json").write_text(json.dumps(phases))
    (evidence / "qe-junit.xml").write_bytes(tostring(root))


@pytest.mark.parametrize(
    "mutation", [None, "missing", "skip", "duplicate", "xml-skip", "xml-identity"]
)
def test_required_native_cases_are_exact_and_cannot_skip(tmp_path, mutation):
    native(tmp_path, ci.JOURNEYS, mutation)
    if mutation:
        with pytest.raises(stack.Rejected):
            ci.require_native(tmp_path, "qe-", ci.JOURNEYS)
    else:
        ci.require_native(tmp_path, "qe-", ci.JOURNEYS)


@pytest.mark.parametrize("passed,skipped", [(2, 0), (0, 0), (1, 1), (3, 0)])
def test_browser_cannot_succeed_with_missing_or_skipped_cases(tmp_path, passed, skipped):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "browser.json").write_text(
        json.dumps(dict(status="passed", passed=passed, failed=0, skipped=skipped))
    )
    if (passed, skipped) == (2, 0):
        ci.require_browser(tmp_path)
    else:
        with pytest.raises(stack.Rejected):
            ci.require_browser(tmp_path)


def test_cohort_ci_always_cleans_owned_resources_on_failure(monkeypatch, tmp_path):
    manifest = {"run": "synthetic"}
    calls = []
    monkeypatch.setattr(stack, "create", lambda *a: tmp_path / "manifest.json")
    monkeypatch.setattr(stack, "owned_path", lambda *a: (tmp_path, manifest))
    monkeypatch.setattr(stack, "verify_daemon", lambda m: None)
    monkeypatch.setattr(stack, "up", lambda *a: None)

    def failed(*a):
        raise stack.Rejected("retained synthetic failure")

    monkeypatch.setattr(stack, "run", failed)
    monkeypatch.setattr(stack, "cleanup", lambda d, m, discard: calls.append(discard))
    with pytest.raises(stack.Rejected):
        ci.main()
    assert calls == [True]


def test_routing_and_foundation_require_cohort():
    from pathlib import Path

    from scripts.ci_scope import classify

    assert classify(["tests/local_cohort/test_journeys.py"])["integration"]
    workflow = (Path(__file__).parents[2] / ".github/workflows/checks.yml").read_text()
    assert "python -m scripts.ci_cohort" in workflow
    assert (
        "needs: [scope, fast-python, fast-web, postgres-integration, "
        "durable-runtime, recurring-runtime, browser, cohort]"
    ) in workflow
    assert "for boundary in POSTGRES RUNTIME RECURRING BROWSER COHORT; do" in workflow
    cohort = workflow.split("  cohort:\n", 1)[1].split("  gate:\n", 1)[0]
    assert "runs-on: ubuntu-24.04" in cohort
    assert "    timeout-minutes: 12" in cohort
    execution = cohort.split(
        "      - name: Require 8 journeys, 64 sessions, 1 restart and 2 browser tests", 1
    )[1]
    assert "        timeout-minutes: 10" in execution.split("      - uses:", 1)[0]
    assert "npx --no-install playwright install chromium" in cohort
    assert "node ../scripts/ci_chromium_smoke.cjs" in cohort
    assert "command -v setfacl" in cohort
    assert "apt-get" not in cohort and "--with-deps" not in cohort
    assert "continue-on-error" not in cohort


@pytest.mark.skipif(__import__("os").name == "nt", reason="native Linux ACL lifecycle")
def test_linux_native_manifest_and_evidence_acl_lifecycle(tmp_path):
    import os

    directory = tmp_path / "store" / "project"
    stack.prepare_directory(directory)
    stack.save(directory, {"synthetic": True})
    assert json.loads(stack.read(directory / "manifest.json")) == {"synthetic": True}
    from scripts.test_stack_files import atomic_write

    atomic_write(directory / "evidence/witness.json", b"{}")
    stack.validate_private(directory)
    stack.validate_evidence(directory / "evidence")
    assert directory.stat().st_uid == os.getuid()
    assert (
        Counter(
            line.split(":")[1]
            for line in stack.command(
                "getfacl", "-cpn", str(directory / "manifest.json")
            ).splitlines()
            if line.startswith("user:")
        )["10001"]
        == 1
    )


@pytest.mark.skipif(__import__("os").name == "nt", reason="native Linux Foundation Bash gate")
@pytest.mark.parametrize("boundary", ["POSTGRES", "RUNTIME", "RECURRING", "BROWSER", "COHORT"])
@pytest.mark.parametrize("result", ["success", "failure", "cancelled", "skipped"])
def test_foundation_executes_every_required_partition_gate(boundary, result):
    import os
    import subprocess
    from pathlib import Path

    workflow = (Path(__file__).parents[2] / ".github/workflows/checks.yml").read_text()
    gate = (
        workflow.split("  gate:\n", 1)[1]
        .split("        run: |\n", 1)[1]
        .split("      - uses:", 1)[0]
    )
    environment = dict(os.environ, DRAFT="false", SCOPE_RESULT="success")
    for flag in ("PYTHON", "WEB", "INTEGRATION"):
        environment[flag + "_REQUIRED"] = "true"
    for check in ("PYTHON", "WEB", "POSTGRES", "RUNTIME", "RECURRING", "BROWSER", "COHORT"):
        environment[check + "_RESULT"] = "success"
    environment[boundary + "_RESULT"] = result
    completed = subprocess.run(["bash", "-e"], input=gate, text=True, env=environment)
    assert (completed.returncode == 0) == (result == "success")

    # Unselected integration partitions must all be skipped, never silently run.
    environment["INTEGRATION_REQUIRED"] = "false"
    for check in ("POSTGRES", "RUNTIME", "RECURRING", "BROWSER", "COHORT"):
        environment[check + "_RESULT"] = "skipped"
    environment[boundary + "_RESULT"] = result
    completed = subprocess.run(["bash", "-e"], input=gate, text=True, env=environment)
    assert (completed.returncode == 0) == (result == "skipped")
