"""Verify additive frozen prerequisite artifacts offline, never access accounts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent / "execution-prerequisites-20261011"


def digest(value: Any) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def verify() -> dict[str, int]:
    manifest = json.loads((ROOT / "manifest.json").read_text("utf-8"))
    seen: set[Path] = set()
    for row in manifest:
        path = (ROOT / row["path"]).resolve()
        if not path.is_relative_to(ROOT.resolve()) or path in seen:
            raise ValueError("artifact scope or duplicate")
        seen.add(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("artifact bytes changed")
    plan = json.loads((ROOT / "execution-plan.json").read_text("utf-8"))
    if digest(plan) != (ROOT / "execution-plan.sha256").read_text("utf-8").strip():
        raise ValueError("proposal changed")
    for operation in plan["operations"]:
        if digest(operation["body"]) != operation["bodySha256"]:
            raise ValueError("operation body changed")
    if plan["subscriptionId"] is not None or plan["tenantId"] is not None:
        raise ValueError("unreviewed account binding")
    return {
        "artifacts": len(seen),
        "operations": len(plan["operations"]),
        "max_http_requests": sum(o["maxAttempts"] for o in plan["operations"]),
    }


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
