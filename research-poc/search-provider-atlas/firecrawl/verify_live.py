"""Offline verification of frozen live evidence and durable request linkage."""

from __future__ import annotations

import json
from typing import Any

from controls import Ledger, digest, encode, redact
from evidence import verify
from live_tranche import RUN, frozen_cases, validate_activation


def main() -> None:
    validate_activation()
    ledger = Ledger(RUN / "ledger.jsonl", "64", "0")
    rows = ledger.events()
    if rows[-1]["kind"] != "seal" or ledger.open_jobs(rows):
        raise ValueError("unsealed or open jobs")
    if ledger.exposure(rows, "credits") > 64 or ledger.exposure(rows, "usd") != 0:
        raise ValueError("budget ceiling")
    cases = {c["id"]: c for c in frozen_cases()}
    requests = {r["seq"]: r for r in rows if r["kind"] == "request"}
    bundles = list((RUN / "evidence").iterdir())
    seen: set[int] = set()
    for bundle in bundles:
        verify(bundle)
        request = json.loads((bundle / "request.json").read_bytes())
        response = json.loads((bundle / "response.json").read_bytes())
        seq = response["ledger_request_seq"]
        if seq in seen or seq not in requests:
            raise ValueError("duplicate or unrecorded request")
        seen.add(seq)
        event = requests[seq]
        if redact(event["request"]) != request or event["request_sha256"] != digest(
            encode(event["request"])
        ):
            raise ValueError("ledger/request mismatch")
        if event["timestamp"] != response["started_at_utc"]:
            raise ValueError("request timing mismatch")
        if request["method"] == "POST" and request["body"] != cases[event["operation"]]["steps"][
            0
        ].get("body", {}):
            raise ValueError("request body not frozen")
        if not response.get("wire_sha256") or not isinstance(response.get("http_status"), int):
            raise ValueError("missing wire hash/status")
        if response["rights"] == "factual-metadata-only":
            deny_content(response.get("response", {}))
    if seen != set(requests):
        raise ValueError("request evidence missing")
    summary = json.loads((RUN / "reconciliation.json").read_bytes())
    if summary["request_count"] != len(requests):
        raise ValueError("reconciliation count mismatch")
    for operation, case in cases.items():
        own = [r["request"] for r in requests.values() if r["operation"] == operation]
        if sum(r["method"] == "POST" for r in own) != 1:
            raise ValueError("missing case or replay")
        if sum(r["method"] == "DELETE" for r in own) > 1:
            raise ValueError("cancellation replay")
        if sum(r["method"] == "GET" for r in own) > 13:
            raise ValueError("poll ceiling")
        result = json.loads((RUN / (operation + ".json")).read_bytes())
        if result["request_count"] != len(own) or result["bound_breached"]:
            raise ValueError("case reconciliation failure")
        if result["reserved_credits"] != case["reserve_credits"]:
            raise ValueError("reservation mismatch")
    print(f"Verified {len(cases)} frozen cases, {len(requests)} requests, sealed ledger and rights")


def deny_content(value: Any) -> None:
    if isinstance(value, list):
        for item in value:
            deny_content(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in {
                "markdown",
                "html",
                "snippet",
                "description",
                "passages",
                "text",
                "imageurl",
                "image",
            }:
                raise ValueError("third-party content retained")
            deny_content(item)


if __name__ == "__main__":
    main()
