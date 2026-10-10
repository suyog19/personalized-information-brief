"""Offline integrity/accounting verification. No provider calls or credentials used."""

import json
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

import workbench as w


def verify(root):
    rows = []
    ledger = w.Ledger(root / "evidence/budget-ledger.jsonl")
    events = ledger.events()
    reservations = {e["operation"]: e for e in events if e["kind"] == "reserve"}
    outcomes = {e["operation"]: e for e in events if e["kind"] == "outcome"}
    for path in sorted((root / "evidence").glob("*/manifest.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for filename in ("request.json", "response.json"):
            if w.digest((path.parent / filename).read_bytes()) != manifest["sha256"][filename]:
                raise ValueError("artifact checksum mismatch")
        op = manifest["evidence_id"]
        if manifest["ledger"]["reserve_seq"] != reservations[op]["seq"]:
            raise ValueError("reservation reference mismatch")
        if manifest["ledger"]["outcome_seq"] != outcomes[op]["seq"]:
            raise ValueError("outcome reference mismatch")
        request = json.loads((path.parent / "request.json").read_text(encoding="utf-8"))
        response = json.loads((path.parent / "response.json").read_text(encoding="utf-8"))
        fingerprint = w.digest(
            w.encode(
                {
                    "url": request["url"],
                    "body": request["body"],
                    "auth": request["auth_mode"] == "api-key-header",
                }
            )
        )
        if fingerprint != reservations[op]["fingerprint"]:
            raise ValueError("request fingerprint mismatch")
        if op.startswith("EXA-EXEC-"):
            amount = w.reserve_cost(urlsplit(request["url"]).path, request["body"])
            if amount != Decimal(manifest["ledger"]["reserve_usd"]):
                raise ValueError("cost admission mismatch")
        rows.append(
            {
                "evidence_id": op,
                "classification": manifest["classification"],
                "http_status": manifest["http_status"],
                "rpc_status": manifest["rpc_status"],
                "elapsed_ms": manifest["elapsed_ms"],
                "provider_estimated_usd": manifest["provider_estimated_usd"],
                "reserved_usd": manifest["ledger"]["reserve_usd"],
                "result_count": len(response.get("results", [])),
                "manifest_sha256": w.digest(path.read_bytes()),
            }
        )
    exposure = w.Ledger.exposure(events)
    if exposure > w.TRANCHE or exposure > w.OVERALL:
        raise ValueError("authorized exposure ceiling exceeded")
    for path in (root / "schemas").glob("*-manifest.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if (
            "schema_sha256" in manifest
            and w.digest((root / "schemas/rest-openapi.json").read_bytes())
            != manifest["schema_sha256"]
        ):
            raise ValueError("OpenAPI checksum mismatch")
    for mode in ("default", "advanced"):
        name = "EXA-MCP-keyless-" + mode
        retained = json.loads(
            (root / "evidence" / (name + "-tools-list") / "response.json").read_text(
                encoding="utf-8"
            )
        )["result"]
        if retained != json.loads(
            (root / "schemas" / (name + "-tools.json")).read_text(encoding="utf-8")
        ):
            raise ValueError("derived MCP catalog diverges from live response")
    expected_paid = {"EXA-EXEC-" + k for k in w.CASES}
    observed_paid = {x["evidence_id"] for x in rows if x["evidence_id"].startswith("EXA-EXEC-")}
    if expected_paid != observed_paid:
        raise ValueError("execution basket incomplete")
    estimate = sum((Decimal(x["provider_estimated_usd"] or "0") for x in rows), Decimal(0))
    summary = {
        "verified_at": w.now(),
        "artifacts": rows,
        "provider_estimated_total_usd": str(estimate),
        "retained_exposure_usd": str(exposure),
        "reservation_above_estimate_usd": str(exposure - estimate),
        "remaining_tranche_usd": str(w.TRANCHE - exposure),
        "remaining_overall_usd": str(w.OVERALL - exposure),
        "sealed": any(e["kind"] == "seal" for e in events),
        "ledger_sha256": w.digest(ledger.path.read_bytes()),
        "billing_reconciled": False,
        "network_calls_during_verification": 0,
    }
    return summary


def main():
    root = Path(__file__).resolve().parent
    summary = verify(root)
    w.save(root / "evidence/index.json", summary)
    schemas = {
        p.name: w.digest(p.read_bytes())
        for p in sorted((root / "schemas").glob("*.json"))
        if p.name != "index.json"
    }
    w.save(
        root / "schemas/index.json",
        {
            "captured_artifact_sha256": schemas,
            "generated_at": w.now(),
            "note": (
                "Individual manifests and live discovery bundles "
                "carry capture times and provenance."
            ),
        },
    )
    w.save(root / "plan.json", w.plan())
    print(json.dumps({k: v for k, v in summary.items() if k != "artifacts"}, indent=2))


if __name__ == "__main__":
    main()
