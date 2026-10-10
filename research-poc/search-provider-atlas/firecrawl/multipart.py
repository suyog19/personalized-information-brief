"""Owned tiny Parse fixtures only. Pure byte construction, no upload or network."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from controls import digest

ROOT = Path(__file__).resolve().parent
FILES = {"fixtures/index.html": "text/html", "fixtures/one-page.pdf": "application/pdf"}


def parse_payload(body: dict[str, Any]) -> tuple[bytes, str]:
    filename = body.get("fixture_file")
    if filename not in FILES:
        raise ValueError("only explicitly owned Parse fixtures allowed")
    raw = (ROOT / filename).read_bytes()
    if len(raw) > 10_000:
        raise ValueError("tiny fixture ceiling exceeded")
    options = json.dumps(
        {k: v for k, v in body.items() if k != "fixture_file"}, sort_keys=True, allow_nan=False
    ).encode()
    boundary = "atlas-" + digest(raw + options)
    if boundary.encode() in raw or boundary.encode() in options:
        raise ValueError("multipart boundary collision")
    payload = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{Path(filename).name}"\r\nContent-Type: {FILES[filename]}\r\n\r\n'
        ).encode()
        + raw
        + (
            f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="options"\r\n'
            "Content-Type: application/json\r\n\r\n"
        ).encode()
        + options
        + f"\r\n--{boundary}--\r\n".encode()
    )
    return payload, "multipart/form-data; boundary=" + boundary
