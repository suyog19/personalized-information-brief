"""Disposable loopback-only trace UI fixture; synthetic identity and content only."""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

import uvicorn

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.api.product_api import ProductAPI
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from pib.model.execution_trace import ExecutionTraceService, Invocation, invocation_context, trace
from tests.integration.test_execution_trace_discovery import title
from tests.integration.test_execution_trace_followup import tracking
from tests.integration.test_postgres_runtime import admitted
from tests.provider_admin_server import Surface, SyntheticAuthentication


async def admit_fixture_run(db, owner):
    # A fresh fixture launch is a new operation, not replay of an earlier run.
    return await admitted(db, owner, idempotency_key="trace-ui:" + uuid4().hex)


class TraceSurface(Surface):
    def __init__(self, api, run_id):
        super().__init__(api)
        self.run_id = run_id

    async def __call__(self, scope, receive, send):
        if scope["path"] != "/__test/trace-identity":
            return await super().__call__(scope, receive, send)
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
        await send(
            {"type": "http.response.body", "body": json.dumps({"run_id": self.run_id}).encode()}
        )


async def main():
    dsn = os.environ["PIB_TEST_POSTGRES_DSN"]
    if "tests" not in dsn:
        raise ValueError("Explicit disposable tests database required")
    db = Database(dsn)
    await migrate_database(db, migrations_directory=Path("migrations"))
    owner = Principal(user_id="synthetic-admin", roles=("ADMIN",))
    # Each fixture launch seeds a new operation. Legacy and independent-admin
    # suites share this disposable database; never replay a key with a new run ID.
    repository, _, snapshot = await admit_fixture_run(db, owner)
    record = await repository.get(owner, snapshot.agent_run_id)
    sink = PostgresExecutionTrace(db)
    service = ExecutionTraceService(sink)
    current = await sink.settings(owner)
    if current["enabled"]:
        other = Principal(user_id="synthetic-user")
        other_repository, _, other_snapshot = await admit_fixture_run(db, other)
        other_record = await other_repository.get(other, other_snapshot.agent_run_id)
        other_need = await tracking(
            db, other, other_snapshot.agent_run_id, other_record.conversation_id
        )
        async with db.transaction() as cx:
            await title(cx, other, other_need.id, "Other user's failed diagnostic attempt")
        with invocation_context(
            Invocation(
                other,
                other_snapshot.agent_run_id,
                other_record.conversation_id,
                "synthetic:other-owner",
                "synthetic:prompt:v1",
                "synthetic:schema:v1",
                recorder=service,
                attempt=1,
            )
        ):
            await trace("ATTEMPT_STARTED")
            await trace("REQUEST", artifact=b'{"synthetic":"other-owner request"}')
            await trace("RESPONSE", artifact=b'{"synthetic":"other-owner response"}')
            await trace("EXECUTION_FAILED", status="FAILED")
        with invocation_context(
            Invocation(
                owner,
                snapshot.agent_run_id,
                record.conversation_id,
                "synthetic:large-response",
                "synthetic:prompt:v1",
                "synthetic:schema:v1",
                recorder=service,
                attempt=1,
            )
        ):
            await trace(
                "REQUEST",
                artifact={"instructions": "Synthetic browser request"},
                provider="openai",
                model="synthetic-not-dispatched",
            )
            await trace(
                "RESPONSE",
                artifact=json.dumps({"synthetic": "x" * 131072, "tail": "original-tail"}).encode(),
            )
        with invocation_context(
            Invocation(
                owner,
                snapshot.agent_run_id,
                record.conversation_id,
                "synthetic:thinking-response",
                "synthetic:prompt:v1",
                "synthetic:schema:v1",
                recorder=service,
                attempt=1,
            )
        ):
            await trace(
                "RESPONSE", artifact={"content": [{"type": "thinking", "thinking": "blocked"}]}
            )
    api = ProductAPI(
        None,
        SyntheticAuthentication(),
        administration=PostgresOperatorProviderControls(db),
        execution_trace=sink,
        trace_service=service,
    )
    surface = TraceSurface(api, snapshot.agent_run_id)
    config = uvicorn.Config(
        surface, host="127.0.0.1", port=18158, log_level="warning", loop="asyncio"
    )
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
