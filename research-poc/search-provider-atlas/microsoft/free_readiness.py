"""Private binding and durable Free-only lifecycle rehearsal. No cloud transport."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from controls import Ledger, amount, digest, encode
from execution_plan import load_plan


def bind(plan: dict[str, Any], subscription: str, tenant: str) -> dict[str, Any]:
    """Bind an unchanged pinned proposal locally; this is not authorization."""
    if plan != load_plan():
        raise ValueError("only the pinned public proposal can be bound")
    for value in (subscription, tenant):
        if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", value):
            raise ValueError("canonical private account identifiers required")
    bound = json.loads(encode(plan))
    bound["subscriptionId"] = subscription
    bound["tenantId"] = tenant
    bound["serviceResourceId"] = plan["serviceResourceIdTemplate"].replace(
        "{subscriptionId}", subscription
    )
    for operation in bound["operations"]:
        operation["url"] = operation["urlTemplate"].replace("{subscriptionId}", subscription)
    return {"boundPlan": bound, "boundSha256": digest(encode(bound))}


def validate_binding(binding: dict[str, Any]) -> dict[str, Any]:
    if set(binding) != {"boundPlan", "boundSha256"}:
        raise ValueError("binding fields")
    bound = binding["boundPlan"]
    expected = bind(load_plan(), bound["subscriptionId"], bound["tenantId"])
    if binding != expected:
        raise ValueError("binding drift or paid fallback")
    return bound  # type: ignore[no-any-return]


def load_private(path: Path) -> dict[str, Any]:
    # Reject any Git worktree, including linked worktrees, before reading identifiers.
    resolved = path.resolve()
    if any((parent / ".git").exists() for parent in resolved.parents):
        raise ValueError("private binding must be outside Git worktrees")
    binding: dict[str, Any] = json.loads(resolved.read_text("utf-8"))
    validate_binding(binding)
    return binding


class FreeRehearsal:
    """Offline-only zero-cost ownership lease, separate from positive funded leases.

    Uses the existing lock/fsync/hash-chain/history-floor implementation. Intent is
    persisted before simulated dispatch. An unfinished request fences new work;
    exact owned cleanup is still rehearsable after expiry, failure or ambiguity.
    No boolean, manifest, or event can enable provider dispatch.
    """

    def __init__(self, path: Path, binding: dict[str, Any]) -> None:
        self.plan = validate_binding(binding)
        self.binding_hash = binding["boundSha256"]
        self.ledger = Ledger(path, 0)
        self.operations = {o["id"]: o for o in self.plan["operations"]}

    def rows(self) -> list[dict[str, Any]]:
        rows = self.ledger.events()
        if rows and any(r.get("binding") != self.binding_hash for r in rows):
            raise ValueError("durable subscription/plan binding changed")
        return rows

    def append(self, rows: list[dict[str, Any]], fields: dict[str, Any]) -> None:
        self.ledger.append(rows, {"binding": self.binding_hash, **fields})

    def own(self, now: int, absent: bool, cleanup_owner: str) -> None:
        amount(now)
        if absent is not True or not re.fullmatch(r"offline:[a-z0-9-]{1,60}", cleanup_owner):
            raise ValueError("synthetic absence and cleanup owner required")
        with self.ledger.locked():
            rows = self.rows()
            if rows:
                raise ValueError("ownership cannot be renewed or reused")
            self.append(
                rows,
                {
                    "kind": "free_ownership",
                    "owner": cleanup_owner,
                    "expires": now + self.plan["plannedLifetimeSeconds"],
                    "state": "planned",
                },
            )

    def start(self, operation: str, now: int, owner: str) -> int:
        amount(now)
        item = self.operations[operation]
        cleanup = operation.startswith(("delete-", "check-absent-", "check-service-absent"))
        with self.ledger.locked():
            rows = self.rows()
            if not rows or rows[0]["owner"] != owner:
                raise ValueError("unowned scope")
            starts = [r for r in rows if r["kind"] == "free_start"]
            finished = {r["ticket"] for r in rows if r["kind"] == "free_result"}
            prior = [r for r in starts if r["operation"] == operation]
            if len(prior) >= item["maxAttempts"] or len(starts) >= self.plan["maxHttpRequests"]:
                raise ValueError("immutable request allowance exhausted")
            if any(r.get("state") == "deleted" for r in rows):
                raise ValueError("closed ownership")
            fenced = (
                now >= rows[0]["expires"]
                or any(r["ticket"] not in finished for r in starts)
                or any(r.get("fence") for r in rows)
            )
            if fenced and not cleanup:
                raise ValueError("cleanup only after expiry/failure/uncertainty")
            if not cleanup:
                # Enforce fixed operation ordering, allowing only bounded readiness polling.
                work = [
                    o
                    for o in self.plan["operations"]
                    if not o["id"].startswith("delete-") and not o["id"].startswith("check-")
                ]
                position = next(i for i, o in enumerate(work) if o["id"] == operation)
                completed = {
                    r["operation"] for r in rows if r["kind"] == "free_result" and r["accepted"]
                }
                if any(o["id"] not in completed for o in work[:position]):
                    raise ValueError("prerequisite operation not complete")
                if operation in completed:
                    raise ValueError("completed operation cannot repeat")
            elif operation != "check-service-absent" and operation.startswith("check-"):
                deletion = operation.replace("check-absent-", "delete-")
                if not any(r["operation"] == deletion for r in starts):
                    raise ValueError("absence must reconcile deletion intent")
            elif operation == "check-service-absent":
                if not any(r["operation"] == "delete-service" for r in starts):
                    raise ValueError("service deletion intent required")
            ticket = len(starts) + 1
            self.append(
                rows,
                {
                    "kind": "free_start",
                    "operation": operation,
                    "ticket": ticket,
                    "fingerprint": digest(encode(item)),
                    "at": now,
                    "cleanup": cleanup,
                    "micro_usd": 0,
                },
            )
            return ticket

    def result(
        self, ticket: int, status: int | None, *, service: dict[str, Any] | None = None
    ) -> None:
        with self.ledger.locked():
            rows = self.rows()
            starts = [r for r in rows if r["kind"] == "free_start" and r["ticket"] == ticket]
            if len(starts) != 1 or any(
                r["kind"] == "free_result" and r["ticket"] == ticket for r in rows
            ):
                raise ValueError("one unfinished request required")
            operation = starts[0]["operation"]
            item = self.operations[operation]
            accepted = status in item["expectedStatuses"]
            free = True
            ready = True
            if operation == "verify-service":
                observed = service or {}
                properties = observed.get("properties", {})
                free = (
                    observed.get("id") == self.plan["serviceResourceId"]
                    and observed.get("location") == "japaneast"
                    and observed.get("sku", {}).get("name") == "free"
                    and properties.get("semanticSearch") == "free"
                    and properties.get("knowledgeRetrieval") == "free"
                    and properties.get("disableLocalAuth") is True
                    and properties.get("computeType", "Default") == "Default"
                )
                ready = (
                    properties.get("provisioningState") == "Succeeded"
                    and properties.get("status") == "running"
                )
                accepted = accepted and free and ready
            # Partial retrieval is retained as evidence but stops further experiments.
            fence = status not in item["expectedStatuses"] or not free or status == 206
            state = "open"
            if operation == "check-service-absent" and status == 404:
                state = "deleted"
            self.append(
                rows,
                {
                    "kind": "free_result",
                    "operation": operation,
                    "ticket": ticket,
                    "status": status,
                    "accepted": accepted,
                    "fence": fence,
                    "state": state,
                },
            )


def admission(binding: dict[str, Any], evidence: dict[str, Any]) -> list[str]:
    validate_binding(binding)
    gates = (
        "offerVerified",
        "spendingLimitOn",
        "trialExpiryVerified",
        "providerRegistered",
        "freeSlotAvailable",
        "regionalCapacityConfirmed",
        "scopedRolesVerified",
        "cleanupIdentityVerified",
        "freshRatesVerified",
        "executionAuthorized",
    )
    return ["NO-GO: offline build has no provider transport"] + [
        gate for gate in gates if evidence.get(gate) is not True
    ]
