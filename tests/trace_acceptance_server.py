"""Isolated HTTP/PG/Dapr acceptance composition. All providers and IAM are synthetic.

Real production SDK serialization/trace hooks, Runtime, API, review and publication
are exercised. MockTransport cannot dispatch externally; no real credential loads.
"""

import asyncio
import hashlib
import json
import os
import sys
import threading
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx
import uvicorn
from openai import AsyncOpenAI

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.postgres.database import Database
from pib.bootstrap.local_dev import migrate_database
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal
from tests.runtime.integrated_research_support import ResearchModel, application, install
from tests.standard_local_server import Surface

CONSTRUCTOR_LOCK = threading.Lock()
EVIDENCE = Path(os.environ.get("PIB_TRACE_ACCEPTANCE_EVIDENCE", "/evidence/http"))


def guard():
    if os.environ.get(
        "PIB_TEST_TRACE_ACCEPTANCE"
    ) != "1" or "trace_acceptance_tests" not in os.environ.get("PIB_TEST_POSTGRES_DSN", ""):
        raise ValueError("Explicit isolated trace acceptance TEST configuration required")
    if any(name.startswith("AWS_") or name.endswith("_API_KEY") for name in os.environ):
        raise ValueError("No external credentials are permitted in this deterministic fixture")


class TransportModel:
    def __init__(self, database, mode):
        self.oracle = ResearchModel(database, mode)

    async def generate(self, request, output_type):
        fixture = await self.oracle.generate(request, output_type)
        normalized = output_type.model_validate(fixture.output).model_dump(mode="json")
        identity = uuid4().hex

        async def handler(outbound):
            # An independent transport witness, not a reconstruction from trace data.
            body = {
                "id": "resp_" + identity,
                "object": "response",
                "created_at": 0,
                "status": "completed",
                "model": "gpt-6-sol",
                "metadata": {"fixture": "café — synthetic"},
                "output": [
                    {
                        "id": "msg_" + identity,
                        "type": "message",
                        "role": "assistant",
                        "status": "completed",
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps(normalized, ensure_ascii=False),
                                "annotations": [],
                            }
                        ],
                    }
                ],
                "usage": {
                    "input_tokens": 10,
                    "output_tokens": 10,
                    "total_tokens": 20,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 0},
                },
            }
            raw = ("\n" + json.dumps(body, ensure_ascii=False, indent=2) + "\n").encode()
            EVIDENCE.mkdir(parents=True, exist_ok=True)
            (EVIDENCE / (identity + ".request.bin")).write_bytes(outbound.content)
            (EVIDENCE / (identity + ".response.bin")).write_bytes(raw)
            metadata = {
                "operation_ref": request.operation_ref,
                "prompt_version": request.prompt_version,
                "schema": output_type.__name__,
                "request_sha256": hashlib.sha256(outbound.content).hexdigest(),
                "response_sha256": hashlib.sha256(raw).hexdigest(),
                "input_tokens": 10,
                "output_tokens": 10,
                "external_dispatches": 0,
            }
            (EVIDENCE / (identity + ".json")).write_text(json.dumps(metadata), encoding="utf-8")
            return httpx.Response(200, content=raw, headers={"content-type": "application/json"})

        # Only fixture client construction is replaced. Both capture hooks and
        # SDK request/response serialization are the actual production adapter.
        def client(**kwargs):
            return AsyncOpenAI(
                **kwargs, http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
            )

        with CONSTRUCTOR_LOCK, patch("pib.adapters.openai.model.AsyncOpenAI", client):
            adapter = OpenAIModelAdapter(api_key="synthetic-never-dispatched", model="gpt-6-sol")
        try:
            return await adapter.generate(request, output_type)
        finally:
            await adapter.aclose()


class Authentication:
    async def authenticate(self, token):
        if token not in {"synthetic-admin", "synthetic-user", "synthetic-foreign"}:
            raise ValueError("Synthetic TEST session required")
        return Principal(
            user_id="runtime-test:trace-acceptance:" + token,
            roles=("USER", "ADMIN")
            if token in {"synthetic-admin", "synthetic-foreign"}
            else ("USER",),
        )


class BrowserSurface(Surface):
    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or not (path.startswith("/auth/") or path == "/me"):
            return await super().__call__(scope, receive, send)
        value = {}
        if path == "/auth/otp/verify":
            body = await self.api.product.body(receive)
            if body.get("emailId") != "admin@example.test" or body.get("otp") != "123456":
                raise ValueError("Synthetic TEST identity and fixed fixture OTP required")
            value = {"accessToken": "synthetic-admin"}
        elif path == "/me":
            principal = await Authentication().authenticate(
                dict(scope.get("headers", []))
                .get(b"authorization", b"")
                .decode()
                .removeprefix("Bearer ")
            )
            value = {
                "user": {
                    "emailId": "admin@example.test",
                    "status": "ACTIVE",
                    "roles": list(principal.roles),
                }
            }
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"cache-control", b"no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": json.dumps(value).encode()})


async def initialize():
    database = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    await migrate_database(database, migrations_directory=Path("migrations"))
    async with database.transaction() as cx:
        await cx.execute(
            "CREATE TABLE pii.test_provider_calls "
            "(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,operation_ref text NOT NULL)"
        )
        await cx.execute(
            "CREATE TABLE pii.test_integrated_research_calls "
            "(kind text,operation_ref text,run_ref text)"
        )
        await cx.execute(
            "INSERT INTO pii.knowledge_restore_gate VALUES(true,'synthetic-trace-acceptance')"
        )
    # Reapply the real bootstrap after fixture-only counter tables exist.
    await migrate_database(database, migrations_directory=Path("migrations"))
    app, _, program = application(
        database.dsn, "brief-supported", provider_name="openai", model_name="gpt-6-sol"
    )
    await install(app, program)
    print("Isolated synthetic acceptance schema and programme initialized; no provider dispatch.")


async def serve():
    app, research, _ = application(
        os.environ["PIB_TEST_POSTGRES_DSN"],
        "brief-supported",
        dapr_host="sidecar",
        model_factory=TransportModel,
        provider_name="openai",
        model_name="gpt-6-sol",
        input_token_price_usd=0.000002,
        output_token_price_usd=0.00001,
        precreated_tables=True,
    )
    async with app.database.transaction() as cx:
        identity = await (await cx.execute("SELECT current_user,session_user")).fetchone()
        if identity != {"current_user": "pii_app", "session_user": "pii_app"}:
            raise ValueError("Acceptance serving process must authenticate directly as pii_app")
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    product.workbench.dev_owners = frozenset({await authentication.authenticate("synthetic-admin")})
    api = RuntimeAPI(app, authentication, product=product)
    print("SYNTHETIC ONLY: actual API/SDK/PG/Dapr, no live IAM/model/source evidence.", flush=True)
    await uvicorn.Server(
        uvicorn.Config(
            BrowserSurface(api), host="0.0.0.0", port=8000, access_log=False, loop="none"
        )
    ).serve()


if __name__ == "__main__":
    guard()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(initialize() if sys.argv[1:] == ["initialize"] else serve())
