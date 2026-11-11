"""Diagnostic retention is independent of acceptance, generation and workflow state."""

import base64
import os
from dataclasses import replace
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.core.errors import PortError
from pib.model.execution_trace import flush_trace, invocation_context, prepare_trace, trace
from tests.integration.test_execution_trace_postgres import fixture
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(not os.getenv("PIB_TEST_POSTGRES_DSN"), reason="disposable PG")


@pytest.mark.parametrize("erasure", ["clear", "withdrawal"])
@pytest.mark.parametrize("cleanup_unavailable", [False, True])
def test_normal_changes_preserve_originals_but_explicit_erasure_blocks_pending_reinsertion(
    monkeypatch, erasure, cleanup_unavailable
):
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")

    async def exercise():
        db, owner, sink, invocation = await fixture()
        repo = PostgresUserKnowledgeRepository(db)
        await repo.set_controls(owner, learning=True, personalization=True)

        async def restored():
            return True

        sink.restore_check = restored
        raw = b'{"type":"thinking","api_key":"synthetic model content","unapproved":true}'
        original = replace(
            invocation, defer_io=True, schema_version="typed-task-privacy-decision-v0.2"
        )
        with invocation_context(original):
            await prepare_trace()
            await trace("RESPONSE", artifact=raw)
            await flush_trace()
        event = (await sink.index(owner, {"run": invocation.run_id}))["items"][0]
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=generation+1 "
                "WHERE owner_scope=%s",
                (owner_scope(owner),),
            )
        assert base64.b64decode((await sink.artifact(owner, event["id"]))["base64"]) == raw
        buffered = replace(original, trace_id=uuid4().hex, retention_epoch=None, pending=[])
        with invocation_context(buffered):
            await prepare_trace()
            await trace("RESPONSE", artifact=raw)
            if cleanup_unavailable:
                async with db.transaction() as cx:
                    await cx.execute(
                        "ALTER FUNCTION pii.erase_llm_trace_owner(text) "
                        "RENAME TO erase_llm_trace_owner_test_unavailable"
                    )
            try:
                if erasure == "clear":
                    await repo.clear_all(owner)
                else:
                    await repo.set_controls(owner, learning=False, personalization=False)
            finally:
                if cleanup_unavailable:
                    async with db.transaction() as cx:
                        await cx.execute(
                            "ALTER FUNCTION pii.erase_llm_trace_owner_test_unavailable(text) "
                            "RENAME TO erase_llm_trace_owner"
                        )
            await flush_trace()
        listing = await sink.index(owner, {"run": invocation.run_id})
        assert listing["items"][-1]["event"]["capture_status"] == "WITHHELD_BY_POLICY"
        assert (await sink.artifact(owner, event["id"]))["capture_status"] == "WITHHELD_BY_POLICY"
        async with db.transaction() as cx:
            await cx.execute("SELECT pii.purge_llm_trace_payloads(%s)", (owner_scope(owner),))
            copies = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.llm_trace_payloads p "
                    "JOIN pii.llm_trace_events e ON p.event_id=e.id JOIN "
                    "pii.llm_trace_invocations t "
                    "USING(trace_id) WHERE t.owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
            assert copies["n"] == 0

    run(exercise())


def test_authoritative_erasure_counters_cannot_be_reset_or_deleted(monkeypatch):
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")

    async def exercise():
        db, owner, _, _ = await fixture()
        repo = PostgresUserKnowledgeRepository(db)
        await repo.set_controls(owner, learning=True, personalization=True)
        scope = owner_scope(owner)
        # A direct authorized SQL withdrawal must also advance the durable fence.
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.user_knowledge_controls SET learning_enabled=false "
                "WHERE owner_scope=%s",
                (scope,),
            )
            row = await (
                await cx.execute(
                    "SELECT trace_withdrawal_epoch FROM "
                    "pii.user_knowledge_controls WHERE owner_scope=%s",
                    (scope,),
                )
            ).fetchone()
            assert row["trace_withdrawal_epoch"] == 1
        await repo.clear_all(owner)
        for table, column in [
            ("user_knowledge_generations", "trace_erasure_generation"),
            ("user_knowledge_controls", "trace_withdrawal_epoch"),
        ]:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(
                        f"UPDATE pii.{table} SET {column}=0 WHERE owner_scope=%s", (scope,)
                    )
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(f"DELETE FROM pii.{table} WHERE owner_scope=%s", (scope,))

    run(exercise())
