"""Identity adapter for dedicated local development and Academic Demo installations."""

import asyncio
import json
import re
import secrets
import time
from email.errors import HeaderParseError
from email.headerregistry import Address
from typing import Any
from urllib.parse import urlsplit

from pib.core.errors import ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.runtime.policy import fail, fingerprint

DEMO_POLICY = "academic-demo-auth-v1"
DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"


def academic_cloud_host(origin: str) -> str:
    """A canonical HTTPS origin on the default port, with no wildcard or URL suffix."""
    host = origin.removeprefix("https://")
    if (
        origin != "https://" + host
        or len(host) > 253
        or not re.fullmatch(rf"(?:{DNS_LABEL}\.)+{DNS_LABEL}", host)
        or host.endswith((".localhost", ".local"))
        or host.rsplit(".", 1)[-1].isdigit()
    ):
        raise ValueError("Academic Cloud Demo requires one exact HTTPS DNS origin")
    return host


def normalize_email(value: str) -> str:
    """One mailbox, no DNS/account lookup; demo identity is case insensitive."""
    if not isinstance(value, str):
        raise ValueError("Email required")
    value = value.strip()
    if not value or len(value) > 254 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Valid email required")
    try:
        address = Address(addr_spec=value)
    except (HeaderParseError, IndexError) as error:
        raise ValueError("Valid email required") from error
    if not address.username or not address.domain:
        raise ValueError("Email local part and domain required")
    domain = address.domain.encode("idna").decode("ascii").lower()
    if any(
        not p
        or len(p) > 63
        or p.startswith("-")
        or p.endswith("-")
        or any(not (c.isalnum() or c == "-") for c in p)
        for p in domain.split(".")
    ):
        raise ValueError("Valid email domain required")
    return Address(username=address.username.casefold(), domain=domain).addr_spec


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
    def __init__(self, instance: str, *, email_mode: bool = False) -> None:
        if len(instance) != 32 or any(c not in "0123456789abcdef" for c in instance):
            raise ValueError("Dedicated local instance required")
        self.instance, self.email_mode = instance, email_mode
        self.emails: dict[str, str] = {}
        self.personas = {
            name: Principal(
                user_id=f"local-dev:{instance}:{name}",
                tenant_id=f"local-dev:{instance}",
                roles=("ADMIN",) if name == "admin" else (),
            )
            for name in ("admin", "user")
        }
        self.sessions: dict[str, tuple[Principal, float]] = {}

    def email_principal(self, email: str) -> Principal:
        if not self.email_mode:
            raise ValueError("Email mode not selected")
        email = normalize_email(email)
        return Principal(
            user_id=f"local-demo:{self.instance}:" + fingerprint([DEMO_POLICY, email]),
            tenant_id=f"local-demo:{self.instance}",
            roles=("USER", "ADMIN"),
        )

    def login(self, persona: str) -> str:
        if self.email_mode:
            email = normalize_email(persona)
            principal = self.email_principal(email)
        elif persona not in self.personas:
            raise ValueError("Select Local Admin or Local User")
        else:
            principal = self.personas[persona]
        now = time.monotonic()
        self.sessions = {key: value for key, value in self.sessions.items() if value[1] > now}
        self.emails = {key: value for key, value in self.emails.items() if key in self.sessions}
        if len(self.sessions) >= 128:
            raise ValueError("Local session limit reached; restart to revoke sessions")
        token = secrets.token_urlsafe(32)
        self.sessions[token] = (principal, now + 3600)
        if self.email_mode:
            self.emails[token] = email
        return token

    async def authenticate(self, bearer_token: str) -> Principal:
        session = self.sessions.get(bearer_token)
        if session is None or session[1] <= time.monotonic():
            self.sessions.pop(bearer_token, None)
            self.emails.pop(bearer_token, None)
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LOCAL_SESSION_REQUIRED")
        return session[0]

    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision:
        if self.email_mode:
            prefix = f"local-demo:{self.instance}:"
            suffix = request.principal.user_id.removeprefix(prefix)
            owned = (
                request.principal.tenant_id == f"local-demo:{self.instance}"
                and request.principal.user_id.startswith(prefix)
                and len(suffix) == 64
                and all(c in "0123456789abcdef" for c in suffix)
            )
            allowed = owned and request.action in USER_ACTIONS | {"intent.canonicalize"}
        else:
            allowed = request.principal in self.personas.values() and request.action in USER_ACTIONS
        return AuthorizationDecision(
            allowed=allowed,
            policy_version=DEMO_POLICY if self.email_mode else "local-dev-iam-v0.1",
            reason_code="LOCAL_SIMULATION" if allowed else "DENY_DEFAULT",
        )


