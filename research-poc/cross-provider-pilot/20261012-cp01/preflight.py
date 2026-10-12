"""CP-01 admission guard. This module does not make external calls.

The eventual *local* runner must invoke require_admission before EVERY charged
operation, plus authoritative live authorization/rights/ledger state checks.
Recorded boolean approvals are not a substitute for actual runtime checks.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ADMISSION = HERE / "admission.json"
REQUIRED_PINS = {
    "research-poc/cross-provider-pilot/20261012-cp01/context-cp01-v0.1.json",
    "research-poc/cross-provider-pilot/20261012-cp01/validate_cp01.py",
    "research-poc/cross-provider-pilot/20261012-cp01/README.md",
    "research-poc/cross-provider-pilot/20261012-cp01/preflight.py",
    "research-poc/cross-provider-pilot/20261012/pilot.py",
    "research-poc/cross-provider-pilot/20261012/research-skill.md",
    "research-poc/cross-provider-pilot/20261012/evaluator.md",
    "research-poc/cross-provider-pilot/20261012-decision-safety/decision_gate.py",
}


def require_admission(admission: dict | None = None) -> dict:
    """Fail closed; initial file ALWAYS fails pending operator/runner verification."""
    a = json.loads(ADMISSION.read_text(encoding="utf-8")) if admission is None else admission
    if a.get("status") != "ADMITTED":
        raise ValueError("CP-01 has not been admitted for live paid execution")
    for key in ("source_rights_verified", "current_model_tariff_verified",
                "provider_account_tariffs_verified", "old_ledgers_reconciled_no_holds",
                "authorization_and_source_host_allowlist_ready"):
        if a.get(key) is not True:
            raise ValueError(f"CP-01 admission control incomplete: {key}")
    if (a.get("approved_shared_usd") != "5.00"
            or a.get("predecessor_ledger_conservative_usd") != "0.0785380"
            or a.get("max_incremental_conservative_usd") != "1.00"
            or a.get("max_search_requests") != 4
            or a.get("max_researcher_model_calls") != 14
            or a.get("max_evaluator_model_calls") != 3
            or a.get("max_inspected_source_documents") != 8
            or a.get("max_research_decisions") != 20
            or a.get("max_bound_recovery_cycles") != 1
            or a.get("no_managed_research") is not True
            or a.get("no_automatic_retry") is not True
            or a.get("no_billing_settings_change") is not True):
        raise ValueError("CP-01 budget or risk limits changed")
    pins = a.get("pinned_files")
    if not isinstance(pins, dict) or not REQUIRED_PINS.issubset(pins):
        raise ValueError("CP-01 required frozen file SHA256 pins missing")
    for relative, expected in pins.items():
        file = (REPO / relative).resolve()
        if not file.is_relative_to(REPO) or not file.is_file():
            raise ValueError("CP-01 invalid pinned path")
        if (not isinstance(expected, str) or len(expected) != 64
                or hashlib.sha256(file.read_bytes()).hexdigest() != expected):
            raise ValueError(f"CP-01 pinned content drift: {relative}")
    return a


if __name__ == "__main__":
    try:
        require_admission()
    except ValueError as e:
        print(f"BLOCKED: {e}")
    else:
        print("Configuration eligible; authoritative runtime checks still required")
