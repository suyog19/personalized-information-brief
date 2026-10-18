"""Bounded local JUnit evidence capture/import. No acceptance or workbook writes."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import uuid4
from xml.etree import ElementTree as ET

from jsonschema import Draft202012Validator

from scripts.quality.traceability import ROOT, digest, local_path, validate

REGISTRY = "docs/quality/registry-v0.1.json"
VERSION = "qe-execution-v1"


def encoded(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root)


def source(root: Path) -> dict[str, Any]:
    # Hash relevant source/configuration, including untracked additions, without exporting content.
    names = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    files = {}
    for name in sorted(set(names.decode().split("\0")) - {""}):
        if name.startswith(
            ("src/", "tests/", "scripts/", "migrations/", "infra/", "docs/quality/schemas/")
        ) or (name in {"pyproject.toml", "conftest.py"} or name.startswith("requirements")):
            path = local_path(root, name)
            files[name] = digest(path) if path.is_file() else "DELETED"
    return {
        "revision": git(root, "rev-parse", "HEAD").decode().strip(),
        "dirty": bool(git(root, "status", "--porcelain")),
        "status_sha256": sha(git(root, "status", "--porcelain=v1", "-z")),
        "patch_sha256": sha(git(root, "diff", "HEAD", "--binary")),
        "files": files,
        "context_sha256": sha(encoded(files)),
    }


def registry(root: Path) -> dict[str, Any]:
    checked = validate(root)
    if not checked["valid"]:
        raise ValueError("invalid/stale registry: " + "; ".join(checked["errors"]))
    return cast(dict[str, Any], json.loads((root / REGISTRY).read_text(encoding="utf-8")))


def timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("timestamp requires timezone")
    return parsed


def capture(root: Path, output: Path, mapping_ids: list[str]) -> Path:
    if sys.version_info[:2] != (3, 11):
        raise ValueError("Python 3.11 required")
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError("raw execution artifacts must be outside the checkout")
    r = registry(root)
    mappings = {m["id"]: m for m in r["mappings"]}
    chosen = [mappings[mid] for mid in mapping_ids]
    if not chosen or len(set(mapping_ids)) != len(mapping_ids):
        raise ValueError("nonempty unique mapping IDs required")
    if any(m["level"] != "UNIT" or m["kind"] != "DETERMINISTIC" for m in chosen):
        raise ValueError("capture supports mapped deterministic UNIT tests only")
    output.mkdir(parents=True, exist_ok=False)
    before = source(root)
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "scripts.quality.pytest_receipt",
        "-p",
        "no:cacheprovider",
        "-o",
        "junit_family=xunit2",
        "--junitxml=" + str(output / "junit.xml"),
        *[m["path"] + "::" + m["selector"] for m in chosen],
    ]
    started = datetime.now(UTC).isoformat()
    env = dict(os.environ, PII_QE_PHASES=str(output / "phases.json"))
    with (output / "pytest.log").open("wb") as log:
        try:
            result = subprocess.run(
                command, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180
            )
            exit_code = result.returncode
        except subprocess.TimeoutExpired:
            exit_code = 124  # Preserve incomplete artifacts; importer must quarantine this run.
    receipt = {
        "version": VERSION,
        "run_id": uuid4().hex,
        "started_at": started,
        "finished_at": datetime.now(UTC).isoformat(),
        "source": before,
        "source_stable": before == source(root),
        "registry_sha256": digest(root / REGISTRY),
        "mapping_ids": mapping_ids,
        "command": ["python", *command[1:]],
        "environment": {
            "name": "LOCAL_SYNTHETIC_UNIT",
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                n: importlib.metadata.version(n) for n in ("pytest", "pydantic", "jsonschema")
            },
        },
        "profile": "TARGETED_DETERMINISTIC_UNIT",
        "exit_code": exit_code,
        "artifacts": {
            n: digest(output / n)
            for n in ("junit.xml", "phases.json", "pytest.log")
            if (output / n).is_file()
        },
    }
    target = output / "receipt.json"
    target.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return target


def import_run(root: Path, receipt_path: Path, revision: str) -> dict[str, Any]:
    """Quarantine a whole ambiguous run; unmapped cases remain visible without coverage."""
    result: dict[str, Any] = {
        "eligible": False,
        "results": [],
        "errors": [],
        "receipt_ref": receipt_path.as_uri(),
    }
    try:
        r = registry(root)
        p = json.loads(receipt_path.read_text(encoding="utf-8"))
        schema = json.loads((root / "docs/quality/schemas/execution-v1.schema.json").read_text())
        errors = list(Draft202012Validator(schema).iter_errors(p))
        if errors:
            raise ValueError("invalid provenance schema: " + errors[0].message)
        result["receipt_sha256"] = digest(receipt_path)
        result["run"] = p
        if p["version"] != VERSION or not re.fullmatch(r"[a-f0-9]{32}", p["run_id"]):
            raise ValueError("invalid run identity/version")
        if timestamp(p["finished_at"]) < timestamp(p["started_at"]):
            raise ValueError("invalid time interval")
        if timestamp(p["finished_at"]) > datetime.now(UTC):
            raise ValueError("future execution")
        if p["source"]["revision"] != revision or not re.fullmatch(r"[a-f0-9]{40}", revision):
            raise ValueError("incompatible source revision")
        current = source(root)
        if p["source"]["files"] != current["files"] or p["source"]["context_sha256"] != sha(
            encoded(current["files"])
        ):
            raise ValueError("incompatible source/patch content")
        for key in ("patch_sha256", "status_sha256"):
            if not re.fullmatch(r"[a-f0-9]{64}", p["source"][key]):
                raise ValueError("missing patch provenance")
        if type(p["source"]["dirty"]) is not bool or p["source_stable"] is not True:
            raise ValueError("source changed during execution")
        if p["registry_sha256"] != digest(root / REGISTRY):
            raise ValueError("stale mapping registry version")
        if (
            p["profile"] != "TARGETED_DETERMINISTIC_UNIT"
            or p["environment"]["name"] != "LOCAL_SYNTHETIC_UNIT"
            or not p["environment"]["python"].startswith("3.11.")
            or not p["environment"]["platform"]
            or not p["environment"]["packages"]
            or not p["command"]
        ):
            raise ValueError("missing/incompatible environment/profile")
        for name in ("junit.xml", "phases.json", "pytest.log"):
            if p["artifacts"][name] != digest(receipt_path.parent / name):
                raise ValueError("artifact digest mismatch")
        phases = json.loads((receipt_path.parent / "phases.json").read_text(encoding="utf-8"))
        collected = phases["collected"]
        if not collected or len(set(collected)) != len(collected):
            raise ValueError("empty/ambiguous collection")
        if any(
            x["nodeid"] not in collected
            or x["when"] not in {"setup", "call", "teardown"}
            or x["outcome"] not in {"passed", "failed", "skipped"}
            for x in phases["phases"]
        ):
            raise ValueError("invalid execution phase")
        if p["exit_code"] != phases["exit_code"] or p["exit_code"] not in (0, 1):
            raise ValueError("incomplete/invalid pytest session")
        mappings = {m["id"]: m for m in r["mappings"]}
        selected = p["mapping_ids"]
        if not selected or len(selected) != len(set(selected)) or set(selected) - mappings.keys():
            raise ValueError("unknown/duplicate selected mappings")
        xml = (receipt_path.parent / "junit.xml").read_bytes()
        if len(xml) > 10_000_000:
            raise ValueError("JUnit report exceeds bounded importer size")
        if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
            raise ValueError("XML declarations prohibited")
        tree = ET.fromstring(xml)
        if tree.tag != "testsuites" or len(tree) != 1 or tree[0].tag != "testsuite":
            raise ValueError("one pytest testsuite required")
        suite = tree[0]
        cases = suite.findall("testcase")
        if int(suite.attrib["tests"]) != len(cases) or not cases:
            raise ValueError("inconsistent test totals")
        seen = set()
        for case in cases:
            if any(
                child.tag
                not in {"properties", "failure", "error", "skipped", "system-out", "system-err"}
                for child in case
            ):
                raise ValueError("invalid JUnit testcase element")
            ids = [
                v.get("value")
                for v in case.findall("properties/property")
                if v.get("name") == "qe_nodeid"
            ]
            if len(ids) != 1 or ids[0] not in collected or ids[0] in seen:
                raise ValueError("missing/ambiguous exact node ID")
            node = ids[0]
            if not isinstance(node, str):
                raise ValueError("missing exact node ID")
            seen.add(node)
            outcomes = [x.tag for x in case if x.tag in {"failure", "error", "skipped"}]
            if len(outcomes) > 1:
                raise ValueError("ambiguous testcase outcome")
            outcome = {"failure": "FAIL", "error": "ERROR", "skipped": "SKIP"}.get(
                outcomes[0] if outcomes else "", "PASS"
            )
            duration = float(case.attrib["time"])
            if not math.isfinite(duration) or duration < 0:
                raise ValueError("invalid duration")
            calls = [x for x in phases["phases"] if x["nodeid"] == node]
            if len({x["when"] for x in calls}) != len(calls):
                raise ValueError("duplicate execution phase")
            expected = (
                "ERROR"
                if any(x["outcome"] == "failed" and x["when"] != "call" for x in calls)
                else "FAIL"
                if any(x["outcome"] == "failed" for x in calls)
                else "SKIP"
                if any(x["outcome"] == "skipped" for x in calls)
                else "PASS"
            )
            if (
                outcome != expected
                or not calls
                or (
                    outcome == "PASS"
                    and {x["when"] for x in calls if x["outcome"] == "passed"}
                    != {"setup", "call", "teardown"}
                )
            ):
                raise ValueError("outcome not supported by execution phases")
            matches = [
                m
                for m in mappings.values()
                if node == m["path"] + "::" + m["selector"]
                or (node.startswith(m["path"] + "::" + m["selector"] + "[") and node.endswith("]"))
            ]
            if len(matches) > 1:
                raise ValueError("ambiguous selector mapping")
            m = matches[0] if matches else None
            if m and (m["id"] not in selected or m["level"] != "UNIT"):
                raise ValueError("case outside declared mapping/profile")
            result["results"].append(
                {
                    "nodeid": node,
                    "outcome": outcome,
                    "duration_seconds": duration,
                    "call_executed": any(x["when"] == "call" for x in calls),
                    "mapping_id": m["id"] if m else None,
                    "mapping_version": p["registry_sha256"],
                    "mapping_sha256": sha(encoded(m)) if m else None,
                    "scenario_ids": m["scenario_ids"] if m else [],
                    "behavior_ids": m["behavior_ids"] if m else [],
                    "contributes": bool(m and m["coverage_role"] == "SCENARIO_CONTRIBUTION"),
                    "artifact_ref": (receipt_path.parent / "junit.xml").as_uri(),
                    "artifact_sha256": p["artifacts"]["junit.xml"],
                }
            )
        if seen != set(collected):
            raise ValueError("collected cases missing results")
        counts = Counter(x["outcome"] for x in result["results"])
        for key, label in (("failures", "FAIL"), ("errors", "ERROR"), ("skipped", "SKIP")):
            if int(suite.attrib[key]) != counts[label]:
                raise ValueError("inconsistent outcome totals")
        if (p["exit_code"] == 0) != (not (counts["FAIL"] or counts["ERROR"])):
            raise ValueError("exit code contradicts results")
        result["eligible"] = True
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        OSError,
        ET.ParseError,
    ) as exc:
        result["errors"] = [str(exc)]
        result["results"] = []
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("capture")
    run.add_argument("--output", required=True, type=Path)
    run.add_argument("mapping_ids", nargs="+")
    check = sub.add_parser("import")
    check.add_argument("receipt", type=Path)
    check.add_argument("--revision", required=True)
    args = parser.parse_args()
    if args.action == "capture":
        print(capture(ROOT, args.output.resolve(), args.mapping_ids))
    else:
        result = import_run(ROOT, args.receipt.resolve(), args.revision)
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["eligible"] else 1)


if __name__ == "__main__":
    main()
