"""Offline evidence/proposal scope checks; never authenticates or dispatches."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def verify() -> None:
    folder = ROOT / "authorization-repair-20261011"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        data = (folder / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == checksum, name
        assert b"accessToken" not in data and b"Bearer " not in data
        assert b"@gmail.com" not in data and b"onmicrosoft.com" not in data
    diagnostic = json.loads((folder / "diagnostic.json").read_text("utf-8"))
    records = diagnostic["records"]
    assert [r["response"]["status"] for r in records] == [200, 404]
    assert all(r["request"]["method"] == "GET" for r in records)
    assert len(records[0]["response"]["body"]["value"]) == 1
    assert not records[0]["response"]["body"].get("nextLink")
    owner = records[0]["response"]["body"]["value"][0]["properties"]
    assert owner["roleDefinitionId"].endswith("8e3af657-a8ff-443c-a75c-2fe8c4bcb635")
    assert owner["principalType"] == "User"
    assert diagnostic["sameArmSearchPrincipal"] and not diagnostic["inheritedDataRoleFound"]
    assert diagnostic["tokenAudience"] == "https://search.azure.com/"
    plan = json.loads((folder / "role-plan.json").read_text("utf-8"))
    assert (
        hashlib.sha256(canonical(plan)).hexdigest()
        == (folder / "role-plan.sha256").read_text("utf-8").strip()
    )
    previous = json.loads((ROOT / "fresh-lifecycle-20261011/fresh-plan.json").read_text("utf-8"))
    for before, after in zip(previous["operations"][3:13], plan["operations"][3:13], strict=True):
        assert before["id"] == after["id"]
        assert before["body"] == after["body"]
        assert before["bodySha256"] == after["bodySha256"]
    assert plan["region"] == "japaneast" and plan["fallback"] == "NONE"
    assert plan["principalId"] is plan["subscriptionId"] is plan["tenantId"] is None
    assert plan["authorizedMicroUsd"] == 0
    assert plan["operationalTargetMicroUsd"] == 5_000_000
    assert plan["rolePropagationWaitSeconds"] == 300
    assert len(plan["operations"]) == 33
    assert sum(o["maxAttempts"] for o in plan["operations"]) == plan["maxHttpRequests"] == 41
    for operation in plan["operations"][26:]:
        assert (
            "https://management.azure.com" + plan["serviceResourceIdTemplate"]
            in operation["urlTemplate"]
        )
        assert operation["maxAttempts"] == 1
        assert hashlib.sha256(canonical(operation["body"])).hexdigest() == operation["bodySha256"]
    grant = next(o for o in plan["operations"] if o["id"] == "role-create")
    assert grant["body"]["properties"]["principalId"] == "{principalId}"
    assert grant["body"]["properties"]["roleDefinitionId"].endswith(
        "8ebe5a00-799e-43f5-93ac-243d3dce84a7"
    )
    attempt = json.loads((folder / "role-attempt.json").read_text("utf-8"))
    assert attempt["approvalStatus"] == manifest["approvalStatus"] == "PENDING_SCOPED_ROLE"
    assert (
        manifest["readOnlyDiagnosticRequests"] == 2 and manifest["lifecycleRequestsDispatched"] == 0
    )
    print("Verified 2 read-only diagnostic calls and pending 41-request scoped role proposal.")


if __name__ == "__main__":
    verify()
