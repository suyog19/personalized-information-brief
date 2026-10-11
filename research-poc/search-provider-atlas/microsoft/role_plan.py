"""Offline derivation for one service-scoped data-role repair; no transport."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from controls import digest, encode
from execution_plan import ROOT, load_plan
from free_readiness import bind
from fresh_plan import build

DATA_ROLE = "8ebe5a00-799e-43f5-93ac-243d3dce84a7"


def uuid_value(value: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", value):
        raise ValueError("canonical lowercase UUID required")


def build_role(attempt: str, assignment: str) -> dict[str, Any]:
    uuid_value(assignment)
    plan = build(attempt)
    scope = plan["serviceResourceIdTemplate"]
    role_url = (
        "https://management.azure.com"
        + scope
        + "/providers/Microsoft.Authorization/roleAssignments/"
        + assignment
        + "?api-version=2022-04-01"
    )
    effective_url = (
        "https://management.azure.com"
        + scope
        + "/providers/Microsoft.Authorization/roleAssignments?api-version=2022-04-01"
        + "&$filter=atScope()%20and%20assignedTo(%27{principalId}%27)"
    )
    role_body = {
        "properties": {
            "principalId": "{principalId}",
            "principalType": "User",
            "roleDefinitionId": "/subscriptions/{subscriptionId}/providers/"
            "Microsoft.Authorization/roleDefinitions/" + DATA_ROLE,
            "description": "Temporary synthetic Atlas experiment; delete during cleanup",
        }
    }
    for name, method, url, body, statuses in (
        ("role-effective-before", "GET", effective_url, None, [200]),
        ("role-preflight", "GET", role_url, None, [404]),
        ("role-create", "PUT", role_url, role_body, [201]),
        ("role-verify", "GET", role_url, None, [200]),
        ("role-effective-after", "GET", effective_url, None, [200]),
        ("role-delete", "DELETE", role_url, None, [200, 204, 404]),
        ("role-absent", "GET", role_url, None, [404]),
    ):
        plan["operations"].append(
            {
                "id": name,
                "method": method,
                "urlTemplate": url,
                "body": body,
                "bodySha256": digest(encode(body)),
                "maxAttempts": 1,
                "expectedStatuses": statuses,
            }
        )
    plan.update(
        evidence="SCOPED_DATA_ROLE_PROPOSAL; pending explicit role approval",
        roleAssignmentName=assignment,
        roleDefinitionId=DATA_ROLE,
        principalId=None,
        maxHttpRequests=41,
        rolePropagationWaitSeconds=300,
        scopedDataRole=True,
        operationalTargetMicroUsd=5_000_000,
    )
    assert sum(o["maxAttempts"] for o in plan["operations"]) == 41
    return plan


def load_role() -> dict[str, Any]:
    plan: dict[str, Any] = json.loads((ROOT / "role-plan.json").read_text("utf-8"))
    if digest(encode(plan)) != (ROOT / "role-plan.sha256").read_text("utf-8").strip():
        raise ValueError("role proposal digest changed")
    if plan != build_role(plan["attemptId"], plan["roleAssignmentName"]):
        raise ValueError("role proposal outside reviewed derivation")
    return plan


def bind_role(subscription: str, tenant: str, principal: str) -> dict[str, Any]:
    bind(load_plan(), subscription, tenant)
    uuid_value(principal)
    plan = load_role()
    plan.update(subscriptionId=subscription, tenantId=tenant, principalId=principal)
    replacements = {"{subscriptionId}": subscription, "{principalId}": principal}

    def replace(value: str) -> str:
        for before, after in replacements.items():
            value = value.replace(before, after)
        return value

    plan["serviceResourceId"] = replace(plan["serviceResourceIdTemplate"])
    for operation in plan["operations"]:
        operation["url"] = replace(operation["urlTemplate"])
        if operation["id"] == "role-create":
            operation["body"] = json.loads(replace(encode(operation["body"]).decode()))
            operation["bodySha256"] = digest(encode(operation["body"]))
    return {"boundPlan": plan, "boundSha256": digest(encode(plan))}


def load_role_binding(path: Path) -> dict[str, Any]:
    path = path.resolve()
    if any((p / ".git").exists() for p in path.parents):
        raise ValueError("private role binding must stay outside Git")
    value: dict[str, Any] = json.loads(path.read_text("utf-8"))
    bound = value["boundPlan"]
    if value != bind_role(bound["subscriptionId"], bound["tenantId"], bound["principalId"]):
        raise ValueError("private role binding drift")
    return value


def role_matches(body: dict[str, Any], plan: dict[str, Any]) -> bool:
    props = body.get("properties", {})
    expected = next(o["body"]["properties"] for o in plan["operations"] if o["id"] == "role-create")
    return (
        body.get("id", "").lower()
        == (
            plan["serviceResourceId"]
            + "/providers/Microsoft.Authorization/roleAssignments/"
            + plan["roleAssignmentName"]
        ).lower()
        and body.get("name") == plan["roleAssignmentName"]
        and props.get("principalId") == plan["principalId"]
        and props.get("principalType") == "User"
        and props.get("roleDefinitionId", "").lower() == expected["roleDefinitionId"].lower()
        and props.get("scope", "").lower() == plan["serviceResourceId"].lower()
        and not props.get("condition")
    )


if __name__ == "__main__":
    proposal = load_role()
    print(
        json.dumps(
            {
                "approval": "PENDING_SCOPED_ROLE",
                "attempt": proposal["attemptId"],
                "maxRequests": 41,
                "nominalMicroUsd": 0,
                "dispatch": False,
            }
        )
    )
