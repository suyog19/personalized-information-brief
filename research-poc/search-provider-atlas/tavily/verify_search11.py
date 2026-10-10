"""Verify the exact, unauthorised Search11 activation record without network access."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from controls import digest
from workbench import fingerprint

ROOT = Path(__file__).resolve().parent


def main() -> None:
    folder = ROOT / "activation/search11-20261010-v1"
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for name, checksum in manifest["artifacts"].items():
        assert Path(name).name == name
        assert digest((folder / name).read_bytes()) == checksum
    for name, checksum in manifest["reviewed_code_hashes"].items():
        assert digest((ROOT / name).read_bytes()) == checksum
    record = json.loads((folder / "activation.json").read_bytes())
    assert record["authority"] == {"credits": "0", "usd": "0", "dispatch": False}
    assert record["proposed_credit_ceiling"] == "11"
    assert (folder / "ledger-floor.jsonl").read_bytes() == b""
    original = json.loads((ROOT / "plan.json").read_bytes())
    expected = original["cases"][:8] + [original["cases"][15]]
    assert record["cases"] == expected and len(expected) == 9
    assert sum(Decimal(c["reserve_credits"]) for c in expected) == 11
    assert all(c["path"] == "/search" and c["reserve_usd"] == "0" for c in expected)
    assert record["operation_bindings"] == [
        {
            "id": c["id"],
            "case_sha256": fingerprint(c),
            "credit_hold": c["reserve_credits"],
            "usd_hold": "0",
        }
        for c in expected
    ]
    old = ROOT / "evidence/TVL-CORE1-PREFLIGHT-STOP"
    for name, checksum in record["previous_evidence_hashes"].items():
        assert digest((old / name).read_bytes()) == checksum
    account = record["account_preflight"]
    assert account["both_paygo_controls_off"] and account["auto_upgrade_off"]
    assert account["exact_user_environment_key_matches_sole_dashboard_key"]
    assert account["remaining_existing_credits"] == account["plan_limit"] - account["plan_usage"]
    assert account["remaining_existing_credits"] >= 11
    assert not account["comparison_fingerprint_retained"]
    assert not account["credential_value_returned_printed_or_persisted"]
    assert record["remaining_blockers"]
    print(
        json.dumps(
            {
                "cases": 9,
                "proposed_credits": "11",
                "proposed_usd": "0",
                "authority": "0",
                "dispatch": False,
                "prior_evidence_unchanged": True,
            }
        )
    )


if __name__ == "__main__":
    main()
