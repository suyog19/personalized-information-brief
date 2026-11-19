"""Opt-in same-origin transport for the existing Platform IAM bearer session.

No local session authority or database: ProductAPI still authenticates every
request with Platform IAM. Only this ingress can see the browser's credential.
"""

import asyncio
import json
import math
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from http.cookies import CookieError, SimpleCookie
from typing import Any
from urllib.parse import urlsplit

import httpx

Message = dict[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]

COOKIE = "__Host-pib_session"
TOKEN = re.compile(r"sj_sess_[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
TRACKING = (
    r"/api/v1/tracking(?:/trk_[a-f0-9]{32}(?:/responses|/changes|"
    r"/research(?:/res_[a-f0-9]{32}(?:/cancel)?)?|/briefs(?:/brf_[a-f0-9]{32})?)?)?"
)


class BridgeError(Exception):
    def __init__(self, status: int) -> None:
        self.status = status


class BrowserSession:
    def __init__(
        self,
        application: Any,
        *,
        origin: str,
        iam_base_url: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        for value in (origin, iam_base_url):
            parsed = urlsplit(value)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.path not in {"", "/"}
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("Browser session origins require HTTPS origins")
        self.application = application
        self.origin = origin.rstrip("/")
        self.host = urlsplit(self.origin).netloc
        self.iam_base_url = iam_base_url.rstrip("/")
        self.clock = clock
        self.transport = transport

    async def reply(self, send: Send, status: int, value: Any, cookie: str | None = None) -> None:
        headers = [
            (b"content-type", b"application/json"),
            (b"cache-control", b"private, no-store"),
            (b"pragma", b"no-cache"),
            (b"referrer-policy", b"no-referrer"),
            (b"x-content-type-options", b"nosniff"),
        ]
        if cookie:
            headers.append((b"set-cookie", cookie.encode("ascii")))
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": json.dumps(value).encode()})

    async def upstream(
        self, method: str, path: str, *, body: Any = None, token: str | None = None
    ) -> tuple[int, Any]:
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        try:
            async with (
                asyncio.timeout(10),
                httpx.AsyncClient(
                    timeout=10, follow_redirects=False, transport=self.transport
                ) as client,
            ):
                async with client.stream(
                    method, self.iam_base_url + path, json=body, headers=headers
                ) as response:
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data.extend(chunk)
                        if len(data) > 32768:
                            raise BridgeError(503)
                    if response.status_code in {200, 202}:
                        return response.status_code, json.loads(data)
                    return response.status_code, None
        except (httpx.HTTPError, ValueError, TimeoutError):
            raise BridgeError(503) from None

    async def body(self, receive: Receive) -> dict[str, Any]:
        data = bytearray()
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await receive()
                    if message["type"] != "http.request":
                        raise BridgeError(400)
                    data.extend(message.get("body", b""))
                    if len(data) > 32768:
                        raise BridgeError(400)
                    if not message.get("more_body"):
                        break
            value = json.loads(data)
        except (ValueError, TimeoutError):
            raise BridgeError(400) from None
        if not isinstance(value, dict):
            raise BridgeError(400)
        return value

    def token(self, headers: dict[bytes, bytes]) -> str:
        try:
            raw = headers.get(b"cookie", b"").decode("ascii")
            matches = re.findall(r"(?:^|;)\s*" + re.escape(COOKIE) + r"\s*=", raw)
            if len(raw) > 16384 or len(matches) != 1 or "\r" in raw or "\n" in raw:
                raise BridgeError(401)
            cookies = SimpleCookie()
            cookies.load(raw)
            token = cookies[COOKIE].value
            if len(token) > 8192 or not TOKEN.fullmatch(token):
                raise BridgeError(401)
            return token
        except (UnicodeError, CookieError, KeyError):
            raise BridgeError(401) from None

    def projection(self, value: Any) -> tuple[dict[str, Any], datetime]:
        try:
            user = value["user"]
            roles = user["roles"]
            expires = datetime.fromisoformat(value["session"]["expiresAt"].replace("Z", "+00:00"))
            if (
                user["status"] != "ACTIVE"
                or not isinstance(user["emailId"], str)
                or not isinstance(roles, list)
                or any(not isinstance(role, str) for role in roles)
                or "USER" not in roles
                or expires.tzinfo is None
                or expires <= self.clock()
            ):
                raise BridgeError(401)
            return {
                "user": {"emailId": user["emailId"], "status": "ACTIVE", "roles": roles},
                "session": {"expiresAt": expires.isoformat()},
            }, expires
        except (KeyError, ValueError, TypeError, AttributeError):
            raise BridgeError(503) from None

    async def __call__(self, scope: Message, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/browser"):
            await self.application(scope, receive, send)
            return
        try:
            pairs = scope.get("headers", [])
            headers = dict(pairs)
            if any(
                sum(k == name for k, _ in pairs) > 1
                for name in (b"host", b"origin", b"cookie", b"authorization", b"content-type")
            ):
                raise BridgeError(400)
            if (
                scope.get("scheme") != "https"
                or headers.get(b"host", b"").decode("ascii") != self.host
                or headers.get(b"sec-fetch-site", b"") not in {b"", b"same-origin", b"none"}
                or b"authorization" in headers
            ):
                raise BridgeError(403)
            method = scope["method"]
            if method not in {"GET", "POST"}:
                raise BridgeError(405)
            if method == "POST" and (
                headers.get(b"origin", b"").decode("ascii") != self.origin
                or headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json"
            ):
                raise BridgeError(403)
            path = scope["path"][len("/browser") :]
            if re.fullmatch(TRACKING, path):
                token = self.token(headers)
                mapped = dict(scope)
                mapped["path"] = path
                mapped["raw_path"] = path.encode("ascii")
                mapped["headers"] = [(k, v) for k, v in pairs if k != b"cookie"] + [
                    (b"authorization", ("Bearer " + token).encode("ascii"))
                ]

                async def private_send(message: Message) -> None:
                    if message["type"] == "http.response.start":
                        message = dict(message)
                        message["headers"] = [
                            (k, v)
                            for k, v in message.get("headers", [])
                            if k.lower() not in {b"cache-control", b"set-cookie"}
                        ] + [(b"cache-control", b"private, no-store")]
                    await send(message)

                await self.application(mapped, receive, private_send)
                return
            if scope.get("query_string"):
                raise BridgeError(400)
            if path in {"/auth/otp/request", "/auth/otp/verify"} and method == "POST":
                body = await self.body(receive)
                keys = {"emailId"} if path.endswith("request") else {"emailId", "otp"}
                if set(body) != keys or any(not isinstance(v, str) for v in body.values()):
                    raise BridgeError(400)
                status, value = await self.upstream("POST", path, body=body)
                expected = 202 if path.endswith("request") else 200
                if status != expected:
                    raise BridgeError(status if status in {400, 401, 403, 429} else 503)
                if path.endswith("request"):
                    await self.reply(send, 202, {"status": "accepted"})
                    return
                projected, expires = self.projection(value)
                token = value.get("accessToken")
                if not isinstance(token, str) or len(token) > 8192 or not TOKEN.fullmatch(token):
                    raise BridgeError(503)
                now = self.clock()
                expires = min(expires, now + timedelta(days=30))
                projected["session"]["expiresAt"] = expires.isoformat()
                max_age = math.floor((expires - now).total_seconds())
                if max_age <= 0:
                    raise BridgeError(401)
                cookie_expiry = format_datetime(expires.astimezone(UTC), usegmt=True)
                await self.reply(
                    send,
                    200,
                    projected,
                    (
                        f"{COOKIE}={token}; Path=/; Secure; HttpOnly; SameSite=Strict; "
                        f"Max-Age={max_age}; Expires={cookie_expiry}"
                    ),
                )
                return
            if path == "/me" and method == "GET":
                status, value = await self.upstream("GET", path, token=self.token(headers))
                if status != 200:
                    raise BridgeError(status if status in {401, 403} else 503)
                projected, _ = self.projection(value)
                await self.reply(send, 200, projected)
                return
            if path == "/auth/logout" and method == "POST":
                if await self.body(receive) != {}:
                    raise BridgeError(400)
                logout_token: str | None
                try:
                    logout_token = self.token(headers)
                except BridgeError:
                    # No usable browser credential exists; idempotently clear
                    # malformed/absent cookie without claiming remote revocation.
                    logout_token = None
                status = 401
                if logout_token is not None:
                    status, value = await self.upstream("POST", path, token=logout_token, body={})
                    if status == 200 and (
                        not isinstance(value, dict) or value.get("status") != "logged_out"
                    ):
                        raise BridgeError(503)
                if status not in {200, 401}:
                    raise BridgeError(503)
                await self.reply(
                    send,
                    200,
                    {"status": "logged_out"},
                    (
                        f"{COOKIE}=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0; "
                        "Expires=Thu, 01 Jan 1970 00:00:00 GMT"
                    ),
                )
                return
            raise BridgeError(404)
        except (UnicodeError, BridgeError) as error:
            status = error.status if isinstance(error, BridgeError) else 400
            await self.reply(send, status, {"error": "BROWSER_SESSION_REQUEST_FAILED"})
