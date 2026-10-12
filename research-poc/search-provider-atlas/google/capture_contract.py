"""Offline future-capture contract. No credentials, HTTP or execution authority."""

from __future__ import annotations

import hashlib
import json
import platform
import ssl
import sys
from pathlib import Path
from typing import Any


def checksum(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(path: Path, value: Any) -> None:
    with path.open("xb") as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2) + "\n").encode())
        stream.flush()
        import os

        os.fsync(stream.fileno())


def start_capture(
    destination: Path, request_body: bytes, sources: dict[str, Path], approved: dict[str, str]
) -> dict[str, Any]:
    """Freeze reviewed exact source bytes before dispatch; refuse drift/overwrite."""
    if set(sources) != set(approved) or not sources:
        raise ValueError("complete reviewed source set required")
    captured = {}
    for name, path in sources.items():
        if Path(name).name != name or not name.endswith(".py"):
            raise ValueError("source snapshot name must be a Python basename")
        data = path.read_bytes()
        if checksum(data) != approved[name]:
            raise ValueError("reviewed source drift; no dispatch")
        captured[name] = data
    destination.mkdir(parents=True, exist_ok=False)
    for name, data in captured.items():
        (destination / name).write_bytes(data)
    manifest = {
        "level": "PREDISPATCH_CAPTURE",
        "python": sys.version,
        "implementation": platform.python_implementation(),
        "tls": ssl.OPENSSL_VERSION,
        "source_sha256": approved,
        "request_body_sha256": checksum(request_body),
        "request_body_bytes": len(request_body),
        "authorization": "separate immutable admission required; capture grants no authority",
    }
    save(destination / "snapshot.json", manifest)
    return manifest


def response_capture(destination: Path, raw: bytes, status: int, *, complete: bool) -> str:
    """Hash received bytes before parsing; distinguish bounded prefixes from full bodies."""
    digest = checksum(raw)
    save(
        destination / "wire-response.json",
        {
            "received_sha256": digest,
            "received_bytes": len(raw),
            "http_status": status,
            "complete_body": complete,
            "raw_bytes_retained": False,
        },
    )
    return digest
