"""Offline integrity of positive indexing/Search and rejected retrieval evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def verify() -> None:
    folder = ROOT / "role-execution-20261011"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        data = (folder / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == checksum
        assert b"Bearer " not in data and b"accessToken" not in data
        assert b"@gmail.com" not in data and b"onmicrosoft.com" not in data
    result = json.loads((folder / "execution.json").read_text("utf-8"))
    records = result["records"]
    plan = json.loads((ROOT / "authorization-repair-20261011/role-plan.json").read_text("utf-8"))
    operations = {o["id"]: o for o in plan["operations"]}
    for record in records:
        request = record["request"]
        operation = operations[request["id"]]
        assert request["method"] == operation["method"]
        assert request["url"] == operation["urlTemplate"]
        assert request["body"] == operation["body"]
        if request["id"] != "role-create":
            assert request["bodySha256"] == operation["bodySha256"]
    by_name = {r["operation"].removeprefix("free:"): r for r in records}
    uploaded = by_name["upload-six"]["response"]
    assert uploaded["status"] == 200
    documents = uploaded["body"]["value"]
    assert {d["key"] for d in documents} == {f"atlas-{n:03}" for n in range(1, 7)}
    assert all(d["status"] is True and d["statusCode"] == 201 for d in documents)
    for query, hits in (("lexical", 5), ("vector", 3), ("hybrid", 3), ("semantic", 3)):
        response = by_name["query-" + query]["response"]
        assert response["status"] == 200 and len(response["body"]["value"]) == hits
    semantic = by_name["query-semantic"]["response"]["body"]
    assert semantic["@search.answers"] == []
    assert all("@search.rerankerScore" in h and h["@search.captions"] for h in semantic["value"])
    for name in ("create-index", "create-source", "create-kb", "role-create"):
        assert by_name[name]["response"]["status"] == 201
    role = by_name["role-verify"]["response"]["body"]
    assert role["properties"]["principalId"] == "{principalId}"
    assert role["properties"]["scope"] == plan["serviceResourceIdTemplate"]
    assert role["name"] == plan["roleAssignmentName"]
    retrieval = by_name["retrieve-one"]["response"]
    assert retrieval["status"] == 400
    assert retrieval["body"]["error"]["code"] == "InvalidRequestParameter"
    assert "greater than 5000" in retrieval["body"]["error"]["message"]
    assert "retrieve-two" not in by_name and not result["basketComplete"]
    for name in (
        "check-absent-knowledgebases",
        "check-absent-knowledgesources",
        "check-absent-indexes",
        "role-absent",
        "check-service-absent",
        "check-owned-group-absent",
    ):
        assert by_name[name]["response"]["status"] == 404
    assert by_name["inventory-owned-group"]["response"]["body"] == {"value": []}
    assert result["roleAbsent"] and result["serviceAbsent"] and result["groupAbsent"]
    assert result["cleanupErrors"] == []
    assert len(records) == result["lifecycleScopedRestRequests"] == 33
    assert (
        result["combinedScopedRestRequests"] == 34 < result["combinedMaxScopedRestRequests"] == 41
    )
    assert result["searchCalls"] == 4 and result["retrieveCalls"] == 1
    assert result["nominalSearchCostUsd"] == 0
    proposal = ROOT / "retrieval-revision-20261011"
    revised = json.loads((proposal / "retrieval-plan.json").read_text("utf-8"))
    original = json.loads(
        (ROOT / "execution-prerequisites-20261011/execution-plan.json").read_text("utf-8")
    )
    for before, after in zip(
        original["operations"][3:13], revised["operations"][3:13], strict=True
    ):
        expected = dict(before["body"])
        if before["id"] in ("retrieve-one", "retrieve-two"):
            assert expected["maxOutputSizeInTokens"] == 1000
            expected["maxOutputSizeInTokens"] = 6000
        assert expected == after["body"]
    print(
        "Verified six documents/four Search modes, scoped role and cleanup; "
        "retrieval 400 gap preserved."
    )


if __name__ == "__main__":
    verify()
