"""Offline, separately approved revision of only the observed invalid output budget."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from controls import digest, encode
from execution_plan import ROOT
from role_plan import bind_role, build_role


def build_retrieval(attempt: str, assignment: str) -> dict[str, Any]:
    plan = build_role(attempt, assignment)
    for operation in plan["operations"]:
        if operation["id"] in {"retrieve-one", "retrieve-two"}:
            assert operation["body"]["maxOutputSizeInTokens"] == 1000
            operation["body"]["maxOutputSizeInTokens"] = 6000
            operation["bodySha256"] = digest(encode(operation["body"]))
    plan.update(
        evidence="RETRIEVAL_OUTPUT_BUDGET_REVISION; pending explicit new scoped approval",
        retrievalOutputSizeInTokens=6000,
        originalRolePlanSha256=(ROOT / "role-plan.sha256").read_text("utf-8").strip(),
    )
    return plan


def load_retrieval() -> dict[str, Any]:
    plan: dict[str, Any] = json.loads((ROOT / "retrieval-plan.json").read_text("utf-8"))
    if digest(encode(plan)) != (ROOT / "retrieval-plan.sha256").read_text("utf-8").strip():
        raise ValueError("retrieval revision digest changed")
    if plan != build_retrieval(plan["attemptId"], plan["roleAssignmentName"]):
        raise ValueError("retrieval revision outside exact reviewed change")
    return plan


def bind_retrieval(subscription: str, tenant: str, principal: str) -> dict[str, Any]:
    # Validate account/principal UUIDs via original binder; never reuse its approval.
    bind_role(subscription, tenant, principal)
    plan = load_retrieval()
    plan.update(subscriptionId=subscription, tenantId=tenant, principalId=principal)

    def replace(value: str) -> str:
        return value.replace("{subscriptionId}", subscription).replace("{principalId}", principal)

    plan["serviceResourceId"] = replace(plan["serviceResourceIdTemplate"])
    for operation in plan["operations"]:
        operation["url"] = replace(operation["urlTemplate"])
        if operation["id"] == "role-create":
            operation["body"] = json.loads(replace(encode(operation["body"]).decode()))
            operation["bodySha256"] = digest(encode(operation["body"]))
    return {"boundPlan": plan, "boundSha256": digest(encode(plan))}


def load_retrieval_binding(path: Path) -> dict[str, Any]:
    path = path.resolve()
    if any((p / ".git").exists() for p in path.parents):
        raise ValueError("retrieval account binding must stay outside Git")
    value: dict[str, Any] = json.loads(path.read_text("utf-8"))
    bound = value["boundPlan"]
    if value != bind_retrieval(bound["subscriptionId"], bound["tenantId"], bound["principalId"]):
        raise ValueError("retrieval private binding drift")
    return value


if __name__ == "__main__":
    proposal = load_retrieval()
    print(
        json.dumps(
            {
                "attempt": proposal["attemptId"],
                "approval": "PENDING_NEW_SCOPED_ROLE",
                "maxOutputSizeInTokens": 6000,
                "maxRequests": 41,
                "dispatch": False,
            }
        )
    )
