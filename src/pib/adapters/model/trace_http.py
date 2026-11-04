"""Observe only the serialized model body, never transport authentication."""

from typing import Any

import httpx

from pib.model.execution_trace import trace


async def capture_request(request: httpx.Request, **metadata: str) -> None:
    try:
        body = request.content
    except Exception:
        await trace("REQUEST", capture_status="CAPTURE_FAILED", **metadata)
        return
    await trace("REQUEST", artifact=body, representation="http-request-body", **metadata)


async def capture_response(response: Any) -> None:
    try:
        body, status = response.content, getattr(response, "status_code", None)
    except Exception:
        await trace(
            "RESPONSE", capture_status="CAPTURE_FAILED", capture_reason="RESPONSE_BODY_UNAVAILABLE"
        )
        return
    await trace("RESPONSE", artifact=body, http_status=status, representation="http-response-body")
