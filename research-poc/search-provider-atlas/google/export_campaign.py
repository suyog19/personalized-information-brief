"""Offline, append-only publication of reviewed owned-content execution evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from controls import encode, redact
from live_campaign import CAP, Campaign


def export(campaign: Campaign, destination: Path) -> None:
    with campaign.db() as db:
        rows = campaign.rows(db)
    aliases: dict[str, str] = {}
    file_index = 0
    for row in rows:
        if row["kind"] == "resource":
            if row["resource_type"] == "store":
                aliases[row["name"]] = "fileSearchStores/OWNED_STORE"
            else:
                fixture = ["VIOLET", "COPPER", "NOISE"][file_index]
                file_index += 1
                aliases[row["name"]] = "files/OWNED_" + fixture
                aliases[row["name"].split("/")[-1]] = "OWNED_" + fixture

    def sanitize(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                k: sanitize(v)
                for k, v in value.items()
                if k not in {"thoughtSignature", "responseId", "nextPageToken"}
            }
        if isinstance(value, list):
            return [sanitize(v) for v in value]
        if isinstance(value, str):
            for original, alias in aliases.items():
                value = value.replace(original, alias)
            if "upload_id=" in value:
                value = value.split("?")[0] + "?[UPLOAD_SESSION_REDACTED]"
            return redact(value)
        return value

    attempts = [r for r in rows if r["kind"] == "attempt"]
    responses = {r["id"]: r for r in rows if r["kind"] == "outcome"}
    pairs = []
    token_totals = {"prompt": 0, "tool_use_prompt": 0, "candidates": 0, "total": 0}
    lines = [
        "# Actual Google campaign results",
        "",
        "EXECUTED; owned synthetic content only.",
        "",
        "| Attempt | HTTP | UTC dispatch |",
        "| --- | --- | --- |",
    ]
    for attempt in attempts:
        result = responses.get(attempt["id"])
        if result is None:
            raise ValueError("unsettled attempt; cannot publish settled campaign")
        timestamp = datetime.fromtimestamp(attempt["at"], UTC).isoformat()
        pairs.append(
            {
                "id": attempt["id"],
                "at_utc": timestamp,
                "source_ledger_sequence": attempt["seq"],
                "source_event_sha256": attempt["sha256"],
                "request": sanitize(attempt["request"]),
                "http_status": result["http_status"],
                "response": sanitize(result["response"]),
                "retained_bound_micro_usd": attempt["bound"],
                "elapsed_seconds_coarse": result["at"] - attempt["at"],
                "wire_sha256": result.get("wire_sha256"),
                "ambiguous": result["ambiguous"],
            }
        )
        lines.append(f"| {attempt['id']} | {result['http_status']} | {timestamp} |")
        usage = result["response"].get("usageMetadata", {})
        for meter, field in [
            ("prompt", "promptTokenCount"),
            ("tool_use_prompt", "toolUsePromptTokenCount"),
            ("candidates", "candidatesTokenCount"),
            ("total", "totalTokenCount"),
        ]:
            token_totals[meter] += usage.get(field, 0)
        if usage:
            lines.extend(["", f"## {attempt['id']}", ""])
            for candidate in result["response"].get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    if "text" in part:
                        lines.append(part["text"])
            lines.extend(["", "Reported usage: " + json.dumps(usage), ""])
    cleanup = sanitize(json.loads((campaign.directory / "cleanup-result.json").read_bytes()))
    reconciliation = sanitize(
        json.loads((campaign.directory / "cleanup-reconciliation.json").read_bytes())
    )
    retained = sum(r.get("bound", 0) for r in rows)
    summary = {
        "level": "EXECUTED",
        "gross_ceiling_micro_usd": CAP,
        "retained_reservations_micro_usd": retained,
        "requests": len(attempts),
        "token_totals_reported": token_totals,
        "generation_list_price_equivalent_usd": "0.0008257",
        "cash_status": "Free tier; billing not attached; no invoice available",
        "indexing_tokens": "UNVERIFIED: imports report no token meter",
        "cleanup_initial": cleanup,
        "cleanup_reconciliation": reconciliation,
        "source_ledger_head": rows[-1]["sha256"],
        "source_ledger_events": len(rows),
        "search_grounding_requests": 0,
        "wire_capture_limitation": (
            "Original 32 attempts did not hash raw "
            "wire response bytes; canonical sanitized projections are hashed. "
            "No reconstruction or rerun."
        ),
        "executor_version_limitation": (
            "Adapter evolved between phases; "
            "initial executed source snapshots were not pinned. Reviewed final "
            "source hash is not claimed as the exact source of every prior "
            "call."
        ),
        "private_retention": (
            "7 days for optional owned-data projections; "
            "do not erase budget/ownership metadata needed for reconciliation"
        ),
    }
    destination.mkdir(parents=True, exist_ok=False)
    artifacts = {"request-response.json": pairs, "reconciliation.json": summary}
    for name, value in artifacts.items():
        (destination / name).write_bytes(encode(value) + b"\n")
    lines.extend(
        [
            "",
            "## Limits",
            "",
            (
                "These tests establish three owned-data generation results and one "
                "small File Search lifecycle, not broad retrieval quality or "
                "Search grounding."
            ),
            (
                "Store: DELETE 200 and two exact GET 404. Files: DELETE 200; exact "
                "GET 403 remains inconclusive; two complete LIST 200 responses "
                "omit all three owned handles."
            ),
            (
                "Initial wire-response hashes and exact executed adapter snapshots "
                "were not captured. Sanitized machine projections and the private "
                "append-only ledger are preserved; no evidence was reconstructed."
            ),
            (
                "Embedding token usage and an invoice are unavailable. The "
                "generation tariff equivalent is not an actual charge. Source "
                "handles are aliased; thought signatures/response IDs/upload "
                "sessions are omitted."
            ),
        ]
    )
    (destination / "response-readable.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    manifest = {
        "id": "google-owned-campaign-20261012-v3",
        "level": "EXECUTED",
        "auth": "dedicated Windows user PIB_GOOGLE_ATLAS_API_KEY; value never published",
        "api": "Gemini Developer v1beta REST; standard tier; gemini-3.5-flash-lite",
        "rights": "owned synthetic; no Google Search output retained",
        "terms": "https://ai.google.dev/gemini-api/terms",
        "redactions": (
            "credential patterns; resource handle aliases; "
            "opaque signatures/response IDs/upload sessions omitted; "
            "historical token-detail arrays already redacted"
        ),
        "source_ledger_head": rows[-1]["sha256"],
        "files": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.iterdir()
        },
    }
    (destination / "manifest.json").write_bytes(encode(manifest) + b"\n")
    print(f"Published sanitized projection of {len(attempts)} actual attempts; no transport")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    arguments = parser.parse_args()
    export(Campaign(arguments.campaign), arguments.destination)


if __name__ == "__main__":
    main()
