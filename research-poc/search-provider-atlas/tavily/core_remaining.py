"""Remaining Core only: fixed 18-credit partition, no historical Search replay."""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from campaign import CampaignLedger, credential, once
from campaign import bundle as base_bundle
from controls import digest, encode, lock, redact
from evidence import verify_bundle
from fixture_pages import ORIGIN, ROOT, bind_cases, verify_local

DIRECTORY = ROOT / "campaign/core18-pages-20261010-v1"
DEPLOYMENT = ROOT / "hosting/cloudflare-pages-deployment-20261010-v1"


def ledger_path() -> Path:
    return (
        Path(os.environ["LOCALAPPDATA"])
        / "PII-Research-Budgets/tavily-core18-pages-20261010-v1/ledger.jsonl"
    )


def validate(directory: Path) -> dict[str, Any]:
    verify_local()
    if directory.resolve() != DIRECTORY.resolve():
        raise ValueError("only the fixed reviewed activation may dispatch")
    manifest = json.loads((directory / "manifest.json").read_bytes())
    for root, entries in (
        (directory, manifest["artifacts"]),
        (ROOT, manifest["code"]),
        (DEPLOYMENT, manifest["deployment"]),
    ):
        for name, checksum in entries.items():
            path = root / name
            if (
                not path.resolve().is_relative_to(root.resolve())
                or digest(path.read_bytes()) != checksum
            ):
                raise ValueError("immutable activation dependency changed")
    activation: dict[str, Any] = json.loads((directory / "activation.json").read_bytes())
    if activation["authority"] != {
        "credits": "18",
        "usd": "0",
        "dispatch": True,
        "historical": "11",
        "research_locked": "220",
        "aggregate": "249",
    }:
        raise ValueError("fixed financial partition changed")
    if activation["cases"] != bind_cases(ORIGIN) or activation["eligible"] != [
        c["id"] for c in activation["cases"]
    ]:
        raise ValueError("remaining case basket changed")
    if Path(activation["ledger_path"]).resolve() != ledger_path().resolve():
        raise ValueError("alternate ledger/replay attempt")
    account = activation["account"]
    if (
        not all(account[k] for k in ("key_match", "free", "paygo_off", "auto_upgrade_off"))
        or account["available_credits"] < 238
    ):
        raise ValueError("account cash/credit gate")
    if (
        not 0
        <= (datetime.now(UTC) - datetime.fromisoformat(account["verified_at"])).total_seconds()
        < 3600
    ):
        raise ValueError("account preflight stale")
    history = ROOT / "campaign/consolidated-20261010-v1/ledger-snapshot.jsonl"
    if (
        digest(history.read_bytes())
        != "437ee41ae44b60e640d89f8f9314206ac96ef68097918ea918d91ef7079c4387"
    ):
        raise ValueError("historical sealed exposure changed")
    fixture = json.loads((DEPLOYMENT / "fixture-verification.json").read_bytes())
    if (
        fixture["origin"] != ORIGIN
        or not fixture["strict_tls"]
        or not fixture["canonical_graph_verified"]
    ):
        raise ValueError("fixture readiness gate")
    return activation


def bundle(*args: Any, **kwargs: Any) -> dict[str, Any]:
    result = base_bundle(*args, **kwargs)
    base, identity = args[:2]
    secret = args[8] if len(args) > 8 else kwargs.get("secret", "")
    owned = []
    for row in result.get("results", []):
        if isinstance(row, dict) and isinstance(row.get("url"), str):
            parts = urlsplit(row["url"])
            if (
                parts.scheme == "https"
                and parts.netloc == urlsplit(ORIGIN).netloc
                and parts.path
                in {
                    "/atlas/",
                    "/atlas/a",
                    "/atlas/b",
                    "/atlas/table",
                    "/atlas/a.html",
                    "/atlas/b.html",
                    "/atlas/table.html",
                }
            ):
                owned.append(
                    {k: row[k] for k in ("url", "title", "raw_content", "content") if k in row}
                )
    failed = [
        {k: row[k] for k in ("url", "error", "status") if k in row}
        for row in result.get("failed_results", [])
        if isinstance(row, dict)
    ]
    safe = redact({"owned_cc0_results": owned, "failed_results": failed}, secret)
    target = Path(base) / identity
    raw = encode(safe) + b"\n"
    (target / "owned-fixture-observations.json").write_bytes(raw)
    manifest = json.loads((target / "manifest.json").read_bytes())
    manifest["artifacts"]["owned-fixture-observations.json"] = digest(raw)
    manifest["rights"] += "; owned fixture extracts retained under CC0; unrelated prose omitted"
    (target / "manifest.json").write_bytes(encode(manifest) + b"\n")
    return result


def run(directory: Path, operation: str) -> dict[str, Any]:
    activation = validate(directory)
    case = next(c for c in activation["cases"] if c["id"] == operation)
    if case["interface"] != "REST" or case["path"] not in {"/extract", "/map", "/crawl"}:
        raise ValueError("remaining REST only")
    ledger = CampaignLedger(ledger_path(), "18", "0")
    secret = credential()
    with lock(ledger.path.with_suffix(".execution.lock")):
        hold = ledger.reserve(operation, digest(encode(case)), case["reserve_credits"], "0")
        start = time.monotonic()
        try:
            status, wire, headers = once("POST", case["path"], case["body"], secret)
            result = bundle(
                directory / "evidence",
                operation,
                case,
                status,
                wire,
                headers,
                hold["sha256"],
                time.monotonic() - start,
                secret,
            )
            usage = result.get("usage", {}).get("credits")
            ambiguous = (
                status != 200 or usage is None or result.get("status") in {"pending", "in_progress"}
            )
            ledger.observed(
                operation, str(usage) if usage is not None else None, ambiguous=ambiguous
            )
            if ambiguous or any(r.get("bound_breached") for r in ledger.events()):
                raise ValueError("unexpected billing or asynchronous Core outcome")
            return {
                "operation": operation,
                "http_status": status,
                "usage": usage,
                "results": len(result.get("results", [])),
            }
        except Exception:
            if not any(
                r["kind"] == "outcome" and r["operation"] == operation for r in ledger.events()
            ):
                ledger.observed(operation, None, ambiguous=True)
            raise RuntimeError("remaining Core fenced; never retry") from None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["verify", "execute", "seal"])
    parser.add_argument("operation", nargs="?")
    args = parser.parse_args()
    validate(DIRECTORY)
    if args.action == "execute":
        if args.operation is None:
            parser.error("operation required")
        result = run(DIRECTORY, args.operation)
    elif args.action == "seal":
        result = CampaignLedger(ledger_path(), "18", "0").close_campaign()
    else:
        for path in (DIRECTORY / "evidence").glob("*/manifest.json"):
            verify_bundle(path.parent)
        result = {
            "valid": True,
            "dispatches": len(
                [
                    r
                    for r in CampaignLedger(ledger_path(), "18", "0").events()
                    if r["kind"] == "reserve"
                ]
            ),
        }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
