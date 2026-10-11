"""Frozen zero-cost proposal assessment only; never obtains identity or dispatches."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from controls import digest, encode

ROOT = Path(__file__).resolve().parent


def validate_plan(plan: dict[str, Any]) -> None:
    if plan["evidence"] != "FROZEN_SYNTHETIC_PROPOSAL; not approved or dispatched":
        raise ValueError("proposal provenance")
    for field in (
        "authorizedMicroUsd",
        "proposedMicroUsd",
        "modelCalls",
        "bingCalls",
        "m365Calls",
        "automaticRetries",
    ):
        if type(plan[field]) is not int or plan[field] != 0:
            raise ValueError("only zero-cost offline proposal accepted")
    if plan["fallback"] != "NONE" or plan["guaranteedDeletionSeconds"] is not None:
        raise ValueError("no fallback or invented deletion guarantee")
    if plan["region"] != "japaneast" or plan["billingCurrency"] != "INR":
        raise ValueError("frozen region/currency changed")
    operations = plan["operations"]
    if len(operations) != 21 or len({o["id"] for o in operations}) != 21:
        raise ValueError("operation allowlist changed")
    if sum(o["maxAttempts"] for o in operations) != plan["maxHttpRequests"]:
        raise ValueError("request basket count")
    endpoint = "https://" + plan["serviceName"] + ".search.windows.net"
    if plan["serviceEndpoint"] != endpoint:
        raise ValueError("service endpoint mismatch")
    for operation in operations:
        if digest(encode(operation["body"])) != operation["bodySha256"]:
            raise ValueError("body fingerprint changed")
        if type(operation["maxAttempts"]) is not int or operation["maxAttempts"] < 1:
            raise ValueError("invalid attempt limit")
        if operation["method"] != "GET" and operation["maxAttempts"] != 1:
            raise ValueError("no automatic mutation/query retry")
        url = operation["urlTemplate"]
        if not (
            url.startswith(endpoint + "/")
            or url.startswith(
                "https://management.azure.com/subscriptions/{subscriptionId}/resourceGroups/"
                + plan["resourceGroup"]
                + "?"
            )
            or url.startswith(
                "https://management.azure.com" + plan["serviceResourceIdTemplate"] + "?"
            )
        ):
            raise ValueError("outside frozen resource scope")
        if operation["method"] == "DELETE" and "/providers/Microsoft.Search/" not in url:
            if not url.startswith(endpoint + "/"):
                raise ValueError("recursive group deletion forbidden")
    create = next(o["body"] for o in operations if o["id"] == "create-service")
    if create["sku"] != {"name": "free"} or create["properties"] != {
        "semanticSearch": "free",
        "knowledgeRetrieval": "free",
        "disableLocalAuth": True,
    }:
        raise ValueError("paid tier/billing/key authentication excluded")
    kb = next(o["body"] for o in operations if o["id"] == "create-kb")
    if set(kb) != {"name", "knowledgeSources"} or len(kb["knowledgeSources"]) != 1:
        raise ValueError("models/multiple sources excluded")


def load_plan() -> dict[str, Any]:
    plan: dict[str, Any] = json.loads((ROOT / "execution-plan.json").read_text("utf-8"))
    pinned = (ROOT / "execution-plan.sha256").read_text("utf-8").strip()
    if digest(encode(plan)) != pinned:
        raise ValueError("frozen proposal digest changed; requires new review")
    validate_plan(plan)
    return plan


def blockers(plan: dict[str, Any]) -> list[str]:
    """Report local assertions, never treat them as authenticated entitlement evidence."""
    validate_plan(plan)
    result = ["provider dispatch disabled; local assertions cannot authorize execution"]
    for field in ("subscriptionId", "tenantId"):
        value = plan[field]
        if not isinstance(value, str) or not re.fullmatch(
            r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value
        ):
            result.append(field + " not bound")
    result.extend(key for key, value in plan["readiness"].items() if value is not True)
    return result


if __name__ == "__main__":
    value = load_plan()
    print(json.dumps({"proposal": value["proposalId"], "blockers": blockers(value)}))
