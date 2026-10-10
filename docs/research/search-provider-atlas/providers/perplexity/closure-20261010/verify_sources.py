"""Verify the public closure snapshot offline; never access credentials or network."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def verify() -> dict[str, int | str]:
    root = Path(__file__).resolve().parent
    index = json.loads((root / "integrity.json").read_text(encoding="utf-8"))
    expected = set(index["files"])
    actual = {p.name for p in root.iterdir() if p.is_file()} - {"integrity.json"}
    if actual != expected:
        raise ValueError("snapshot inventory mismatch")
    for name, checksum in index["files"].items():
        if Path(name).name != name:
            raise ValueError("unsafe snapshot path")
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f"snapshot integrity mismatch: {name}")
    records = json.loads((root / "sources.json").read_text(encoding="utf-8"))["sources"]
    definitions = 0
    for record in records:
        if record["label"] not in {"DOC", "UNVERIFIED"}:
            raise ValueError("incorrect documentation evidence label")
        if "functional_file" not in record:
            continue
        path = record["functional_file"]
        if path not in expected:
            raise ValueError("unindexed functional source")
        if index["files"][path] != record["functional_sha256"]:
            raise ValueError("functional source hash mismatch")
        schema = json.loads((root / path).read_text(encoding="utf-8"))
        if not schema.get("openapi") or not schema.get("paths"):
            raise ValueError("invalid functional OpenAPI projection")
        definitions += 1
    return {"status": "VERIFIED_OFFLINE", "files": len(expected), "specs": definitions}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
