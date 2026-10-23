"""Dedicated local-only identity adapter. No test-server imports or shared tokens."""

import asyncio
import json
import secrets
import time
from typing import Any
from urllib.parse import urlsplit

from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.runtime.policy import fail

# Exact policy actions; application repositories independently enforce owner equality.
USER_ACTIONS = frozenset(
    {
        "pii.runtime.start",
        "pii.runtime.status",
        "pii.runtime.resume",
        "pii.runtime.cancel",
        "pii.runtime.recover",
        "pii.context.read",
        "pii.knowledge.manage",
        "pii.knowledge.retrieve",
        "pii.knowledge.learn",
        "pii.research.execute",
        "pii.evidence.expire",
    }
)


class LocalIdentity:
    def __init__(self, instance: str) -> None:
        if len(instance) != 32 or any(c not in "0123456789abcdef" for c in instance):
            raise ValueError("Dedicated local instance required")
        self.personas = {
            name: Principal(
                user_id=f"local-dev:{instance}:{name}",
                tenant_id=f"local-dev:{instance}",
                roles=("ADMIN",) if name == "admin" else (),
            )
            for name in ("admin", "user")
        }
        self.sessions: dict[str, tuple[Principal, float]] = {}

    def login(self, persona: str) -> str:
        if persona not in self.personas:
            raise ValueError("Select Local Admin or Local User")
        now = time.monotonic()
        self.sessions = {key: value for key, value in self.sessions.items() if value[1] > now}
        if len(self.sessions) >= 128:
            raise ValueError("Local session limit reached; restart to revoke sessions")
        token = secrets.token_urlsafe(32)
        self.sessions[token] = (self.personas[persona], now + 3600)
        return token

    async def authenticate(self, bearer_token: str) -> Principal:
        session = self.sessions.get(bearer_token)
        if session is None or session[1] <= time.monotonic():
            self.sessions.pop(bearer_token, None)
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LOCAL_SESSION_REQUIRED")
        return session[0]

    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision:
        allowed = request.principal in self.personas.values() and request.action in USER_ACTIONS
        return AuthorizationDecision(
            allowed=allowed,
            policy_version="local-dev-iam-v0.1",
            reason_code="LOCAL_SIMULATION" if allowed else "DENY_DEFAULT",
        )


class LocalLogin:
    """Same-origin login only; bearer auth and normal owner checks remain downstream."""

    def __init__(self, app: Any, identity: LocalIdentity) -> None:
        self.app, self.identity = app, identity

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http" or not (
            scope["path"].startswith("/auth/") or scope["path"] == "/me"
        ):
            await self.app(scope, receive, send)
            return
        status = 404
        result: dict[str, Any] = {"error": "LOCAL_ROUTE_UNAVAILABLE"}
        headers = dict(scope.get("headers", []))
        try:
            # Browser cross-site fetch/form requests cannot mint or revoke sessions.
            origin = headers.get(b"origin")
            host = headers.get(b"host", b"")
            if urlsplit("http://" + host.decode("ascii")).hostname not in {
                "127.0.0.1",
                "localhost",
                "::1",
            }:
                raise ValueError("Loopback host required")
            if origin is not None and origin not in (b"http://" + host, b"https://" + host):
                raise ValueError("Same-origin local request required")
            path, method = scope["path"], scope["method"]
            if path == "/auth/local/login" and method == "POST":
                if headers.get(b"content-type", b"").split(b";")[0] != b"application/json":
                    raise ValueError("JSON required")
                body = bytearray()
                async with asyncio.timeout(5):
                    while True:
                        event = await receive()
                        if event["type"] != "http.request":
                            raise ValueError("Disconnected")
                        body.extend(event.get("body", b""))
                        if len(body) > 256:
                            raise ValueError("Bounded login required")
                        if not event.get("more_body"):
                            break
                value = json.loads(body)
                if not isinstance(value, dict) or set(value) != {"persona"}:
                    raise ValueError("Persona required")
                token = self.identity.login(value["persona"])
                status, result = 200, {"accessToken": token}
            elif (path == "/me" and method == "GET") or (
                path == "/auth/logout" and method == "POST"
            ):
                authorization = headers.get(b"authorization", b"").decode("ascii")
                if not authorization.startswith("Bearer "):
                    raise ValueError("Bearer required")
                token = authorization[7:]
                principal = await self.identity.authenticate(token)
                if path == "/me":
                    status, result = (
                        200,
                        {
                            "user": {
                                "userId": principal.user_id,
                                "emailId": "admin@local.invalid"
                                if "ADMIN" in principal.roles
                                else "user@local.invalid",
                                "status": "ACTIVE",
                                "roles": ["USER", *principal.roles],
                            }
                        },
                    )
                else:
                    self.identity.sessions.pop(token, None)
                    status, result = 200, {}
        except (ValueError, KeyError, TypeError, UnicodeError, PortError, TimeoutError):
            status, result = 401, {"error": "LOCAL_SESSION_REQUIRED"}
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"cache-control", b"no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": json.dumps(result).encode()})