def identity_versions(
    versions: VersionEnvelope, authorization: AuthorizationPort
) -> VersionEnvelope:
    """Attribute only new demo executions; historical/Platform envelopes stay exact."""
    if not isinstance(authorization, LocalIdentity) or not authorization.email_mode:
        return versions
    capabilities = {k: v for k, v in versions.capability_versions.items() if k != "platform-iam"}
    capabilities["authorization"] = DEMO_POLICY
    return versions.model_copy(update={"capability_versions": capabilities})


class LocalLogin:
    """Same-origin login only; bearer auth and normal owner checks remain downstream."""

    def __init__(
        self, app: Any, identity: LocalIdentity, *, cloud_origin: str | None = None
    ) -> None:
        if cloud_origin and not identity.email_mode:
            raise ValueError("Academic Cloud Demo requires email mode")
        self.app, self.identity = app, identity
        self.cloud_origin = cloud_origin.encode("ascii") if cloud_origin else None
        self.cloud_host = (
            academic_cloud_host(cloud_origin).encode("ascii") if cloud_origin else None
        )

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http" or not (
            scope["path"].startswith("/auth/") or scope["path"] == "/me"
        ):
            await self.app(scope, receive, send)
            return
        status = 404
        result: dict[str, Any] = {"error": "LOCAL_ROUTE_UNAVAILABLE"}
        raw_headers = scope.get("headers", [])
        headers = dict(raw_headers)
        try:
            # Browser cross-site fetch/form requests cannot mint or revoke sessions.
            origin = headers.get(b"origin")
            host = headers.get(b"host", b"")
            if self.cloud_host:
                if (
                    host != self.cloud_host
                    or scope.get("scheme") != "https"
                    or sum(name == b"host" for name, _ in raw_headers) != 1
                    or sum(name == b"origin" for name, _ in raw_headers) > 1
                    or (
                        origin != self.cloud_origin
                        and (origin is not None or scope["method"] == "POST")
                    )
                ):
                    raise ValueError("Approved same-origin HTTPS request required")
            elif urlsplit("http://" + host.decode("ascii")).hostname not in {
                "127.0.0.1",
                "localhost",
                "::1",
            }:
                raise ValueError("Loopback host required")
            elif origin is not None and origin not in (b"http://" + host, b"https://" + host):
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
                        if len(body) > (1024 if self.identity.email_mode else 256):
                            raise ValueError("Bounded login required")
                        if not event.get("more_body"):
                            break
                value = json.loads(body)
                field = "emailId" if self.identity.email_mode else "persona"
                if not isinstance(value, dict) or set(value) != {field}:
                    raise ValueError("Local identity required")
                token = self.identity.login(value[field])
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
                                "emailId": self.identity.emails[token]
                                if self.identity.email_mode
                                else (
                                    "admin@local.invalid"
                                    if "ADMIN" in principal.roles
                                    else "user@local.invalid"
                                ),
                                "status": "ACTIVE",
                                "roles": list(principal.roles)
                                if self.identity.email_mode
                                else ["USER", *principal.roles],
                            }
                        },
                    )
                else:
                    self.identity.sessions.pop(token, None)
                    self.identity.emails.pop(token, None)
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
