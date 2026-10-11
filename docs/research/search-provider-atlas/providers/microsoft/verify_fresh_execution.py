"""Offline integrity of the separately approved fresh lifecycle evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def verify() -> None:
    folder = ROOT / "fresh-execution-20261011"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        data = (folder / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == checksum, name
        assert b"@gmail.com" not in data and b"onmicrosoft.com" not in data
        assert b"Bearer " not in data and b"accessToken" not in data
    execution = json.loads((folder / "execution.json").read_text("utf-8"))
    records = execution["records"]
    expected = [
        ("preflight-create-rg", 404),
        ("preflight-create-service", 404),
        ("create-rg", 201),
        ("create-service", 201),
        ("verify-service", 200),
        ("verify-service", 200),
        ("create-index", 201),
        ("upload-six", 403),
        ("delete-indexes", 204),
        ("check-absent-indexes", 404),
        ("delete-service", 200),
        ("check-service-absent", 404),
        ("inventory-owned-group", 200),
        ("delete-owned-group", 202),
        ("check-owned-group-absent", 200),
        ("check-owned-group-absent", 404),
    ]
    assert [
        (r["operation"].removeprefix("free:"), r["response"]["status"]) for r in records
    ] == expected
    plan = json.loads((ROOT / "fresh-lifecycle-20261011/fresh-plan.json").read_text("utf-8"))
    operations = {o["id"]: o for o in plan["operations"]}
    for record in records:
        request = record["request"]
        operation = operations[request["id"]]
        assert request["method"] == operation["method"]
        assert request["urlTemplate"] == operation["urlTemplate"]
        assert request["url"] == request["urlTemplate"]
        assert request["body"] == operation["body"]
        assert hashlib.sha256(canonical(request["body"])).hexdigest() == request["bodySha256"]
        assert record["evidence"] == "EXECUTED"
    ready = records[5]["response"]["body"]
    assert ready["sku"]["name"].lower() == "free"
    assert ready["location"] in ("Japan East", "japaneast")
    assert ready["properties"]["provisioningState"].lower() == "succeeded"
    assert ready["properties"]["status"].lower() == "running"
    for field in ("semanticSearch", "knowledgeRetrieval"):
        assert ready["properties"][field].lower() == "free"
    assert ready["properties"]["disableLocalAuth"] is True
    assert len(records[7]["request"]["body"]["value"]) == 6
    assert records[7]["response"]["body"] is None
    assert records[7]["response"]["originalWireLength"] == 0
    assert records[12]["response"]["body"] == {"value": []}
    for field in ("indexAbsenceConfirmed", "serviceAbsenceConfirmed", "groupAbsenceConfirmed"):
        assert execution[field] is True
    for field in (
        "searchCalls",
        "retrieveCalls",
        "basicCalls",
        "roleAssignments",
        "nominalSearchCostUsd",
    ):
        assert execution[field] == 0
    approval = json.loads((folder / "approval-attestation.json").read_text("utf-8"))
    assert (
        approval["approved"]
        and approval["approvalConsumed"]
        and approval["historicalEvidencePreserved"]
    )
    assert approval["expiresAtUnix"] - approval["approvedAtUnix"] == 1800
    assert (
        approval["publicFreshPlanSha256"]
        == (ROOT / "fresh-lifecycle-20261011/fresh-plan.sha256").read_text("utf-8").strip()
    )
    assert (
        manifest["scopedRestRequests"]
        == len(records)
        == 16
        < manifest["maxScopedRestRequests"]
        == 34
    )
    print(
        "Verified 16 fresh Free requests: ready/index accepted, upload 403, "
        "index/service/group absent."
    )


if __name__ == "__main__":
    verify()
