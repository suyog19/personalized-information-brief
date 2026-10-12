"""Immutable factual evidence projections. Full third-party text storage is disabled."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit

from controls import digest, encode, redact


def factual_projection(response: dict[str, Any]) -> dict[str, Any]:
    """Permit source facts and usage, omit articles, generated reports and image bytes."""
    safe = {
        k: response[k] for k in ("request_id", "status", "usage", "response_time") if k in response
    }
    safe["results"] = [
        {k: result[k] for k in ("url", "title", "score", "published_date", "id") if k in result}
        if isinstance(result, dict)
        else {"url": result}
        for result in response.get("results", response.get("sources", []))
    ]
    return cast(dict[str, Any], redact(safe))


def write_bundle(
    directory: Path,
    operation: str,
    request: dict[str, Any],
    response: dict[str, Any],
    *,
    level: str,
    reservation_hash: str,
    wire: bytes,
    secret: str = "",
) -> None:
    if level not in {"SYNTHETIC", "EXECUTED"}:
        raise ValueError("invalid evidence level")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", operation):
        raise ValueError("invalid evidence ID")
    if not re.fullmatch(r"[0-9a-f]{64}", reservation_hash):
        raise ValueError("reservation link required")
    target = directory / operation
    target.mkdir(parents=True, exist_ok=False)
    projection = redact(factual_projection(response), secret)
    clean_request = redact(request, secret)
    artifacts = {
        "request.json": encode(clean_request) + b"\n",
        "response.json": encode(projection) + b"\n",
    }
    lines = [
        f"# {operation}",
        "",
        f"Evidence: {level}.",
        "",
        "Factual source metadata only. Contents and generated synthesis omitted for rights review.",
    ]
    for i, result in enumerate(projection["results"], 1):
        url = result.get("url", "")
        if isinstance(url, str) and urlsplit(url).scheme in {"http", "https"}:
            # JSON quoting prevents untrusted result titles from becoming Markdown instructions.
            lines.append(f"{i}. {json.dumps(result, ensure_ascii=False)}")
    artifacts["response-readable.md"] = ("\n\n".join(lines) + "\n").encode()
    for name, raw in artifacts.items():
        (target / name).write_bytes(raw)
    manifest = {
        "id": operation,
        "provider": "Tavily",
        "source_url": "https://docs.tavily.com/documentation/api-reference/openapi.json",
        "method": request.get("method"),
        "path": request.get("path"),
        "api_version": "observed version unknown; documented contract info 1.0.0",
        "auth_mode": "none (synthetic)" if level == "SYNTHETIC" else "approved key; secret omitted",
        "evidence_level": level,
        "timestamp": datetime.now(UTC).isoformat(),
        "reservation_sha256": reservation_hash,
        "wire_sha256": digest(wire),
        "wire_retained": False,
        "rights": "factual projection only; public performance disclosure permission required",
        "limitations": "source attribution and citation fidelity not independently validated",
        "projection": "source facts only; URL queries/fragments removed",
        "redaction": "credential-like fields and supplied-secret encodings; human review required",
        "provider_execution": level == "EXECUTED",
        "artifacts": {name: digest(raw) for name, raw in artifacts.items()},
    }
    (target / "manifest.json").write_bytes(encode(manifest) + b"\n")


def verify_bundle(directory: Path) -> None:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if manifest["id"] != directory.name:
        raise ValueError("evidence identity mismatch")
    for name, checksum in manifest["artifacts"].items():
        if Path(name).name != name or digest((directory / name).read_bytes()) != checksum:
            raise ValueError("evidence integrity failure")
