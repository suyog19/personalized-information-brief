"""Read-only bounded Issue #99 receipt summary; no acceptance or source-record writes."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from scripts.quality.traceability import ROOT, digest, validate


def summarize(directory: Path) -> dict[str, Any]:
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest.get("profile") != "cohort-v1":
        raise ValueError("Expected the owned cohort-v1 profile")
    checked = validate(ROOT)
    if not checked["valid"]:
        raise ValueError("Existing quality registry is invalid")
    evidence = directory / "evidence"
    artifacts = {
        str(p.relative_to(directory)): digest(p) for p in sorted(evidence.iterdir()) if p.is_file()
    }
    artifacts["manifest.json"] = digest(directory / "manifest.json")
    progress_path = evidence / "cohort.json"
    progress = json.loads(progress_path.read_text()) if progress_path.exists() else {"users": {}}
    phases_path = evidence / "qe-phases.json"
    phases = json.loads(phases_path.read_text()) if phases_path.exists() else None
    personas = json.loads((ROOT / "tests/local_cohort/personas-v1.json").read_text())
    source_compatible = all(
        (ROOT / n).is_file() and digest(ROOT / n) == sha
        for n, sha in manifest["fingerprint"]["files"].items()
    )
    rows = []
    for persona in personas:
        identity = persona["id"]
        selector = "tests/local_cohort/test_journeys.py::test_eight_interactions[" + identity + "]"
        steps = progress.get("users", {}).get(identity, {}).get("steps", [])
        native = [p for p in (phases or {}).get("phases", []) if p["nodeid"] == selector]
        executed = any(p["when"] == "call" for p in native)
        execution = (
            "FAIL"
            if any(p["outcome"] == "failed" for p in native)
            else "SKIP"
            if any(p["outcome"] == "skipped" for p in native)
            else "PASS"
            if {p["when"] for p in native if p["outcome"] == "passed"}
            == {"setup", "call", "teardown"}
            else "NOT_RUN"
        )
        rows.append(
            {
                "persona_id": identity,
                "scenario_id": "SCN-COHORT-" + identity + "@v1",
                "journey_id": "JRN-COHORT-" + identity + "@v1",
                "selector": selector,
                "execution": execution,
                "call_executed": executed,
                "completed_interactions": sum(s["outcome"] == "PASS" for s in steps),
                "attempted_interactions": len(steps),
                "steps": steps,
                "initial_controls": persona["controls"],
                "functional_scope": (
                    "Bounded assertions in the selector only; incomplete steps are not passes"
                ),
                "semantic_adequacy": "NOT_ASSESSED",
                "longitudinal_benefit": "NOT_ASSESSED",
                "acceptance": "NO_DECISION",
            }
        )
    native_junit = None
    path = evidence / "qe-junit.xml"
    if path.exists():
        if path.stat().st_size > 10_000_000 or b"<!" in path.read_bytes():
            raise ValueError("Unsafe or oversized JUnit")
        suite = ET.fromstring(path.read_bytes()).find("testsuite")
        if suite is not None:
            native_junit = dict(suite.attrib)
    return {
        "version": "qe-eight-user-cohort-v1",
        "issue": 99,
        "integration_reference": "5f1950ca7401dcfb327aab5e797eab12499c02c0",
        "predecessor": "413a1b6f345b37b24fddfd5f3149e975943c8362",
        "run_id": manifest["run"],
        "environment": "OWNED_DISPOSABLE_TEST",
        "raw_directory": str(directory),
        "source": manifest["fingerprint"],
        "source_content_compatible_at_report": source_compatible,
        "images": manifest["images"],
        "lifecycle_state": manifest["state"],
        "native_test_result": manifest.get("test_result", "NOT_RUN"),
        "restart_result": manifest.get("restart_test_result", "NOT_RUN"),
        "browser_result": manifest.get("browser_result", "NOT_RUN"),
        "artifact_sha256": artifacts,
        "native_junit": native_junit,
        "execution_totals": dict(Counter(r["execution"] for r in rows)),
        "completed_interactions": sum(r["completed_interactions"] for r in rows),
        "attempted_interactions": sum(r["attempted_interactions"] for r in rows),
        "users": rows,
        "registry_sha256": digest(ROOT / "docs/quality/registry-v0.1.json"),
        "nfr_sha256": digest(ROOT / "docs/quality/nfr-v0.1.json"),
        "interpretation": (
            "Issue91 provenance plus Issue96 native phase plugin. "
            "This is not the UNIT-only importer eligibility contract. "
            "A completed interaction is an asserted session, not a HTTP-request count. "
            "No semantic or acceptance inference."
        ),
        "iam": "OUT_OF_SCOPE: no emails, OTP or real accounts",
        "spend": {
            "paid_model_calls": 0,
            "external_search_calls": 0,
            "hosted_ci_runs": 0,
            "note": "Fixture usage and programme dollars are synthetic accounting only.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = summarize(args.directory)
    args.output.write_bytes((json.dumps(value, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                "run_id": value["run_id"],
                "execution_totals": value["execution_totals"],
                "completed_interactions": value["completed_interactions"],
            }
        )
    )


if __name__ == "__main__":
    main()
