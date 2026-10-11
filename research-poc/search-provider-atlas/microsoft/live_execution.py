"""Explicitly authorized live experiment; never imported by production or offline dispatch.

Private manifests/journal only. CLI supplies normal OAuth credentials in memory.
The independent cleanup mode uses the same durable, bounded journal.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from controls import Ledger, digest, encode
from free_readiness import load_private
from fresh_plan import load_binding
from trial_readiness import bind_trial


def private(path: Path) -> Path:
    path = path.resolve()
    if any((p / ".git").exists() for p in path.parents):
        raise ValueError("private execution state must be outside Git")
    return path


class Run:
    def __init__(self, directory: Path) -> None:
        self.directory = private(directory)
        self.manifest: dict[str, Any] = json.loads(
            (directory / "authorization.json").read_text("utf-8")
        )
        self.fresh = self.manifest.get("freshLifecycle") is True
        if self.manifest["authorizedMicroUsd"] != (0 if self.fresh else 5_000_000):
            raise ValueError("exact US$5 authorization required")
        if "adapterSha256" in self.manifest and self.manifest["adapterSha256"] != digest(
            Path(__file__).read_bytes()
        ):
            raise ValueError("live adapter changed after authorization binding")
        free = (load_binding if self.fresh else load_private)(Path(self.manifest["freeBinding"]))
        bound = free["boundPlan"]
        if self.fresh:
            if self.directory != private(Path(self.manifest["runDirectory"])):
                raise ValueError("fresh attempt directory changed")
            self.plans = {"free": bound}
        else:
            basic = bind_trial(bound["subscriptionId"], bound["tenantId"])
            self.plans = {"free": bound, "basic": basic["boundPlan"]}
        self.plan_hashes = {tier: digest(encode(plan)) for tier, plan in self.plans.items()}
        self.binding = digest(encode(self.manifest))
        self.ledger = Ledger(directory / "execution.jsonl", 0 if self.fresh else 5_000_000)
        self.request_offset = 0
        if self.manifest.get("freeOnlyRecovery"):
            prior_path = private(Path(self.manifest["priorExecution"]))
            if digest(prior_path.read_bytes()) != self.manifest["priorExecutionSha256"]:
                raise ValueError("prior execution history changed")
            prior_rows = Ledger(prior_path, 5_000_000).events()
            prior_auth = json.loads((prior_path.parent / "authorization.json").read_text("utf-8"))
            if prior_auth["freeBinding"] != self.manifest["freeBinding"]:
                raise ValueError("recovery target changed")
            if not any(r["kind"] == "service_absent" and r["tier"] == "free" for r in prior_rows):
                raise ValueError("prior Free service absence unverified")
            if any(r.get("operation", "").startswith("basic:") for r in prior_rows):
                raise ValueError("paid recovery excluded")
            self.request_offset = sum(r["kind"] == "start" for r in prior_rows)
            self.prior_rows = prior_rows

    def approved(self) -> dict[str, Any]:
        if not self.fresh:
            return self.manifest
        path = self.directory / "approval.json"
        if not path.exists():
            raise RuntimeError("fresh attempt pending explicit user approval; no dispatch")
        approval: dict[str, Any] = json.loads(path.read_text("utf-8"))
        if (
            approval.get("authorizationSha256") != self.binding
            or approval.get("attemptId") != self.plans["free"]["attemptId"]
            or approval.get("boundSha256") != self.plan_hashes["free"]
            or approval.get("approved") is not True
            or type(approval.get("expires")) is not int
        ):
            raise ValueError("fresh approval is missing or bound to another attempt")
        rows = self.rows()
        if rows and rows[0].get("approvalSha256") != digest(encode(approval)):
            raise ValueError("fresh approval changed after lifecycle admission")
        if (
            type(approval.get("approvedAt")) is not int
            or approval["expires"]
            != approval["approvedAt"] + self.plans["free"]["plannedLifetimeSeconds"]
        ):
            raise ValueError("approval must bind the fixed 30-minute lease")
        return approval

    def rows(self) -> list[dict[str, Any]]:
        rows = self.ledger.events()
        if any(r.get("binding") != self.binding for r in rows):
            raise ValueError("authorization changed")
        return rows

    def append(self, fields: dict[str, Any]) -> None:
        with self.ledger.locked():
            rows = self.rows()
            self.ledger.append(rows, {"evidence": "EXECUTED", "binding": self.binding, **fields})

    def token(self, audience: str) -> str:
        self.approved()  # pending proposals cannot authenticate either
        # No shell, token logging, browser-cookie extraction, stored keys or new roles.
        command = [
            self.manifest["cliPython"],
            "-m",
            "azure.cli",
            "account",
            "get-access-token",
            "--subscription",
            self.plans["free"]["subscriptionId"],
            "--resource",
            audience,
            "--output",
            "json",
            "--only-show-errors",
        ]
        environment = dict(os.environ)
        environment["AZURE_CONFIG_DIR"] = str(private(Path(self.manifest["cliConfigDir"])))
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=60, check=False, env=environment
        )
        if result.returncode:
            raise RuntimeError("normal Azure CLI authentication unavailable; no token captured")
        value = json.loads(result.stdout)
        if value.get("tenant") != self.plans["free"]["tenantId"]:
            raise RuntimeError("OAuth tenant mismatch")
        return str(value["accessToken"])

    def request(
        self, tier: str, operation: dict[str, Any], *, cleanup: bool = False
    ) -> dict[str, Any]:
        approval = self.approved()
        if tier not in self.plans:
            raise ValueError("tier outside this attempt")
        if digest(encode(self.plans[tier])) != self.plan_hashes[tier]:
            raise ValueError("in-memory immutable plan changed")
        allowed = self.operation(
            tier, operation["id"] if self.fresh else operation["id"].removeprefix("preflight-")
        )
        if not self.fresh and operation["id"].startswith("preflight-"):
            allowed = dict(allowed)
            allowed.update(id=operation["id"], method="GET", body=None, maxAttempts=1)
        if operation != allowed:
            raise ValueError("request differs from immutable operation")
        now = int(time.time())
        if not cleanup and now >= approval["expires"]:
            raise RuntimeError("lease expired; cleanup only")
        key = tier + ":" + operation["id"]
        # Refresh authentication before persisting dispatch intent: auth failures are not requests.
        arm = operation["url"].startswith("https://management.azure.com/")
        token = self.token("https://management.azure.com/" if arm else "https://search.azure.com/")
        with self.ledger.locked():
            rows = self.rows()
            starts = [r for r in rows if r["kind"] == "start"]
            prior = [r for r in starts if r["operation"] == key]
            if len(starts) + self.request_offset >= 34 or len(prior) >= operation["maxAttempts"]:
                raise RuntimeError("global/per-operation request basket exhausted")
            finished = {r["ticket"] for r in rows if r["kind"] == "result"}
            if not cleanup:
                if now >= approval["expires"] or (self.directory / "cleanup.trigger").exists():
                    raise RuntimeError("lease expired or cleanup started")
                if any(r["ticket"] not in finished for r in starts):
                    raise RuntimeError("unfinished request; cleanup only")
                # Reserve all remaining child deletes/GETs and service DELETE/5 GETs.
                if len(starts) + self.request_offset >= (19 if self.fresh else 22):
                    raise RuntimeError("remaining requests reserved for cleanup")
            ticket = len(starts) + 1
            self.ledger.append(
                rows,
                {
                    "evidence": "EXECUTED",
                    "binding": self.binding,
                    "kind": "start",
                    "ticket": ticket,
                    "operation": key,
                    "request": operation,
                    "at": now,
                    "cleanup": cleanup,
                },
            )
        body = None if operation["body"] is None else encode(operation["body"])
        request = urllib.request.Request(
            operation["url"],
            data=body,
            method=operation["method"],
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )

        # No redirects: never forward bearer credentials outside frozen endpoints.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(
                self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
            ) -> None:
                return None

        status: int | None = None
        headers: dict[str, str] = {}
        raw = b""
        error: str | None = None
        try:
            try:
                response = urllib.request.build_opener(NoRedirect()).open(request, timeout=30)
            except urllib.error.HTTPError as http:
                response = http
            with response:
                status = response.code
                headers = {
                    k: v
                    for k, v in response.headers.items()
                    if k.lower()
                    in {
                        "x-ms-request-id",
                        "request-id",
                        "retry-after",
                        "date",
                        "azure-asyncoperation",
                        "location",
                        "x-ms-client-request-id",
                    }
                }
                raw = response.read()
        except (OSError, TimeoutError) as failure:
            error = type(failure).__name__  # no token-bearing exception dumps
        try:
            payload: Any = json.loads(raw) if raw else None
        except ValueError:
            payload = raw.decode("utf-8", errors="replace")
        if self.fresh:
            with (self.directory / f"response-{ticket}.bin").open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
        result = {
            "kind": "result",
            "ticket": ticket,
            "operation": key,
            "status": status,
            "headers": headers,
            "body": payload,
            "rawSha256": digest(raw),
            "error": error,
            "at": int(time.time()),
        }
        self.append(result)
        print(json.dumps({"operation": key, "status": status, "error": error}), flush=True)
        return result

    def operation(self, tier: str, name: str) -> dict[str, Any]:
        return next(o for o in self.plans[tier]["operations"] if o["id"] == name)

    def absence(self, tier: str, name: str) -> dict[str, Any]:
        if self.fresh:
            return self.request(tier, self.operation(tier, "preflight-" + name))
        op = dict(self.operation(tier, name))
        op.update(id="preflight-" + name, method="GET", body=None, maxAttempts=1)
        return self.request(tier, op)

    def cleanup(self) -> None:
        self.token("https://management.azure.com/")
        (self.directory / "cleanup.ready").write_text("ready", "utf-8")
        while (
            not (self.directory / "cleanup.trigger").exists()
            and time.time() < self.approved()["expires"]
        ):
            time.sleep(1)
        for tier in self.plans:
            rows = self.rows()
            starts = {r["operation"] for r in rows if r["kind"] == "start"}
            if tier + ":create-service" not in starts and not (
                self.fresh and tier + ":create-rg" in starts
            ):
                continue
            if any(r["kind"] == "capacity_absent" and r["tier"] == tier for r in rows):
                continue
            try:
                for create, delete, absent in (
                    ("create-kb", "delete-knowledgebases", "check-absent-knowledgebases"),
                    ("create-source", "delete-knowledgesources", "check-absent-knowledgesources"),
                    ("create-index", "delete-indexes", "check-absent-indexes"),
                ):
                    if tier + ":" + create in starts:
                        # Child errors must not prevent the independent parent delete.
                        try:
                            self.request(tier, self.operation(tier, delete), cleanup=True)
                            self.request(tier, self.operation(tier, absent), cleanup=True)
                        except Exception as failure:
                            self.append(
                                {
                                    "kind": "cleanup_error",
                                    "tier": tier,
                                    "stage": delete,
                                    "error": type(failure).__name__,
                                }
                            )
                if tier + ":create-service" not in starts:
                    self.clean_group(tier)
                    continue
                if tier + ":delete-service" not in starts:
                    self.request(tier, self.operation(tier, "delete-service"), cleanup=True)
                for _ in range(self.operation(tier, "check-service-absent")["maxAttempts"]):
                    result = self.request(
                        tier, self.operation(tier, "check-service-absent"), cleanup=True
                    )
                    if result["status"] == 404:
                        self.append(
                            {"kind": "service_absent", "tier": tier, "at": int(time.time())}
                        )
                        if self.fresh:
                            self.clean_group(tier)
                        break
                    time.sleep(15)
            except Exception as failure:
                self.append(
                    {
                        "kind": "cleanup_error",
                        "tier": tier,
                        "stage": "service",
                        "error": type(failure).__name__,
                    }
                )
        (self.directory / "cleanup.finished").write_text("inspect journal for absence", "utf-8")

    def clean_group(self, tier: str) -> None:
        rows = self.rows()
        if not any(
            r["kind"] == "start" and r.get("operation") == tier + ":create-rg" for r in rows
        ):
            raise RuntimeError("unowned group; cleanup denied")
        if not any(
            r["kind"] == "result"
            and r.get("operation") == tier + ":preflight-create-rg"
            and r.get("status") == 404
            for r in rows
        ):
            raise RuntimeError("group was not absent before this lifecycle")
        if any(
            r["kind"] == "start" and r.get("operation") == tier + ":create-service" for r in rows
        ) and not any(r["kind"] == "service_absent" for r in rows):
            raise RuntimeError("service absence required before group cleanup")
        inventory = self.request(tier, self.operation(tier, "inventory-owned-group"), cleanup=True)
        if (
            inventory["status"] != 200
            or inventory["body"].get("value") != []
            or inventory["body"].get("nextLink")
        ):
            raise RuntimeError("owned group not verified empty; recursive deletion denied")
        self.request(tier, self.operation(tier, "delete-owned-group"), cleanup=True)
        for _ in range(self.operation(tier, "check-owned-group-absent")["maxAttempts"]):
            result = self.request(
                tier, self.operation(tier, "check-owned-group-absent"), cleanup=True
            )
            if result["status"] == 404:
                self.append({"kind": "group_absent", "tier": tier, "at": int(time.time())})
                return
            time.sleep(15)
        raise RuntimeError("group absence not reconciled within allowance")


def service_safe(body: dict[str, Any], plan: dict[str, Any], tier: str) -> bool:
    props = body.get("properties", {})
    return (
        body.get("id", "").lower() == plan["serviceResourceId"].lower()
        and body.get("location") in {"japaneast", "Japan East"}
        and body.get("sku", {}).get("name") == tier
        and props.get("semanticSearch") == "free"
        and props.get("knowledgeRetrieval") == "free"
        and props.get("disableLocalAuth") is True
        and props.get("computeType", "Default") == "Default"
        and (
            tier == "free" or (props.get("replicaCount") == 1 and props.get("partitionCount") == 1)
        )
    )


def capacity_error(result: dict[str, Any]) -> bool:
    # Only an explicit provider capacity failure permits another tier. No generic 409/429 fallback.
    error = (result.get("body") or {}).get("error", {})
    return result["status"] in {400, 409, 503} and error.get("code") in {
        "FreeServiceNotAvailable",
        "InsufficientCapacity",
        "RegionNotAvailableForFreeSku",
        "FreeSkuNotAvailable",
    }


def execute(run: Run) -> None:
    approval = run.approved()
    if int(time.time()) >= approval["expires"]:
        raise RuntimeError("approval lease expired; no new lifecycle")
    if run.rows():
        raise RuntimeError("existing journal: no resume/retry; use cleanup only")
    run.append(
        {
            "kind": "reserve",
            "micro_usd": 0 if run.fresh or run.manifest.get("freeOnlyRecovery") else 5_000_000,
            "at": int(time.time()),
            "approvalSha256": digest(encode(approval)),
            "authorization": "fresh explicit Free-only approval"
            if run.fresh
            else "historical user approval",
        }
    )
    cleanup = subprocess.Popen(
        [sys.executable, __file__, "cleanup", str(run.directory)],
        stdout=(run.directory / "cleanup.log").open("w"),
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        deadline = time.time() + 90
        while not (run.directory / "cleanup.ready").exists():
            if cleanup.poll() is not None or time.time() > deadline:
                raise RuntimeError("independent cleanup authentication/start failed")
            time.sleep(1)
        tiers = (
            ("free",) if run.fresh or run.manifest.get("freeOnlyRecovery") else ("free", "basic")
        )
        for tier in tiers:
            group = run.absence(tier, "create-rg")
            recovery = bool(run.manifest.get("freeOnlyRecovery"))
            group_owned = False
            if recovery:
                group_owned = group["status"] == 200 and any(
                    r["kind"] == "result"
                    and r.get("operation") == "free:create-rg"
                    and r.get("status") == 201
                    and r.get("body", {}).get("id") == group["body"].get("id")
                    for r in run.prior_rows
                )
            if (not group_owned and group["status"] != 404) or run.absence(tier, "create-service")[
                "status"
            ] != 404:
                raise RuntimeError("immutable target already exists or absence unverified")
            creation = ("create-service",) if group_owned else ("create-rg", "create-service")
            for name in creation:
                result = run.request(tier, run.operation(tier, name))
                if result["status"] not in run.operation(tier, name)["expectedStatuses"]:
                    if (
                        not recovery
                        and not run.fresh
                        and tier == "free"
                        and name == "create-service"
                        and capacity_error(result)
                    ):
                        absent = run.request(
                            tier, run.operation(tier, "check-service-absent"), cleanup=True
                        )
                        if absent["status"] == 404:
                            run.append({"kind": "capacity_absent", "tier": tier})
                            break
                    raise RuntimeError("resource creation error; no retry or unapproved fallback")
            else:
                for _ in range(run.operation(tier, "verify-service")["maxAttempts"]):
                    result = run.request(tier, run.operation(tier, "verify-service"))
                    if result["status"] != 200 or not service_safe(
                        result["body"], run.plans[tier], tier
                    ):
                        raise RuntimeError("service billing/authentication/identity mismatch")
                    props = result["body"]["properties"]
                    if (
                        str(props.get("provisioningState", "")).lower() == "succeeded"
                        and props.get("status") == "running"
                    ):
                        break
                    if str(props.get("provisioningState", "")).lower() == "failed":
                        raise RuntimeError("service provisioning failed")
                    time.sleep(30)
                else:
                    raise RuntimeError("bounded provisioning window exhausted")
                for operation in run.plans[tier]["operations"][3:13]:
                    result = run.request(tier, operation)
                    if result["status"] not in operation["expectedStatuses"]:
                        raise RuntimeError(
                            "experiment request rejected; no paid retries or add-ons"
                        )
                    if operation["id"] == "upload-six":
                        values = (result["body"] or {}).get("value", [])
                        if len(values) != 6 or any(v.get("status") is not True for v in values):
                            raise RuntimeError("partial ingestion; no query evidence claimed")
                run.append({"kind": "basket_complete", "tier": tier})
                return
        raise RuntimeError("no acceptable service created")
    finally:
        (run.directory / "cleanup.trigger").write_text("cleanup now", "utf-8")
        cleanup.wait(timeout=600)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("execute", "cleanup"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    current = Run(args.directory)
    if args.mode == "cleanup":
        current.cleanup()
    else:
        execute(current)
