"""Immutable permitted evidence bundles and SHA-256 verification."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from controls import digest, encode, redact


def preserve(
    directory: Path,
    request: dict[str, Any],
    response: dict[str, Any],
    *,
    level: str,
    rights: str,
    secret: str = "",
) -> None:
    if level not in {"OFFLINE_FIXTURE", "DISCOVERED", "EXECUTED"}:
        raise ValueError("invalid evidence classification")
    if rights != "owned-synthetic" and level != "DISCOVERED":
        raise ValueError("explicit content rights required; do not presume retention")
    directory.mkdir(parents=True, exist_ok=False)
    safe_request = redact(request, secret)
    safe_response = redact(response, secret)
    files = {
        "request.json": encode(safe_request) + b"\n",
        "response.json": encode(safe_response) + b"\n",
    }
    readable = (
        "# " + directory.name + "\n\nEvidence: " + level + "; rights: " + rights + ".\n\n"
        "Actual permitted response fields (provider assertions remain unverified):\n\n"
        "```json\n" + json.dumps(safe_response, indent=2, ensure_ascii=False) + "\n```\n\n"
        "Offline fixtures establish engineering behavior only. Local catalogs do not "
        "establish hosted availability. Live results establish only the exercised request.\n"
    )
    files["response-readable.md"] = readable.encode("utf-8")
    for name, data in files.items():
        if secret and secret.encode() in data:
            raise ValueError("secret at evidence boundary")
        with (directory / name).open("xb") as stream:
            stream.write(data)
            stream.flush()
            import os

            os.fsync(stream.fileno())
    manifest = {
        "id": directory.name,
        "evidence_level": level,
        "rights": rights,
        "response_wire_sha256": digest(encode(response)),
        "wire_hash_scope": "canonical input object; not original HTTP bytes",
        "redactions": [
            "credential fields, key patterns, email, URL credentials/query/fragment",
            "CDP/live-view capability URLs",
        ],
        "files": {name: digest(data) for name, data in files.items()},
    }
    (directory / "manifest.json").write_bytes(encode(manifest) + b"\n")


def verify(directory: Path) -> None:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    expected = set(manifest["files"]) | {"manifest.json"}
    if {p.name for p in directory.iterdir()} != expected:
        raise ValueError("evidence missing or unexpected file")
    for name, checksum in manifest["files"].items():
        if Path(name).name != name or digest((directory / name).read_bytes()) != checksum:
            raise ValueError("evidence integrity failure")
