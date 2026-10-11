"""Trial-funded Basic proposal assessment; never authenticates or dispatches."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from controls import Ledger, digest, encode

ROOT = Path(__file__).resolve().parent


def load_trial() -> dict[str, Any]:
    plan: dict[str, Any] = json.loads((ROOT / "trial-plan.json").read_text("utf-8"))
    if digest(encode(plan)) != (ROOT / "trial-plan.sha256").read_text("utf-8").strip():
        raise ValueError("trial plan digest changed")
    validate_trial(plan)
    return plan


def validate_trial(plan: dict[str, Any]) -> None:
    if digest(encode(plan)) != (ROOT / "trial-plan.sha256").read_text("utf-8").strip():
        raise ValueError("only the immutable trial proposal is accepted")
    if plan["funding"] != "trial_credit_only" or plan["subscriptionUpgradeAllowed"] is not False:
        raise ValueError("trial-only funding; no paid upgrade")
    if plan["operationalTargetMicroUsd"] != 5_000_000 or plan["proposedMicroUsd"] != 5_000_000:
        raise ValueError("US$5 operational target")
    if plan["hardProviderCapMicroUsd"] is not None or plan["guaranteedDeletionSeconds"] is not None:
        raise ValueError("no fabricated hard cap/deletion guarantee")
    if plan["maxSearchUnits"] != 1 or plan["region"] != "japaneast" or plan["fallback"] != "NONE":
        raise ValueError("no capacity/region fallback")
    if any(
        plan[k] != 0
        for k in ("authorizedMicroUsd", "modelCalls", "bingCalls", "m365Calls", "automaticRetries")
    ):
        raise ValueError("no dispatch or dependent provider calls")
    operations = plan["operations"]
    if len(operations) != 21 or sum(o["maxAttempts"] for o in operations) != 34:
        raise ValueError("fixed operation basket")
    for operation in operations:
        if digest(encode(operation["body"])) != operation["bodySha256"]:
            raise ValueError("body changed")
    service = next(o["body"] for o in operations if o["id"] == "create-service")
    if service["sku"] != {"name": "basic"} or service["properties"] != {
        "semanticSearch": "free",
        "knowledgeRetrieval": "free",
        "disableLocalAuth": True,
        "replicaCount": 1,
        "partitionCount": 1,
    }:
        raise ValueError("one Basic SU and Free premium plans only")


def bind_trial(subscription: str, tenant: str) -> dict[str, Any]:
    # Use the existing UUID parser through a Free binding; never weaken Free admission.
    from execution_plan import load_plan
    from free_readiness import bind

    bind(load_plan(), subscription, tenant)
    plan = load_trial()
    plan["subscriptionId"] = subscription
    plan["tenantId"] = tenant
    plan["serviceResourceId"] = plan["serviceResourceIdTemplate"].replace(
        "{subscriptionId}", subscription
    )
    for operation in plan["operations"]:
        operation["url"] = operation["urlTemplate"].replace("{subscriptionId}", subscription)
    return {"boundPlan": plan, "boundSha256": digest(encode(plan))}


def rehearse_funded_lease(path: Path) -> Ledger:
    """Reserve the entire target before simulated creation; never refund on failure."""
    plan = load_trial()
    ledger = Ledger(path, plan["operationalTargetMicroUsd"])
    ledger.reserve("offline:basic-lease", digest(encode(plan)), 5_000_000, 0)
    ledger.outcome("offline:basic-lease", "COMPLETE")
    ledger.plan_resource("offline:basic-service", "offline:cleanup", "offline:basic-lease", 1800)
    return ledger


if __name__ == "__main__":
    plan = load_trial()
    print(
        json.dumps(
            {
                "proposal": plan["proposalId"],
                "admission": "NO-GO: no live transport; expiry/roles/capacity unverified",
                "operational_target_micro_usd": 5_000_000,
                "hard_provider_cap": None,
            }
        )
    )
