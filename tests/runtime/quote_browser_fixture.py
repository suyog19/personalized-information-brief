"""Scripted IAM + actual cookie bridge/ProductAPI/Dapr/Postgres over isolated TLS.

Test only: no live IAM/provider calls. Build pib-app/dist-browser before starting.
"""

import asyncio
import mimetypes
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

sys.path.insert(0, str(Path(__file__).parent))
from integrated_research_support import application, install  # noqa: E402

from pib.api.browser_session import BrowserSession  # noqa: E402
from pib.bootstrap.runtime_server import RuntimeAPI, product_api  # noqa: E402
from pib.core.errors import ErrorCategory  # noqa: E402
from pib.identity.models import Principal  # noqa: E402
from pib.runtime.policy import fail  # noqa: E402

ORIGINS = {"https://localhost:18766", "https://pib143-integration-runner:18766"}
SCENARIOS = {"quote-partial", "isolation-partial"}
TOKEN = "sj_sess_ses_" + "c" * 32 + "." + "d" * 48
# Existing research fixture authorization accepts runtime-test: owners. Identity
# remains independent of the synthetic credential and its rotation/format.
OWNER = "runtime-test:browser-recovery"
DIST = Path(__file__).resolve().parents[2] / "pib-app" / "dist-browser"


class FixtureAuthentication:
    def __init__(self, authority):
        self.authority = authority

    async def authenticate(self, token):
        if not self.authority.accepts(token):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_AUTHENTICATION_DENIED")
        return Principal(user_id=OWNER)


class FixtureIAM:
    def __init__(self):
        self.valid = False
        self.expires = datetime.now(UTC) + timedelta(hours=1)

    def accepts(self, token):
        return self.valid and token == TOKEN and datetime.now(UTC) < self.expires

    def __call__(self, request):
        path = request.url.path
        if path == "/auth/otp/request":
            return httpx.Response(202, json={"status": "accepted"})
        if path == "/auth/otp/verify":
            self.valid = True
            self.expires = datetime.now(UTC) + timedelta(hours=1)
            return httpx.Response(200, json={"accessToken": TOKEN, **self.projection()})
        authorization = request.headers.get("authorization", "")
        if not authorization.startswith("Bearer ") or not self.accepts(authorization[7:]):
            return httpx.Response(401)
        if path == "/auth/logout":
            self.valid = False
            return httpx.Response(200, json={"status": "logged_out"})
        if path == "/me":
            return httpx.Response(200, json=self.projection())
        return httpx.Response(404)

    def projection(self):
        return {
            "user": {"emailId": "fixture@example.test", "roles": ["USER"], "status": "ACTIVE"},
            "session": {"expiresAt": self.expires.isoformat()},
        }


def fixture_bridge(api, origin, dist=DIST, *, authority):
    if origin not in ORIGINS:
        raise ValueError("explicit isolated HTTPS PIB_BROWSER_FIXTURE_ORIGIN required")
    if not (dist / "index.html").is_file():
        raise ValueError("Build pib-app/dist-browser before starting the recovery fixture")

    async def surface(scope, receive, send):
        path = scope["path"]
        if path.startswith("/api/"):
            await api(scope, receive, send)
            return
        # No direct auth endpoint; only the production /browser bridge handles IAM.
        candidate = (dist / path.lstrip("/")).resolve()
        status = 200
        if path.startswith(("/auth/", "/me")) or not candidate.is_relative_to(dist.resolve()):
            status, body, content_type = 404, b"{}", b"application/json"
        else:
            if not candidate.is_file():
                candidate = dist / "index.html"
            body = candidate.read_bytes()
            content_type = (
                mimetypes.guess_type(candidate)[0] or "application/octet-stream"
            ).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", content_type), (b"cache-control", b"no-store")],
            }
        )
        await send({"type": "http.response.body", "body": body})

    return BrowserSession(
        surface,
        origin=origin,
        iam_base_url="https://synthetic-iam.invalid",
        transport=httpx.MockTransport(authority),
    )


def certificate(directory):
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
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.DNSName("pib143-integration-runner")]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    (directory / "key.pem").write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    (directory / "cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))


async def main():
    origin = os.environ.get("PIB_BROWSER_FIXTURE_ORIGIN")
    mode = os.environ.get("PIB_TEST_RESEARCH_CASE")
    if origin not in ORIGINS or mode not in SCENARIOS:
        raise ValueError("explicit isolated HTTPS origin and supported research scenario required")
    if not (DIST / "index.html").is_file():
        raise ValueError("Build pib-app/dist-browser before starting the recovery fixture")
    app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], mode)
    await install(app, program)
    authority = FixtureIAM()
    auth = FixtureAuthentication(authority)
    product = product_api(app, auth)
    product.research = research
    api = fixture_bridge(RuntimeAPI(app, auth, product=product), origin, authority=authority)
    with TemporaryDirectory(prefix="pib143-recovery-") as temporary:
        directory = Path(temporary)
        ready = directory / "worker.ready"
        certificate(directory)
        worker = subprocess.Popen(
            [sys.executable, "tests/runtime/integrated_research_support.py"],
            env={**os.environ, "PIB_TEST_WORKER_READY": str(ready), "PIB_TEST_RESEARCH_CASE": mode},
        )
        try:
            async with asyncio.timeout(30):
                while not ready.exists():
                    if worker.poll() is not None:
                        raise RuntimeError("isolated synthetic worker exited")
                    await asyncio.sleep(0.1)

            async def reconcile():
                while True:
                    await product.service.reconcile_presentations()
                    await asyncio.sleep(0.2)

            reconcile_task = asyncio.create_task(reconcile())
            try:
                await uvicorn.Server(
                    uvicorn.Config(
                        api,
                        host="0.0.0.0",
                        port=18766,
                        log_level="warning",
                        lifespan="off",
                        access_log=False,
                        proxy_headers=False,
                        ssl_keyfile=str(directory / "key.pem"),
                        ssl_certfile=str(directory / "cert.pem"),
                    )
                ).serve()
            finally:
                reconcile_task.cancel()
        finally:
            worker.terminate()
            worker.wait(timeout=10)


if __name__ == "__main__":
    asyncio.run(main())
