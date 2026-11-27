"""Unpaid localhost browser boundary fixture using normal local composition.

No provider credentials or production policies. Only two synthetic owners and
one allowlisted disclosure are admissible. Not semantic-quality evidence.
"""

import asyncio
import json
import mimetypes
import os
from pathlib import Path

import uvicorn

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.bootstrap.local_runtime import compose_local_runtime
from pib.identity.models import AuthorizationDecision, Principal
from tests.phase7_support import Fence, Learner
from tests.runtime.support import TestModel as FixedModel


class SyntheticPolicy:
    async def authenticate(self, token):
        if token not in {"consent-owner", "consent-decline"}:
            raise ValueError("Synthetic owner required")
        return Principal(user_id="runtime-test:" + token + ":" + os.environ["PIB_CONSENT_TEST_ID"])

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id.startswith("runtime-test:consent-"),
            policy_version="synthetic-consent-only",
            reason_code="SYNTHETIC_ONLY",
        )

    async def permit_narrative(self, principal, prose):
        return prose.strip() == "Prefers concise explanations."

    async def sanitize(self, principal, evidence):
        return (
            "I prefer concise explanations." if evidence.original_expression == "direct" else None
        )


class Surface:
    def __init__(self, api):
        self.api = api

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].startswith("/api/"):
            return await self.api(scope, receive, send)
        path = scope["path"]
        if path.startswith("/auth/") or path == "/me":
            value = {}
            if path == "/auth/otp/verify":
                body = await self.api.product.body(receive)
                token = (
                    "consent-decline" if body["emailId"].startswith("decline") else "consent-owner"
                )
                value = {"accessToken": token}
            elif path == "/me":
                value = {"user": {"status": "ACTIVE", "roles": ["USER"]}}
            content, kind = json.dumps(value).encode(), b"application/json"
        else:
            root = Path("pib-app/dist").resolve()
            target = (root / path.lstrip("/")).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                target = root / "index.html"
            content, kind = (
                target.read_bytes(),
                (mimetypes.guess_type(str(target))[0] or "text/plain").encode(),
            )
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", kind), (b"cache-control", b"no-store")],
            }
        )
        await send({"type": "http.response.body", "body": content})


async def main():
    database = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    await database.migrate_all(Path("migrations"))
    policy = SyntheticPolicy()
    api = compose_local_runtime(
        database=database,
        model=FixedModel(database),
        authentication=policy,
        authorization=policy,
        telemetry=PostgresTelemetry(database.dsn),
        provider_name="test",
        model_name="test",
        input_token_price_usd=0.0000004,
        output_token_price_usd=0.0000016,
        privacy=policy,
        sanitizer=policy,
        restore_fence=Fence(),
        semantics=Learner(database),
    )
    config = uvicorn.Config(
        Surface(api), host="127.0.0.1", port=18145, access_log=False, loop="none"
    )
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
