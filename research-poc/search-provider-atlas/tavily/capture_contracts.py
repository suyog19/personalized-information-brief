"""Reproduce structural main schema only after verifying the captured public source hash."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from controls import digest

ROOT = Path(__file__).resolve().parent


def structural(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: structural(v)
            for k, v in value.items()
            if k
            not in {
                "description",
                "summary",
                "example",
                "examples",
                "externalDocs",
                "x-codeSamples",
            }
        }
    if isinstance(value, list):
        return [structural(v) for v in value]
    return value


def main() -> None:
    frozen = json.loads((ROOT / "schemas/rest-contracts.json").read_bytes())
    filename = digest(frozen["source_url"].encode())
    original = ROOT / ".local" / filename
    if not original.exists():
        original = ROOT / ".local/reproduced-public" / filename
    raw = original.read_bytes()
    if digest(raw) != frozen["source_sha256"]:
        raise ValueError("source drift: do not overwrite historical contract")
    result = structural(json.loads(raw))
    if result != frozen["specification"]:
        raise ValueError("structural projection mismatch")
    output = ROOT / ".local/reproduced-contract.json"
    with output.open("xb") as stream:
        stream.write((json.dumps(result, indent=2) + "\n").encode())
    print("Frozen main functional contract reproduced without repairs")


if __name__ == "__main__":
    main()
