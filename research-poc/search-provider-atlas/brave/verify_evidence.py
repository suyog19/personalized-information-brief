"""Read-only offline verification; never dispatches or changes the budget authority."""

from __future__ import annotations

import argparse
import base64
import json
import re
import urllib.parse
from decimal import Decimal
from pathlib import Path

from controls import OVERALL, ROOT, TRANCHE, Ledger, credential, digest, encode
from workbench import CASES, rest_request


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def leak_scan(root, secret=""):
    inspected = 0
    for p in root.rglob("*"):
        if not p.is_file() or any(
            part in (".local", "__pycache__", ".mypy_cache", ".ruff_cache", ".venv")
            for part in p.parts
        ):
            continue
        data = p.read_bytes()
        if p.parent.name == "execution-source":
            source = load(p)
            data += b"".join(
                base64.b64decode(x["base64"], validate=True) for x in source["files"].values()
            )
        if secret:
            for value in (
                secret,
                urllib.parse.quote(secret, safe=""),
                urllib.parse.quote_plus(secret),
                base64.b64encode(secret.encode()).decode(),
            ):
                require(value.encode() not in data, "credential leak detected; path suppressed")
        # No literal live credential/header assignments; fixtures/placeholders are allowed.
        require(
            not re.search(rb'(?i)"X-Subscription-Token"\s*:\s*"[A-Za-z0-9_-]{20,}"', data),
            "literal credential pattern",
        )
        require(not re.search(rb"(?i)Bearer\s+[A-Za-z0-9_-]{24,}", data), "literal bearer pattern")
        inspected += 1
    return inspected


def verify(root=ROOT, secret=""):
    root = Path(root)
    rows = Ledger(root / "evidence/budget-ledger.jsonl").events()
    require(bool(rows) and rows[-1]["kind"] == "seal", "unsealed tranche")
    reservations = {e["operation"]: e for e in rows if e["kind"] == "reserve"}
    outcomes = {e["operation"]: e for e in rows if e["kind"] == "outcome"}
    require(len(reservations) == sum(e["kind"] == "reserve" for e in rows), "repeated identity")
    require(len(outcomes) == sum(e["kind"] == "outcome" for e in rows), "repeated outcome")
    require(
        len({e["fingerprint"] for e in reservations.values()}) == len(reservations),
        "repeated fingerprint",
    )
    exposure = Decimal(0)
    sealed = False
    for e in rows:
        if e["kind"] == "seal":
            sealed = True
        elif e["kind"] == "reserve":
            amount = Decimal(e["reserve_usd"])
            require(not sealed and amount.is_finite() and amount >= 0, "invalid admission")
            exposure += amount
            require(exposure == Decimal(e["cumulative_usd"]), "cumulative exposure mismatch")
            require(exposure <= TRANCHE and exposure <= OVERALL, "budget ceiling")
            require(Decimal(e["tranche_ceiling_usd"]) == TRANCHE, "tranche changed")
            require(Decimal(e["overall_ceiling_usd"]) == OVERALL, "overall changed")
    checked = []
    for p in sorted((root / "evidence").glob("*/manifest.json")):
        manifest = load(p)
        op = manifest["evidence_id"]
        require(op == p.parent.name and op in reservations and op in outcomes, "evidence identity")
        for name, field in (
            ("request.json", "request_sha256"),
            ("response.json", "response_sha256"),
            ("response-readable.md", "readable_sha256"),
        ):
            require(digest((p.parent / name).read_bytes()) == manifest[field], op + " " + name)
        request = load(p.parent / "request.json")
        require(
            digest(encode(request)) == manifest["fingerprint"] == reservations[op]["fingerprint"],
            "request fingerprint",
        )
        require(manifest["ledger"]["reserve_seq"] == reservations[op]["seq"], "reserve linkage")
        require(manifest["ledger"]["outcome_seq"] == outcomes[op]["seq"], "outcome linkage")
        require(outcomes[op]["reserve_seq"] == reservations[op]["seq"], "outcome admission")
        require(outcomes[op]["status"] == manifest["execution_status"], "status mismatch")
        require(
            Decimal(manifest["ledger"]["reserve_usd"]) == Decimal(reservations[op]["reserve_usd"]),
            "reservation mismatch",
        )
        if op.startswith("BRV-REST-"):
            case = op.removeprefix("BRV-REST-")
            require(request == rest_request(case), "executed REST input differs from plan")
            require(
                Decimal(CASES[case][4]) == Decimal(reservations[op]["reserve_usd"]),
                "REST bound differs from plan",
            )
            response = load(p.parent / "response.json")
            require("https://" not in json.dumps(response), "result URL persisted")
        checked.append(op)
    expected = {"BRV-REST-" + k for k in CASES} | {"BRV-MCP-catalog", "BRV-MCP-web"}
    require(set(checked) == set(reservations) == set(outcomes) == expected, "incomplete evidence")
    for revision in ("catalog", "paid"):
        source = load(root / f"execution-source/{revision}.json")
        for entry in source["files"].values():
            require(
                digest(base64.b64decode(entry["base64"], validate=True)) == entry["sha256"],
                "execution source hash",
            )
    index = load(root / "artifact-index.json")
    files = index["sha256"]
    for path, checksum in files.items():
        target = (root / path).resolve()
        require(target.is_relative_to(root.resolve()), "unsafe indexed path")
        require(digest(target.read_bytes()) == checksum, "artifact hash: " + path)
    require(
        all(
            str(p.relative_to(root).as_posix()) in files
            for p in (root / "evidence").rglob("*")
            if p.is_file()
        ),
        "unindexed evidence",
    )
    scanned = leak_scan(root, secret)
    return {
        "passed": True,
        "operations": len(checked),
        "artifacts": len(files),
        "retained_exposure_usd": str(exposure),
        "sealed": True,
        "network_calls": 0,
        "leak_scanned_files": scanned,
        "exact_user_credential_checked": bool(secret),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--credential-check",
        action="store_true",
        help="compare artifacts with HKCU credential in memory; never output it",
    )
    args = parser.parse_args()
    try:
        print(json.dumps(verify(secret=credential() if args.credential_check else ""), indent=2))
    except (ValueError, OSError, KeyError):
        print("Evidence verification failed; no network call. Sensitive details suppressed.")
        raise SystemExit(2) from None
