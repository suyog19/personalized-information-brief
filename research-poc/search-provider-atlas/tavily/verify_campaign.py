"""Offline verification of committed campaign evidence and permanent reservations."""

from __future__ import annotations

import json
import re
from pathlib import Path

from campaign import CampaignLedger, validate
from controls import amount, digest, encode
from evidence import verify_bundle
from recovery import validate_activation

ROOT = Path(__file__).resolve().parent


def main() -> None:
    directory = ROOT / "campaign/consolidated-20261010-v1"
    activation = validate(directory)
    closure = json.loads((directory / "closure.json").read_bytes())
    ledger = CampaignLedger(directory / "ledger-snapshot.jsonl", "249", "0")
    rows = ledger.events()
    assert rows[-1]["kind"] == "seal" and not rows[-1]["fenced"]
    assert not ledger.open_jobs(rows)
    assert str(ledger.exposure(rows, "credits")) == "11"
    assert str(ledger.exposure(rows, "usd")) == "0"
    assert digest(ledger.path.read_bytes()) == closure["ledger_sha256"]
    holds = {r["operation"]: r for r in rows if r["kind"] == "reserve"}
    assert len(holds) == 9 and set(holds) == set(activation["eligible"])
    assert len([r for r in rows if r["kind"] == "outcome"]) == 9
    assert closure["account"]["used_after"] - closure["account"]["used_before"] == 11
    assert closure["account"]["remaining_after"] == 979
    assert closure["account"]["paygo_off"] and closure["account"]["auto_upgrade_off"]
    assert len(closure["not_dispatched"]) == 10
    cases = {c["id"]: c for c in activation["cases"]}
    usage = 0
    for identity, hold in holds.items():
        target = directory / "evidence" / identity
        verify_bundle(target)
        manifest = json.loads((target / "manifest.json").read_bytes())
        request = json.loads((target / "request.json").read_bytes())
        result = json.loads((target / "response.json").read_bytes())
        assert manifest["evidence_level"] == "EXECUTED" and manifest["provider_execution"]
        assert manifest["reservation_sha256"] == hold["sha256"]
        assert hold["fingerprint"] == digest(encode(cases[identity]))
        assert request["body"] == cases[identity]["body"]
        assert result["http_status"] == 200 and result["request_id"]
        assert "content" not in encode(result["results"]).decode()
        credits = result.get("usage", {}).get("credits") if result.get("usage") else None
        if credits is not None:
            assert amount(str(credits)) <= amount(hold["credits"])
            usage += credits
        else:
            assert identity == "mcp-search"
            mcp = json.loads((target / "mcp.json").read_bytes())
            assert mcp["parent_provider_posts"] == 1 and mcp["node_provider_connections"] == 0
            assert mcp["wire"]["body"] == cases[identity]["body"]
    assert usage == 10
    assert validate_activation(ROOT)["dispatch"] is False
    for path in directory.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"tvly-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9_-]{24,}", text)
    print(
        json.dumps(
            {
                "executed": 9,
                "successful": 9,
                "reported_rest_credits": 10,
                "account_debit": 11,
                "retained_exposure": 11,
                "cash": 0,
                "sealed": True,
                "open_jobs": 0,
                "original_history_unchanged": True,
            }
        )
    )


if __name__ == "__main__":
    main()
