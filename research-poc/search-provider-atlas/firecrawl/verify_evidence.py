"""Offline artifact checks; no remote refresh or service behavior assumptions."""

from __future__ import annotations

import json
from pathlib import Path

from controls import digest
from discovery import ROOT
from evidence import verify


def verify_index(index: Path) -> None:
    data = json.loads(index.read_bytes())
    for name, checksum in data["files"].items():
        path = ROOT / name
        if not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("artifact path escape")
        if digest(path.read_bytes()) != checksum:
            raise ValueError("artifact integrity failure: " + name)


def main() -> None:
    verify_index(ROOT / "artifact-index.json")
    spec = json.loads((ROOT / "schemas/v2-contracts.json").read_bytes())["specification"]
    operations = json.loads((ROOT / "schemas/operations.json").read_bytes())
    expected = {
        (m.upper(), p)
        for p, v in spec["paths"].items()
        for m in v
        if m in {"get", "post", "put", "patch", "delete"}
    }
    if expected != {(r["method"], r["path"]) for r in operations}:
        raise ValueError("REST operation coverage mismatch")
    for file in (ROOT / "schemas").glob("mcp-local-*.json"):
        data = json.loads(file.read_bytes())
        if data["scope"] != "local STDIO only; not hosted" or data["network"] != "denied":
            raise ValueError("false discovery scope")
        methods = [r["request"]["method"] for r in data["transcript"]]
        if methods != ["initialize", "notifications/initialized", "tools/list"]:
            raise ValueError("method outside offline metadata authorization")
    for bundle in (ROOT / "evidence").glob("*"):
        if bundle.is_dir():
            verify(bundle)
    print(f"Integrity verified; {len(expected)} REST contracts; no Firecrawl execution evidence")


if __name__ == "__main__":
    main()
