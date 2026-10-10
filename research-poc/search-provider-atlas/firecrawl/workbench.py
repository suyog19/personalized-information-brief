"""Prepared execution engine. The current CLI has zero provider dispatch authority."""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from controls import Ledger, amount, default_ledger, digest, encode, lock, redact

ROOT = Path(__file__).resolve().parent
LIVE_AUTHORIZED = False
Transport = Callable[[str, str, dict[str, Any]], dict[str, Any]]


def run_case(
    case: dict[str, Any],
    ledger: Ledger,
    transport: Transport,
    pause: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Injected transport exercises reservations/lifecycles offline; no network here."""
    if case["admission"] != "PROPOSED":
        raise ValueError("capability cannot yet be safely admitted")
    operation = case["id"]
    fingerprint = digest(encode(case))
    with lock(ledger.path.with_suffix(".execution.lock")):
        event = ledger.reserve(operation, fingerprint, case["reserve_credits"], case["reserve_usd"])
        results: list[dict[str, Any]] = []
        job: str | None = None
        cleanup_attempted = False
        try:
            for step in case["steps"]:
                path = step["path"]
                if "{id}" in path:
                    if job is None:
                        raise ValueError("missing provider job identifier")
                    path = path.replace("{id}", job)
                response = transport(step["method"], path, step.get("body", {}))
                if step.get("verify_terminal"):
                    policy = case.get("poll_policy", {"max_reads": 1, "interval_seconds": 0})
                    for _ in range(policy["max_reads"] - 1):
                        if response.get("status") in {"completed", "failed", "cancelled"}:
                            break
                        pause(policy["interval_seconds"])
                        response = transport("GET", path, {})
                results.append(redact(response))
                if step.get("register"):
                    identifier = response.get("id") or response.get("sessionId")
                    if (
                        not isinstance(identifier, str)
                        or not identifier
                        or any(
                            c
                            not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-"
                            for c in identifier
                        )
                    ):
                        raise ValueError("ambiguous provider resource identifier")
                    job = identifier
                    ledger.record(
                        kind="job",
                        operation=operation,
                        job_id=job,
                        family=case["family"],
                        cleanup_path=case["cleanup_path"],
                    )
                if step.get("cleanup_attempt"):
                    cleanup_attempted = True
                    ledger.record(
                        kind="cleanup_attempt",
                        operation=operation,
                        job_id=job,
                        response=redact(response),
                    )
                if step.get("verify_terminal"):
                    if response.get("status") not in {
                        "completed",
                        "failed",
                        "cancelled",
                        "deleted",
                    }:
                        cleanup_path = case["cleanup_path"].replace("{id}", job or "")
                        cleanup_attempted = True
                        cleanup = transport("DELETE", cleanup_path, {})
                        ledger.record(
                            kind="cleanup_attempt",
                            operation=operation,
                            job_id=job,
                            response=redact(cleanup),
                        )
                        raise ValueError("resource remains active; cleanup must be reconciled")
                    ledger.record(
                        kind="cleanup_verified",
                        operation=operation,
                        job_id=job,
                        status=response["status"],
                    )
                if step.get("verify_absent"):
                    sessions = response.get("sessions")
                    if not isinstance(sessions, list) or any(
                        not isinstance(s, dict)
                        or (s.get("id") == job and s.get("status") != "destroyed")
                        for s in sessions
                    ):
                        raise ValueError("browser deletion not verified")
                    ledger.record(
                        kind="cleanup_verified", operation=operation, job_id=job, status="deleted"
                    )
            usage = sum(
                amount(str(r.get("creditsUsed", r.get("creditsBilled", 0)))) for r in results
            )
            breach = usage > amount(case["reserve_credits"])
            ledger.record(
                kind="outcome",
                operation=operation,
                status="SUCCEEDED",
                bound_breached=breach,
                reserve_seq=event["seq"],
            )
            return {
                "operation": operation,
                "scope": "injected transport; offline test only",
                "responses": results,
                "bound_breached": breach,
            }
        except Exception:
            if job is not None and not cleanup_attempted:
                # One nonbillable cancellation attempt; never repeat a create/execute.
                # Acknowledgement is not proof of cleanup: the job remains fenced.
                try:
                    cleanup = transport("DELETE", case["cleanup_path"].replace("{id}", job), {})
                    ledger.record(
                        kind="cleanup_attempt",
                        operation=operation,
                        job_id=job,
                        response=redact(cleanup),
                    )
                except Exception:
                    ledger.record(
                        kind="cleanup_attempt",
                        operation=operation,
                        job_id=job,
                        response={"status": "UNKNOWN"},
                    )
            ledger.record(
                kind="outcome", operation=operation, status="AMBIGUOUS", reserve_seq=event["seq"]
            )
            raise ValueError("ambiguous dispatch; no retry; manual recovery required") from None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "run", "budget", "seal"])
    parser.add_argument("case", nargs="?")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    plan = json.loads((ROOT / "plan.json").read_text(encoding="utf-8"))
    if args.command == "plan":
        print(json.dumps(plan, indent=2))
    elif args.command == "run":
        case = next((c for c in plan["cases"] if c["id"] == args.case), None)
        if case is None:
            raise ValueError("unknown fixed case")
        if args.execute:
            # Before credential access, ledger mutation, DNS, sockets or resource creation.
            raise ValueError("no Firecrawl execution authorized; reviewed activation required")
        print(json.dumps({"dry_run": True, "provider_dispatch": False, "case": case}, indent=2))
    elif args.command == "budget":
        ledger = default_ledger()
        with lock(ledger.path.with_suffix(".lock")):
            rows = ledger.events()
        print(
            json.dumps(
                {
                    "approved_credits": "0",
                    "approved_usd": "0",
                    "reserved_credits": str(ledger.exposure(rows, "credits")),
                    "reserved_usd": str(ledger.exposure(rows, "usd")),
                    "open_jobs": sorted(ledger.open_jobs(rows)),
                }
            )
        )
    else:
        default_ledger().seal()
        print("Offline tranche sealed; this grants no execution authority.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print(json.dumps({"status": "REFUSED", "reason": str(error)}))
        raise SystemExit(2) from None
