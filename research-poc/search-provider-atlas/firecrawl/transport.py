"""Prepared single-attempt REST boundary. Hard-disabled until reviewed authorization."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid
from typing import Any

from multipart import parse_payload

LIVE_AUTHORIZED = False
ORIGIN = "https://api.firecrawl.dev/v2"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


class RestTransport:
    """No ambient proxies, redirects, retries or provider-controlled next URLs."""

    def __init__(self, key: str, operation: str, allowed: set[tuple[str, str]]) -> None:
        self.key = key
        self.operation = operation
        self.allowed = allowed

    def __call__(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if not LIVE_AUTHORIZED:
            raise ValueError("provider REST boundary disabled; no budget approved")
        if (
            (method, path) not in self.allowed
            or not path.startswith("/")
            or any(token in path for token in ("://", "..", "#", "?"))
        ):
            raise ValueError("request outside reviewed fixed contract")
        content_type = "application/json"
        payload: bytes | None
        if method == "POST" and path == "/parse":
            payload, content_type = parse_payload(body)
        else:
            payload = json.dumps(body, allow_nan=False).encode() if method == "POST" else None
        request = urllib.request.Request(
            ORIGIN + path,
            data=payload,
            method=method,
            headers={
                "Authorization": "Bearer " + self.key,
                "Content-Type": content_type,
                "x-request-id": str(
                    uuid.uuid5(uuid.NAMESPACE_URL, self.operation + ":" + method + ":" + path)
                ),
            },
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(request, timeout=45) as response:
                raw = response.read(2_000_001)
                status = response.status
        except urllib.error.HTTPError:
            # Never return/log provider error bodies, which can contain credentials/content.
            raise ValueError("provider rejection; retained reservation; no retry") from None
        except OSError:
            raise ValueError("transport ambiguous; retained reservation; no retry") from None
        if status != 200 or len(raw) > 2_000_000:
            raise ValueError("unexpected HTTP status or oversized response")
        value = json.loads(raw)
        if not isinstance(value, dict) or value.get("success") is False:
            raise ValueError("unexpected provider envelope")
        return value
