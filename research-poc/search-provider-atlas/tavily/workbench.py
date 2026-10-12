"""Offline case inspection and synthetic lifecycle engine; no provider transport."""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from controls import Ledger, amount, default_ledger, digest, encode, lock
from transport import dispatch

ROOT = Path(__file__).resolve().parent
SyntheticTransport = Callable[[str, str, dict[str, Any]], dict[str, Any]]


def fingerprint(case: dict[str, Any]) -> str:
    return digest(encode(case))


def run_synthetic(
    case: dict[str, Any], ledger: Ledger, transport: SyntheticTransport, max_polls: int = 3
) -> dict[str, Any]:
    """Injectable engineering test seam. Cannot activate the disabled CLI transport.

    Holds never release. Research timeout leaves the task open; no fictitious cancel.
    Client disconnect or unknown create outcome fences subsequent admissions.
    """
    if max_polls < 1 or max_polls > 12 or case.get("interface") != "REST":
        raise ValueError("unsupported synthetic lifecycle")
    if case.get("status") == "BLOCKED" or case.get("body", {}).get("stream"):
        raise ValueError("blocked lifecycle; streaming recovery contract is unknown")
    op = case["id"]
    with lock(ledger.path.with_suffix(".execution.lock")):
        ledger.reserve(op, fingerprint(case), case["reserve_credits"], case["reserve_usd"])
        try:
            result = transport(case["method"], case["path"], case["body"])
            if case["path"] == "/research":
                job_id = result.get("request_id")
                if not isinstance(job_id, str) or not job_id:
                    raise ValueError("unknown research task identity")
                ledger.record(kind="job", operation=op, job_id=job_id, family="research")
                for _ in range(max_polls):
                    result = transport("GET", f"/research/{job_id}", {"include_usage": True})
                    if result.get("status") in {"completed", "failed"}:
                        ledger.record(
                            kind="cleanup_verified",
                            operation=op,
                            job_id=job_id,
                            meaning="terminal execution observed; retained state NOT deleted",
                        )
                        break
                else:
                    ledger.record(kind="outcome", operation=op, status="UNRESOLVED")
                    return result
            usage = result.get("usage", {}).get("credits")
            breached = usage is not None and amount(str(usage)) > amount(case["reserve_credits"])
            ledger.record(
                kind="outcome",
                operation=op,
                status="OBSERVED_SYNTHETIC",
                observed_credits=str(usage) if usage is not None else None,
                bound_breached=breached,
            )
            return result
        except Exception:
            ledger.record(kind="outcome", operation=op, status="AMBIGUOUS")
            raise RuntimeError("synthetic outcome ambiguous; reconciliation required") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "inspect", "budget", "seal", "execute"])
    parser.add_argument("case", nargs="?")
    args = parser.parse_args()
    if args.command == "execute":
        dispatch()  # Before credential reads, networking, or ledger creation.
    plan = json.loads((ROOT / "plan.json").read_bytes())
    if args.command == "plan":
        print(json.dumps(plan, indent=2))
    elif args.command == "inspect":
        print(json.dumps(next(c for c in plan["cases"] if c["id"] == args.case), indent=2))
    elif args.command == "seal":
        print(json.dumps(default_ledger().seal()))
    else:
        ledger = default_ledger()
        with lock(ledger.path.with_suffix(".lock")):
            events = ledger.events()
            print(
                json.dumps(
                    {
                        "authority": {"credits": "0", "usd": "0"},
                        "reserved_credits": str(ledger.exposure(events, "credits")),
                        "reserved_usd": str(ledger.exposure(events, "usd")),
                        "unresolved_jobs": sorted(ledger.open_jobs(events)),
                    }
                )
            )


if __name__ == "__main__":
    main()
