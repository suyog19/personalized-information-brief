"""Loopback TEST-only UI fixture. Synthetic IAM; no model/search capability."""

import asyncio
import json
import mimetypes
import os
from pathlib import Path

import uvicorn

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.credential_audit import PostgresCredentialAudit
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.memory import MemorySecretStore
from pib.api.product_api import ProductAPI
from pib.application.provider_credentials import ProviderCredentials
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail


class SyntheticAuthentication:
    async def authenticate(self, token):
        if token not in {"synthetic-admin", "synthetic-user"}:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_SESSION_REQUIRED")
        return Principal(user_id=token, roles=("ADMIN",) if token.endswith("admin") else ())


class Surface:
    def __init__(self, api):
        self.api = api
        artifact = os.environ.get("PIB_TEST_WEB_ARTIFACT", "legacy")
        if artifact not in {"legacy", "admin"}:
            raise ValueError("TEST web artifact must be legacy or admin")
        self.web_root = Path("web/dist-admin" if artifact == "admin" else "web/dist").resolve()
        if not (self.web_root / "index.html").is_file():
            raise ValueError("Build the selected TEST web artifact before starting the fixture")

    async def __call__(self, scope, receive, send):
        path = scope["path"]
        status = 200
        kind = b"application/json"
        if path == "/auth/otp/verify":
            body = await self.api.body(receive)
            if body.get("emailId") not in {"admin@example.test", "user@example.test"}:
                status, value = 401, {}
            else:
                value = {"accessToken": "synthetic-" + body["emailId"].split("@")[0]}
        elif path == "/me":
            token = dict(scope.get("headers", [])).get(b"authorization", b"").decode()
            roles = ["USER", "ADMIN"] if token == "Bearer synthetic-admin" else ["USER"]
            value = {"user": {"status": "ACTIVE", "roles": roles}}
        elif path == "/auth/otp/request":
            status, value = 202, {}
        elif path == "/api/v1/tracking":
            value = {"items": []}
        elif path.startswith("/api/"):
            return await self.api(scope, receive, send)
        elif path.startswith("/auth/"):
            value = {}
        else:
            root = self.web_root
            target = (root / path.lstrip("/")).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                target = root / "index.html"
            content = target.read_bytes()
            kind = (mimetypes.guess_type(str(target))[0] or "text/plain").encode()
            value = None
        if kind == b"application/json":
            content = json.dumps(value).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", kind),
                    (b"cache-control", b"no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": content})


async def main():
    dsn = os.environ["PIB_TEST_POSTGRES_DSN"]
    if "tests" not in dsn:
        raise ValueError("Explicit isolated TEST database required")
    db = Database(dsn)
    await db.migrate_all(Path("migrations"))
    secret_store = MemorySecretStore()
    if os.environ.get("PIB_TEST_SECRET_DIRECTORY"):
        from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore

        secret_store = EncryptedFileSecretStore(
            Path(os.environ["PIB_TEST_SECRET_DIRECTORY"]),
            Path(os.environ["PIB_TEST_SECRET_KEY_FILE"]),
        )
    api = ProductAPI(
        None,
        SyntheticAuthentication(),
        administration=PostgresOperatorProviderControls(db),
        capabilities=PostgresCapabilities(db),
        credentials=ProviderCredentials(secret_store, PostgresCredentialAudit(db)),
    )
    await uvicorn.Server(
        uvicorn.Config(
            Surface(api),
            host=os.environ.get("PIB_TEST_BROWSER_HOST", "127.0.0.1"),
            port=int(os.environ.get("PIB_TEST_BROWSER_PORT", "18148")),
            access_log=False,
            loop="none",
        )
    ).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
