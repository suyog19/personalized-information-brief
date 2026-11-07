"""TEST-only cloud packaging witness; no session issuer or authorization bypass.

Runs the real Product API, PostgreSQL and Dapr with all IAM decisions denied and
the existing unavailable model. Only a test scope probe substitutes for #143.
This file is mounted by the test runner, never copied into a deployment image.
"""

import json
from unittest.mock import patch

import uvicorn

from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision
from pib.runtime.policy import fail


class DenyingIAM:
    def __init__(self, *args, **kwargs):
        pass

    async def authenticate(self, token):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "TEST_IDENTITY_DENIED")

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=False, policy_version="cloud-test-v1", reason_code="DENY"
        )


class Probe:
    def __init__(self, api):
        self.api = api

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith("/browser/"):
            status = 503
            body = b'{"error":"BROWSER_BRIDGE_NOT_INTEGRATED"}'
            headers = [(b"content-type", b"application/json")]
            if scope["path"] == "/browser/_test/scope":
                status = 200
                body = json.dumps(
                    {"scheme": scope["scheme"], "host": dict(scope["headers"])[b"host"].decode()}
                ).encode()
            elif scope["path"] == "/browser/_test/entity-tag":
                # Protocol witness only: no principal, session or paid operation.
                tag = b'"' + b"e" * 32 + b'"'
                if scope["method"] == "GET":
                    status = 200
                    body = json.dumps({"padding": "x" * 2048}).encode()
                    headers += [(b"etag", tag), (b"cache-control", b"private, no-store")]
                elif scope["method"] == "POST":
                    status = 202 if dict(scope["headers"]).get(b"if-match") == tag else 400
                    body = b"{}"
            await send(
                {
                    "type": "http.response.start",
                    "status": status,
                    "headers": headers,
                }
            )
            await send({"type": "http.response.body", "body": body})
        else:
            await self.api(scope, receive, send)


def main():
    from pib.bootstrap.developer_runtime import main as serve

    original = uvicorn.Config

    def config(api, **kwargs):
        return original(Probe(api), **kwargs)

    with (
        patch("pib.bootstrap.runtime_server.PlatformIAM", DenyingIAM),
        patch.object(uvicorn, "Config", config),
    ):
        serve()


if __name__ == "__main__":
    main()
