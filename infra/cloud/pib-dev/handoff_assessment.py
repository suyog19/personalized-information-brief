"""Offline preservation assessment, NEVER deployment/admission/settlement authority.

Input is a private, content-free operator observation, not a trusted runtime fence.
This module neither connects to AWS/DB/providers nor changes release/ledger files.
"""

import argparse
import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

VERSION = "pib-dev-preservation-assessment-v0.1"
COUNTS = (
    "active_runs",
    "active_operations",
    "pending_outbox",
    "open_interactions",
    "active_schedules",
    "pending_occurrences",
    "incomplete_presentations",  # Expired leases can still be reclaimed.
    "active_conversations",
    "advisory_locks",
    "prepared_transactions",
    "pending_background_work",
    "enabled_providers",
)
WITNESSES = (
    "runtime_history",
    "research_history",
    "financial_ledgers",
    "local_model_ledger",
    "protected_configuration",
    "credentials",
    "release_manifest",
)


def amount(value: Any) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("Invalid financial amount")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("Invalid financial amount") from None
    if not number.is_finite() or number < 0:
        raise ValueError("Invalid financial amount")
    return number


def fingerprint(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def assess(observation: dict[str, Any]) -> dict[str, Any]:
    """Classify a snapshot. A clean snapshot STILL cannot authorize handoff."""
    blockers: list[str] = []
    obligations: list[dict[str, str]] = []
    if observation.get("version") != VERSION:
        blockers.append("observation_version")
    counts = observation.get("counts", {})
    for key in COUNTS:
        if type(counts.get(key)) is not int or counts[key] != 0:
            blockers.append(key)
    for key in ("same_schema", "financial_runtime_unchanged", "retained_rollback_verified"):
        if observation.get(key) is not True:
            blockers.append(key)
    witnesses = observation.get("witnesses", {})
    for key in WITNESSES:
        if not isinstance(witnesses.get(key), str) or not re.fullmatch(
            r"[a-f0-9]{64}", witnesses[key]
        ):
            blockers.append("witness:" + key)
    calls = observation.get("local_calls")
    if not isinstance(calls, list):
        blockers.append("local_calls")
    else:
        for call in calls:
            try:
                if call["status"] != "COMPLETED":
                    raise ValueError("Unsettled local call")
                amount(call["charged_usd"])
                for key in ("input_tokens", "output_tokens"):
                    if type(call.get(key)) is not int or call[key] < 0:
                        raise ValueError("Incomplete local usage")
            except (KeyError, TypeError, ValueError):
                blockers.append("local_call_unsettled_or_invalid")
    financial_blockers, obligations = validate_obligations(observation.get("unresolved_operations"))
    blockers.extend(financial_blockers)
    return {
        "version": VERSION,
        "deployment_recommendation": "HOLD",
        "snapshot_preservation_compatible": not blockers,
        "blockers": sorted(set(blockers)),
        "retained_obligations": obligations,
        "observation_sha256": fingerprint(observation),
        "required_next_step": "Approved admission fence, graceful drain and frozen recheck",
    }


def validate_obligations(records: Any) -> tuple[list[str], list[dict[str, str]]]:
    """Shared strict retained-obligation checks; never settles or releases money."""
    blockers: list[str] = []
    obligations: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    held_by_run: dict[str, tuple[Decimal, int, Decimal, int]] = {}
    if not isinstance(records, list):
        blockers.append("unresolved_operations")
        records = []
    for record in records:
        try:
            identity = (record["run_id"], record["operation_ref"])
            if any(not isinstance(x, str) or not x for x in identity) or identity in seen:
                raise ValueError("Missing/duplicate identity")
            seen.add(identity)
            if (
                record["status"] != "FAILED"
                or record["run_status"] != "FAILED"
                or record["kind"] != "MODEL"
                or record["financial_outcome"] != "UNRESOLVED"
                or record["record_run_id"] != identity[0]
                or record["receipt_operation_ref"] != identity[1]
                or record["request_fingerprint"] != record["stored_fingerprint"]
                or not isinstance(record["request_fingerprint"], str)
                or not re.fullmatch(r"[a-f0-9]{64}", record["request_fingerprint"])
                or record["phase"] not in {"DISPATCH", "AFTER_RESPONSE"}
            ):
                raise ValueError("Inconsistent terminal receipt")
            reserve = amount(record["reserved_usd"])
            tokens = record["reserved_tokens"]
            run_reserve = amount(record["run_reserved_usd"])
            run_tokens = record["run_reserved_tokens"]
            if reserve <= 0 or type(tokens) is not int or tokens <= 0:
                raise ValueError("Missing conservative reservation")
            if type(run_tokens) is not int or run_tokens < 0:
                raise ValueError("Invalid run reservation")
            if record["research_linked"] is not True:
                raise ValueError("Unsupported unlinked obligation")
            if (
                type(record["research_match_count"]) is not int
                or record["research_match_count"] != 1
                or record["research_actual_usd"] is not None
                or amount(record["research_reserved_usd"]) != reserve
                or record["research_fingerprint"] != record["request_fingerprint"]
            ):
                raise ValueError("Mismatched research reservation")
            previous = held_by_run.get(identity[0], (Decimal(0), 0, run_reserve, run_tokens))
            if previous[2:] != (run_reserve, run_tokens):
                raise ValueError("Inconsistent parent reservation")
            held_by_run[identity[0]] = (
                previous[0] + reserve,
                previous[1] + tokens,
                run_reserve,
                run_tokens,
            )
            obligations.append({"identity_sha256": fingerprint(identity), "held_usd": str(reserve)})
        except (KeyError, TypeError, ValueError):
            blockers.append("unresolved_operation_invalid")
    if any(
        cost > held or tokens > held_tokens
        for cost, tokens, held, held_tokens in held_by_run.values()
    ):
        blockers.append("parent_reservation_insufficient")
    return blockers, obligations


def require_unchanged(before: dict[str, Any], after: dict[str, Any]) -> None:
    """Detect drift between two operator observations; never grants deployment."""
    if not all(assess(value)["snapshot_preservation_compatible"] for value in (before, after)):
        raise ValueError("Unsafe or incomplete observation")
    if before != after:
        raise ValueError("Observation changed; preserve records and investigate")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    before = json.loads(args.observation.read_text(encoding="utf-8"))
    if args.compare:
        require_unchanged(before, json.loads(args.compare.read_text(encoding="utf-8")))
    print(json.dumps(assess(before), sort_keys=True))


if __name__ == "__main__":
    main()
