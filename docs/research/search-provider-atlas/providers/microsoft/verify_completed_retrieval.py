"""Offline integrity of completed, authorized Free Search/retrieval evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def verify() -> None:
    folder = ROOT / "retrieval-execution-20261011"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    for name, checksum in manifest["files"].items():
        raw = (folder / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == checksum
        assert all(x not in raw for x in (b"Bearer ", b"accessToken", b"@gmail.com"))
        assert b"onmicrosoft.com" not in raw
    facts = json.loads((folder / "execution.json").read_text("utf-8"))
    approval = json.loads((folder / "approval-attestation.json").read_text("utf-8"))
    plan_folder = ROOT / "retrieval-revision-20261011"
    plan = json.loads((plan_folder / "retrieval-plan.json").read_text("utf-8"))
    checksum = (plan_folder / "retrieval-plan.sha256").read_text().strip()
    assert approval["publicRetrievalPlanSha256"] == checksum
    assert approval["attemptId"] == facts["attemptId"] == plan["attemptId"]
    assert approval["userReply"] == (
        "Approve the 6000-token revision and new scoped-role Free lifecycle"
    )
    assert all(
        approval[k]
        for k in (
            "approved",
            "scopedRoleApproved",
            "retrievalRevisionApproved",
            "approvalConsumed",
            "historicalEvidencePreserved",
        )
    )
    assert approval["expiresAtUnix"] - approval["approvedAtUnix"] == 1800
    operations = {o["id"]: o for o in plan["operations"]}
    records = facts["records"]
    for record in records:
        request = record["request"]
        operation = operations[request["id"]]
        assert request["method"] == operation["method"]
        assert request["url"] == operation["urlTemplate"]
        assert request["body"] == operation["body"]
        if request["id"] != "role-create":
            assert request["bodySha256"] == operation["bodySha256"]
        assert record["evidence"] == "EXECUTED" and record["response"]["error"] is None
    by_name = {r["operation"].removeprefix("free:"): r for r in records}
    for name in ("preflight-create-rg", "preflight-create-service", "role-preflight"):
        assert by_name[name]["response"]["status"] == 404
    assert sum(r["operation"] == "free:create-service" for r in records) == 1
    ready = by_name["verify-service"]["response"]["body"]
    assert ready["sku"]["name"] == "free" and ready["location"] == "Japan East"
    props = ready["properties"]
    assert props["provisioningState"] == "Succeeded" and props["status"] == "running"
    assert props["disableLocalAuth"] and props["semanticSearch"] == "free"
    assert props["knowledgeRetrieval"] == "free"
    uploaded = by_name["upload-six"]["response"]
    assert uploaded["status"] == 200
    documents = uploaded["body"]["value"]
    assert {d["key"] for d in documents} == {f"atlas-{n:03}" for n in range(1, 7)}
    assert all(d["status"] is True and d["statusCode"] == 201 for d in documents)
    for query, count in (("lexical", 5), ("vector", 3), ("hybrid", 3), ("semantic", 3)):
        response = by_name["query-" + query]["response"]
        assert response["status"] == 200 and len(response["body"]["value"]) == count
    semantic = by_name["query-semantic"]["response"]["body"]
    assert semantic["@search.answers"] == []
    assert all("@search.rerankerScore" in h and h["@search.captions"] for h in semantic["value"])
    assert by_name["create-kb"]["response"]["body"]["models"] == []
    role = by_name["role-verify"]["response"]["body"]
    assert role["name"] == plan["roleAssignmentName"]
    assert role["properties"]["principalId"] == "{principalId}"
    assert role["properties"]["principalType"] == "User"
    assert role["properties"]["scope"] == plan["serviceResourceIdTemplate"]
    original_docs = {d["id"]: d for d in operations["upload-six"]["body"]["value"]}
    for name, searches, tokens in (("retrieve-one", 1, 34), ("retrieve-two", 2, 68)):
        record = by_name[name]
        assert record["response"]["status"] == 200
        request = record["request"]["body"]
        assert request["maxOutputSizeInTokens"] == 6000
        body = record["response"]["body"]
        activity = body["activity"]
        search_activity = [a for a in activity if a["type"] == "searchIndex"]
        assert len(search_activity) == searches
        assert {a["searchIndexArguments"]["search"] for a in search_activity} == {
            i["search"] for i in request["intents"]
        }
        reasoning = [a for a in activity if a["type"] == "agenticReasoning"]
        assert len(reasoning) == 1 and reasoning[0]["reasoningTokens"] == tokens
        references = {r["id"]: r for r in body["references"]}
        assert len(references) == 3 and all(r["sourceData"] is None for r in references.values())
        extracts = json.loads(body["response"][0]["content"][0]["text"])
        assert len(extracts) == 3
        for extract in extracts:
            reference = references[str(extract["ref_id"])]
            assert reference["activitySource"] in {a["id"] for a in search_activity}
            document = original_docs[reference["docKey"]]
            assert extract["title"] == reference["title"] == document["title"]
            assert extract["content"] == document["content"]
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
    assert all(facts[k] for k in ("basketComplete", "roleAbsent", "serviceAbsent", "groupAbsent"))
    assert facts["cleanupErrors"] == []
    assert len(records) == facts["lifecycleScopedRestRequests"] == 34
    assert facts["combinedScopedRestRequests"] == 34 < facts["combinedMaxScopedRestRequests"] == 41
    assert facts["searchCalls"] == 4 and facts["retrieveCalls"] == 2
    assert facts["nominalSearchCostUsd"] == 0 and facts["postedInvoiceCost"] == "UNVERIFIED"
    print(
        "Verified complete six-document/4-Search/2-retrieval basket, usage/provenance and cleanup."
    )


if __name__ == "__main__":
    verify()
