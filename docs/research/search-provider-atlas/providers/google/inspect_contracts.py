"""Deterministic offline inventory of preserved public discovery specifications."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent / "evidence-20261012"


def methods(node: dict[str, Any]) -> list[dict[str, Any]]:
    result = list(node.get("methods", {}).values())
    for child in node.get("resources", {}).values():
        result.extend(methods(child))
    return result


def main() -> None:
    inventory = []
    lines = ["# Preserved REST operation inventory", "", "SRC only; no service invocation.", ""]
    paths = sorted(ROOT.glob("discovery--*.json")) + [
        ROOT / "generativelanguage-v1beta-public-discovery.json"
    ]
    for path in paths:
        spec = json.loads(path.read_bytes())
        ops = methods(spec)
        schemas = spec.get("schemas", {})
        inventory.append(
            {
                "file": path.name,
                "version": spec["version"],
                "revision": spec.get("revision"),
                "operations": ops,
                "schema_count": len(schemas),
            }
        )
        lines.extend(
            [
                f"## {spec['name']} {spec['version']}",
                "",
                "| Method | Path | Request | Response |",
                "| --- | --- | --- | --- |",
            ]
        )
        for op in sorted(ops, key=lambda item: item["id"]):
            lines.append(
                f"| {op['httpMethod']} | `{op['path']}` | "
                f"{op.get('request', {}).get('$ref', '-')} | "
                f"{op.get('response', {}).get('$ref', '-')} |"
            )
        lines.append("")
    (ROOT / "operations.json").write_text(
        json.dumps(inventory, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (ROOT / "operations.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"{sum(len(item['operations']) for item in inventory)} preserved operations")


def verify() -> None:
    # A rehashed working-tree manifest must not conceal historical evidence edits.
    prefix = "docs/research/search-provider-atlas/providers/google"
    historical = "ff3006220c71c31e1c9672b3f64c55be23e5c257"
    repo = ROOT.parents[5]
    for relative in [
        "evidence-20261012/integrity.json",
        "readiness-20261012/integrity.json",
        "execution-20261012-v3/manifest.json",
    ]:
        original = subprocess.check_output(
            ["git", "show", f"{historical}:{prefix}/{relative}"], cwd=repo
        )
        if (ROOT.parent / relative).read_bytes() != original:
            raise ValueError(f"historical manifest changed: {relative}")
    manifest = json.loads((ROOT / "integrity.json").read_bytes())
    actual = {p.name for p in ROOT.iterdir() if p.is_file() and p.name != "integrity.json"}
    if actual != set(manifest):
        raise ValueError("unmanifested/missing artifact")
    for name, expected in manifest.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"integrity: {name}")
    revisions = json.loads((ROOT / "revisions.json").read_bytes())
    for item in revisions.values():
        if len(item["commit"]) != 40:
            raise ValueError("unpinned source")
    for item in json.loads((ROOT / "source-files.json").read_bytes()):
        if item["level"] == "SRC":
            if manifest[item["path"]] != item["sha256"]:
                raise ValueError("source hash linkage")
    readiness = ROOT.parent / "readiness-20261012"
    if readiness.exists():
        checksums = json.loads((readiness / "integrity.json").read_bytes())
        names = {p.name for p in readiness.iterdir() if p.is_file() and p.name != "integrity.json"}
        if names != set(checksums):
            raise ValueError("readiness membership drift")
        for name, expected in checksums.items():
            if hashlib.sha256((readiness / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"readiness integrity: {name}")
        setup = json.loads((readiness / "setup-metadata.json").read_bytes())
        if setup["credential_value_published"] or setup["provider_workload_calls"] != 0:
            raise ValueError("credential disclosure or unauthorized workload record")
    execution = ROOT.parent / "execution-20261012-v3"
    if execution.exists():
        captured = json.loads((execution / "manifest.json").read_bytes())
        names = {p.name for p in execution.iterdir() if p.is_file()} - {"manifest.json"}
        if names != set(captured["files"]) or captured["level"] != "EXECUTED":
            raise ValueError("execution membership/level drift")
        for name, expected in captured["files"].items():
            if hashlib.sha256((execution / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"execution integrity: {name}")
        settled = json.loads((execution / "reconciliation.json").read_bytes())
        if settled["source_ledger_head"] != captured["source_ledger_head"]:
            raise ValueError("execution source ledger linkage")
    closure = ROOT.parent / "closure-20261012"
    if closure.exists():
        frozen = json.loads((closure / "integrity.json").read_bytes())
        final_names = {
            "14-google-final-capability-matrix-v1.md",
            "15-google-execution-reconciliation-v1.md",
            "16-google-remaining-gaps-and-rights-v1.md",
            "17-google-first-pass-closure-report-v1.md",
        }
        actual = final_names | {
            str(p.relative_to(ROOT.parent)).replace("\\", "/")
            for p in closure.iterdir()
            if p.is_file() and p.name != "integrity.json"
        }
        if actual != set(frozen):
            raise ValueError("final closure membership drift")
        for name, expected in frozen.items():
            path = (ROOT.parent / name).resolve()
            if not path.is_relative_to(ROOT.parent.resolve()):
                raise ValueError("escaping closure artifact")
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"final closure integrity: {name}")
        sdk = json.loads((closure / "antigravity-source-audit.json").read_bytes())
        if len(sdk["commit"]) != 40:
            raise ValueError("unpinned Antigravity source")
        for item in sdk["files"]:
            if frozen["closure-20261012/" + item["artifact"]] != item["sha256"]:
                raise ValueError("Antigravity source linkage")
    for page in ROOT.parent.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            if not (page.parent / target.split("#")[0]).exists():
                raise ValueError(f"broken documentation link: {page.name}: {target}")
    print("Google documentation/source and actual execution projection integrity verified")


if __name__ == "__main__":
    import sys

    if "--verify" in sys.argv:
        verify()
    else:
        main()
