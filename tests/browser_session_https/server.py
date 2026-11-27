"""Synthetic authority + actual production cookie bridge over isolated local TLS.

No live IAM, database, credentials or provider calls. Never import into runtime.
"""

import json
import mimetypes
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from pib.api.browser_session import BrowserSession

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "pib-app" / "dist-browser"
ORIGIN = "https://localhost:18443"
TOKEN = "sj_sess_ses_" + "a" * 32 + "." + "b" * 48
USER = {"emailId": "synthetic@example.test", "status": "ACTIVE", "roles": ["USER"]}
state = {"valid": False, "enabled": True, "logout_failure": False}
expires = (datetime.now(UTC) + timedelta(days=30)).isoformat()


def iam(request):
    path = request.url.path
    if path == "/auth/otp/request":
        return httpx.Response(202, json={"status": "accepted"})
    if path == "/auth/otp/verify":
        state.update(valid=True, enabled=True)
        return httpx.Response(
            200, json={"accessToken": TOKEN, "user": USER, "session": {"expiresAt": expires}}
        )
    if path == "/auth/logout" and state["logout_failure"]:
        return httpx.Response(503)
    valid = request.headers.get("authorization") == "Bearer " + TOKEN and state["valid"]
    if not valid:
        return httpx.Response(401)
    if path == "/auth/logout":
        state["valid"] = False
        return httpx.Response(200, json={"status": "logged_out"})
    if not state["enabled"]:
        return httpx.Response(401)
    return httpx.Response(200, json={"user": USER, "session": {"expiresAt": expires}})


async def response(send, status, body, content_type=b"application/json"):
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", content_type), (b"cache-control", b"no-store")],
        }
    )
    await send({"type": "http.response.body", "body": body})


async def application(scope, receive, send):
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            else:
                await send({"type": "lifespan.shutdown.complete"})
                return
    path = scope["path"]
    if path.startswith("/__control/"):
        command = path.rsplit("/", 1)[1]
        if command == "revoke":
            state["valid"] = False
        if command == "disable":
            state["enabled"] = False
        if command == "logout-fail":
            state["logout_failure"] = True
        if command == "logout-recover":
            state["logout_failure"] = False
        await response(send, 200, b"{}")
        return
    if path.startswith("/api/"):
        headers = dict(scope["headers"])
        valid = (
            headers.get(b"authorization") == ("Bearer " + TOKEN).encode()
            and state["valid"]
            and state["enabled"]
        )
        if not valid:
            await response(send, 401, b"{}")
        elif path == "/api/v1/tracking":
            await response(send, 200, b'{"items":[]}')
        elif path.endswith("/research"):
            await response(send, 404, b"{}")
        elif path.endswith("/briefs"):
            await response(send, 200, b'{"briefs":[],"next_cursor":null}')
        else:
            await response(
                send,
                200,
                json.dumps(
                    {
                        "id": "trk_" + "a" * 32,
                        "state": "saved",
                        "title": "Synthetic private request",
                        "description": "TLS control-path fixture",
                    }
                ).encode(),
            )
        return
    candidate = (DIST / path.lstrip("/")).resolve()
    if not candidate.is_relative_to(DIST.resolve()):
        await response(send, 404, b"{}")
        return
    if not candidate.is_file():
        candidate = DIST / "index.html"
    await response(
        send,
        200,
        candidate.read_bytes(),
        (mimetypes.guess_type(candidate)[0] or "application/octet-stream").encode(),
    )


bridge = BrowserSession(
    application,
    origin=ORIGIN,
    iam_base_url="https://synthetic-iam.invalid",
    transport=httpx.MockTransport(iam),
)


if __name__ == "__main__":
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
        .sign(key, hashes.SHA256())
    )
    with TemporaryDirectory(prefix="pib-https-cert-") as temporary:
        directory = Path(temporary)
        (directory / "key.pem").write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        (directory / "cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        uvicorn.run(
            bridge,
            host="127.0.0.1",
            port=18443,
            ssl_keyfile=str(directory / "key.pem"),
            ssl_certfile=str(directory / "cert.pem"),
            access_log=False,
            log_level="warning",
            proxy_headers=False,
        )
