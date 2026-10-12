"""Check immutable source/catalog/evidence integrity and scan for credential patterns."""

from __future__ import annotations

import json
import re
from pathlib import Path

from controls import digest
from evidence import verify_bundle
from recovery import validate_activation
from validate_plan import validate

ROOT = Path(__file__).resolve().parent


def main() -> None:
    index = json.loads((ROOT / "artifact-index.json").read_bytes())
    for relative, expected in index.items():
        path = ROOT / relative
        if not path.resolve().is_relative_to(ROOT) or digest(path.read_bytes()) != expected:
            raise ValueError(f"artifact integrity failure: {relative}")
    spec = json.loads((ROOT / "schemas/rest-contracts.json").read_bytes())["specification"]
    assert len(spec["paths"]) == 10
    for profile in ("fixture-key", "keyless"):
        catalog = json.loads((ROOT / "schemas" / f"mcp-local-{profile}.json").read_bytes())
        assert catalog["network"] == "denied" and catalog["evidence_level"] == "DISCOVERED"
        transcript = catalog["transcript"]
        assert [item["request"]["method"] for item in transcript] == [
            "initialize",
            "notifications/initialized",
            "tools/list",
        ]
        assert transcript[0]["response"]["result"]["serverInfo"]["version"] == "0.2.22"
        assert len(transcript[-1]["response"]["result"]["tools"]) == 5
    for directory in (ROOT / "evidence").glob("*/manifest.json"):
        verify_bundle(directory.parent)
    # Pattern scan only; no environment/registry credential reads. It is not a PII proof.
    for relative in index:
        raw = (ROOT / relative).read_text(encoding="utf-8")
        if re.search(r"tvly-[A-Za-z0-9_-]{16,}|Bearer\s+(?!\[|<|Windows)[A-Za-z0-9_-]{24,}", raw):
            raise ValueError(f"possible credential: {relative}")
    print(
        json.dumps(
            {
                "artifacts": len(index),
                "plan": validate(),
                "recovery": validate_activation(ROOT),
                "provider_executions": 0,
            }
        )
    )


if __name__ == "__main__":
    main()
