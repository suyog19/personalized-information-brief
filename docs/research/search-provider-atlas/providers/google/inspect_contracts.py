"""Deterministic offline inventory of preserved public discovery specifications."""

from __future__ import annotations

import hashlib
import json
import re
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
    for page in ROOT.parent.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            if not (page.parent / target.split("#")[0]).exists():
                raise ValueError(f"broken documentation link: {page.name}: {target}")
    print("Google documentation/source integrity verified; no execution evidence")


if __name__ == "__main__":
    import sys

    if "--verify" in sys.argv:
        verify()
    else:
        main()
