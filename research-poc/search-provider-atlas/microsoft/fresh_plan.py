"""Offline derivation of one new Free-only lifecycle; not dispatch authorization."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from controls import digest, encode
from execution_plan import ROOT, load_plan
from free_readiness import bind


def build(attempt: str) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-f]{32}", attempt):
        raise ValueError("fresh 128-bit lowercase attempt identifier required")
    original = load_plan()
    service = "pib-atlas-ms-f0-" + attempt
    group = "rg-" + service
    serialized = encode(original).decode().replace(original["serviceName"], service)
    serialized = serialized.replace(original["resourceGroup"], group)
    plan: dict[str, Any] = json.loads(serialized)
    plan.update(
        evidence="FRESH_FREE_PROPOSAL; pending explicit new attempt approval",
        proposalId="ms-free-" + attempt,
        attemptId=attempt,
        originalPlanSha256=digest(encode(original)),
        notes=[
            "One fresh Free lifecycle only; no old authorization reuse or Basic fallback.",
            "Search and retrieval request bodies are unchanged; creation targets are new.",
            "Approval required before any OAuth, ARM or Search dispatch.",
            "Empty newly owned group deletion requires verified empty inventory.",
        ],
    )
    operations = {o["id"]: o for o in plan["operations"]}
    operations["verify-service"]["maxAttempts"] = 5
    operations["check-service-absent"]["maxAttempts"] = 3
    for name in ("create-rg", "create-service"):
        item = dict(operations[name])
        item.update(
            id="preflight-" + name,
            method="GET",
            body=None,
            bodySha256=digest(encode(None)),
            maxAttempts=1,
            expectedStatuses=[404],
        )
        plan["operations"].append(item)
    group_url = operations["create-rg"]["urlTemplate"]
    for name, method, url, maximum, statuses in (
        (
            "inventory-owned-group",
            "GET",
            group_url.split("?")[0] + "/resources?api-version=2021-04-01",
            1,
            [200],
        ),
        ("delete-owned-group", "DELETE", group_url, 1, [200, 202, 204]),
        ("check-owned-group-absent", "GET", group_url, 3, [404]),
    ):
        plan["operations"].append(
            {
                "id": name,
                "method": method,
                "urlTemplate": url,
                "body": None,
                "bodySha256": digest(encode(None)),
                "maxAttempts": maximum,
                "expectedStatuses": statuses,
            }
        )
    if sum(o["maxAttempts"] for o in plan["operations"]) != 34:
        raise ValueError("fresh lifecycle request accounting")
    return plan


def load_fresh() -> dict[str, Any]:
    plan: dict[str, Any] = json.loads((ROOT / "fresh-plan.json").read_text("utf-8"))
    if digest(encode(plan)) != (ROOT / "fresh-plan.sha256").read_text("utf-8").strip():
        raise ValueError("fresh proposal digest changed")
    if plan != build(plan["attemptId"]):
        raise ValueError("fresh plan is outside reviewed derivation")
    return plan


def bind_fresh(subscription: str, tenant: str) -> dict[str, Any]:
    bind(load_plan(), subscription, tenant)  # reuse UUID validation, not authorization
    plan = load_fresh()
    plan.update(subscriptionId=subscription, tenantId=tenant)
    plan["serviceResourceId"] = plan["serviceResourceIdTemplate"].replace(
        "{subscriptionId}", subscription
    )
    for operation in plan["operations"]:
        operation["url"] = operation["urlTemplate"].replace("{subscriptionId}", subscription)
    return {"boundPlan": plan, "boundSha256": digest(encode(plan))}


def load_binding(path: Path) -> dict[str, Any]:
    path = path.resolve()
    if any((parent / ".git").exists() for parent in path.parents):
        raise ValueError("fresh binding must be outside Git")
    value: dict[str, Any] = json.loads(path.read_text("utf-8"))
    bound = value["boundPlan"]
    if value != bind_fresh(bound["subscriptionId"], bound["tenantId"]):
        raise ValueError("fresh private binding drift")
    return value


if __name__ == "__main__":
    proposal = load_fresh()
    record = json.loads((ROOT / "fresh-attempt.json").read_text("utf-8"))
    if (
        record["planSha256"] != digest(encode(proposal))
        or record["attemptId"] != proposal["attemptId"]
    ):
        raise ValueError("attempt record drift")
    print(
        json.dumps(
            {
                "attempt": proposal["attemptId"],
                "approval": "PENDING",
                "operations": len(proposal["operations"]),
                "maxRequests": 34,
                "paidMicroUsdAuthorized": 0,
                "dispatch": False,
            }
        )
    )
