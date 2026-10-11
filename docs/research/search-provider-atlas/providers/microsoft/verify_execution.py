"""Offline integrity and scope checks for sanitized actual ARM execution evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "execution-20261011"


def verify() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        data = (ROOT / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == checksum, name
        assert b"@gmail.com" not in data and b"onmicrosoft.com" not in data
        assert b"accessToken" not in data and b"Bearer " not in data
        value = json.loads(data)
        for record in value.get("records", []):
            request = record["request"]["request"]
            assert request["url"].startswith("https://management.azure.com/")
            assert "/subscriptions/{subscriptionId}/" in request["url"]
            assert "-f0-a7f31c9b" in request["url"]
    initial = json.loads((ROOT / "initial.json").read_text("utf-8"))
    recovery = json.loads((ROOT / "recovery.json").read_text("utf-8"))
    assert len(initial["records"]) == 7 and len(recovery["records"]) == 5
    for run in (initial, recovery):
        assert run["dataPlaneCalls"] == run["basicCalls"] == run["createdChildResources"] == 0
        assert run["serviceAbsenceConfirmed"] is True
        assert run["records"][-1]["response"]["status"] == 404
    assert initial["records"][3]["response"]["status"] == 201
    assert initial["records"][4]["response"]["body"]["location"] == "Japan East"
    assert recovery["records"][2]["response"]["status"] == 400
    assert recovery["records"][2]["response"]["body"]["error"]["code"] == "ServiceNameUnavailable"
    audit = json.loads((ROOT / "owned-group-audit.json").read_text("utf-8"))
    assert audit["status"] == 200 and audit["response"]["value"] == []
    assert not audit["response"].get("nextLink")
    assert manifest["combinedScopedRestRequests"] == 13 < manifest["maxRestRequests"] == 34
    original = ROOT.parent / "execution-prerequisites-20261011" / "execution-plan.sha256"
    assert original.read_text("utf-8").strip() == manifest["immutableOriginalFreePlanSha256"]
    print(
        "Verified 12 ARM experiment requests + 1 scoped cleanup audit; no data-plane evidence."
    )


if __name__ == "__main__":
    verify()
