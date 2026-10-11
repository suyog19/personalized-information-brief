"""Offline integrity of the pending fresh Free-only lifecycle and unchanged basket."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def verify() -> None:
    folder = ROOT / "fresh-lifecycle-20261011"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == checksum, name
    plan = json.loads((folder / "fresh-plan.json").read_text("utf-8"))
    record = json.loads((folder / "fresh-attempt.json").read_text("utf-8"))
    assert digest(plan) == (folder / "fresh-plan.sha256").read_text("utf-8").strip()
    assert record["planSha256"] == digest(plan)
    original = json.loads(
        (ROOT / "execution-prerequisites-20261011/execution-plan.json").read_text("utf-8")
    )
    assert plan["originalPlanSha256"] == digest(original)
    previous = {o["id"]: o for o in original["operations"]}
    assert plan["serviceName"] != original["serviceName"]
    assert plan["serviceName"] == "pib-atlas-ms-f0-" + plan["attemptId"]
    assert record["attemptId"] == plan["attemptId"]
    assert plan["fallback"] == "NONE" and record["serviceCreateAttempts"] == 1
    assert plan["region"] == "japaneast" and plan["authorizedMicroUsd"] == 0
    assert plan["subscriptionId"] is None and plan["tenantId"] is None
    assert len(plan["operations"]) == 26
    assert sum(o["maxAttempts"] for o in plan["operations"]) == 34
    for operation in plan["operations"]:
        assert digest(operation["body"]) == operation["bodySha256"]
        if operation["method"] != "GET":
            assert operation["maxAttempts"] == 1
    for operation in plan["operations"][3:13]:
        assert operation["body"] == previous[operation["id"]]["body"]
        assert operation["bodySha256"] == previous[operation["id"]]["bodySha256"]
    create = next(o["body"] for o in plan["operations"] if o["id"] == "create-service")
    assert create["sku"] == {"name": "free"}
    assert create["properties"] == {
        "semanticSearch": "free",
        "knowledgeRetrieval": "free",
        "disableLocalAuth": True,
    }
    assert record["approval"].startswith("PENDING")
    print(
        "Verified pending fresh Free-only lifecycle: 26 operations / 34 requests; basket unchanged."
    )


if __name__ == "__main__":
    verify()
