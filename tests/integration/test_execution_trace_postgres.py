"""Private trace lifecycle on disposable PostgreSQL, without provider traffic."""

import asyncio
import base64
import json
import os
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.application.models import ProductError
from pib.identity.models import Principal
from pib.model.execution_trace import ExecutionTraceService, Invocation, invocation_context, trace
from tests.integration.test_postgres_runtime import admitted
from tests.integration.test_research_storage import run

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


async def fixture():
    db = Database(DSN)
    await db.migrate_all(Path("migrations"))
    owner = Principal(user_id="trace:" + uuid4().hex, roles=("ADMIN",))
    repository, _, snapshot = await admitted(db, owner)
    record = await repository.get(owner, snapshot.agent_run_id)
    sink = PostgresExecutionTrace(db)
    setting = await sink.settings(owner)
    if not setting["enabled"]:
        await sink.settings(owner, {"enabled": True, "expected_version": setting["version"]})
    invocation = Invocation(
        owner,
        snapshot.agent_run_id,
        record.conversation_id,
        "trace:operation",
        "trace:prompt:v1",
        "trace:schema:v1",
        recorder=ExecutionTraceService(sink),
    )
    return db, owner, sink, invocation


def diagnostic_admin(owner):
    return Principal(user_id="diagnostic-admin", tenant_id=owner.tenant_id, roles=("ADMIN",))


def test_exact_private_payload_default_toggle_restart_and_tenant_denial():
    async def exercise():
        _, owner, sink, invocation = await fixture()
        raw = b'{ "synthetic": "unaltered", "extra": [1,2,3] }\n'
        with invocation_context(invocation):
            await trace("RESPONSE", artifact=raw)
        listing = await sink.index(owner, {"run": invocation.run_id})
        event = listing["items"][0]
        assert (
            base64.b64decode((await sink.artifact(diagnostic_admin(owner), event["id"]))["base64"])
            == raw
        )
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await sink.artifact(Principal(user_id=owner.user_id), event["id"])
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await sink.artifact(
                Principal(user_id="other", tenant_id="another-tenant", roles=("ADMIN",)),
                event["id"],
            )
        current = await sink.settings(owner)
        saved = await sink.settings(
            owner, {"enabled": False, "expected_version": current["version"]}
        )
        restarted = PostgresExecutionTrace(Database(DSN))
        assert await restarted.settings(owner) == saved
        with pytest.raises(ProductError, match="CONFLICT"):
            await sink.settings(owner, {"enabled": True, "expected_version": current["version"]})
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"new": "not retained"})
        after = await sink.index(owner, {"run": invocation.run_id})
        assert after["items"][-1]["event"]["capture_status"] == "DISABLED"
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        await sink.settings(owner, {"enabled": True, "expected_version": saved["version"]})

    run(exercise())


def test_off_wins_between_preparation_and_flush_without_affecting_old_artifacts():
    async def exercise():
        _, owner, sink, invocation = await fixture()
        invocation.defer_io = True
        invocation.capture_enabled = True
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"synthetic": "buffered before OFF"})
            current = await sink.settings(owner)
            await sink.settings(owner, {"enabled": False, "expected_version": current["version"]})
            await invocation.recorder.flush(invocation)
        listing = await sink.index(owner, {"run": invocation.run_id})
        assert listing["items"][0]["event"]["capture_status"] == "DISABLED"
        assert "base64" not in await sink.artifact(
            diagnostic_admin(owner), listing["items"][0]["id"]
        )

    run(exercise())


def test_explicit_erasure_physically_deletes_copies_and_restore_fences_reads():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        scope = owner_scope(owner)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
                "VALUES(%s,%s)",
                ("synthetic", scope),
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_controls(tenant_scope,owner_scope) VALUES(%s,%s)",
                ("synthetic", scope),
            )
        restored = True

        async def restore():
            return restored

        sink.restore_check = restore
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"synthetic": "private context"})
        listing = await sink.index(owner, {"run": invocation.run_id})
        event = listing["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        restored = False
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        restored = True
        async with db.transaction() as cx:
            await cx.execute(
                "SELECT pii.erase_llm_trace_owner(owner_scope) FROM pii.user_knowledge_generations "
                "WHERE owner_scope=%s",
                (scope,),
            )
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.llm_trace_payloads WHERE event_id=%s",
                    (event["id"],),
                )
            ).fetchone()
            assert count["n"] == 0
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"

    run(exercise())


def test_expiry_purges_diagnostic_bytes_without_changing_runtime_receipts():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"synthetic": "expiring"})
        listing = await sink.index(owner, {"run": invocation.run_id})
        event = listing["items"][0]
        async with db.transaction() as cx:
            before = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s", (invocation.run_id,)
                )
            ).fetchone()
            await cx.execute(
                "UPDATE pii.llm_trace_invocations SET expires_at=now()-interval '1 second' "
                "WHERE trace_id=%s",
                (invocation.trace_id,),
            )
            purged = await (
                await cx.execute(
                    "SELECT pii.purge_llm_trace_payloads(%s) AS n", (owner_scope(owner),)
                )
            ).fetchone()
            assert purged["n"] == 1
            after = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s", (invocation.run_id,)
                )
            ).fetchone()
            assert before == after
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"

    run(exercise())


def test_source_deadline_before_run_expiry_denies_and_physically_purges_trace_copy():
    from tests.integration.test_global_source_storage_postgres import fixture as sources

    async def exercise():
        values, sessions, launch, _, result, permit = await sources()
        db, owner = values[:2]
        owner = owner.model_copy(update={"roles": ("ADMIN",)})
        permit = permit.model_copy(update={"expires_at": datetime.now(UTC) + timedelta(seconds=3)})
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        sink = PostgresExecutionTrace(db)
        sink.source_check = sessions.source_storage_check
        current = await sink.settings(owner)
        if not current["enabled"]:
            await sink.settings(owner, {"enabled": True, "expected_version": current["version"]})
        invocation = Invocation(
            owner,
            launch.start.agent_run_id,
            "synthetic-source-conversation",
            "source:trace",
            "trace:prompt:v1",
            "trace:schema:v1",
            recorder=ExecutionTraceService(sink),
        )
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"input": "Synthetic retained source passage"})
        listing = await sink.index(owner, {"run": launch.admission.run_ref})
        event = listing["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        await asyncio.sleep(3.1)
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        async with db.transaction() as cx:
            purged = await (
                await cx.execute(
                    "SELECT pii.purge_llm_trace_payloads(%s) AS n", (owner_scope(owner),)
                )
            ).fetchone()
            assert purged["n"] == 1
            retained = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.research_source_permits "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), launch.admission.run_ref),
                )
            ).fetchone()
            assert retained["n"] == 1

    run(exercise())


def test_large_concurrent_artifacts_are_complete_and_measure_storage_and_latency():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        raw = json.dumps({"synthetic": "x" * 1048576, "tail": "exact-tail"}).encode()
        service = invocation.recorder

        async def capture(index, prefix):
            item = replace(invocation, trace_id=uuid4().hex, operation_ref=f"{prefix}:{index}")
            with invocation_context(item):
                await trace("REQUEST", artifact=raw)
            return item.trace_id

        current = await sink.settings(owner)
        disabled = await sink.settings(
            owner, {"enabled": False, "expected_version": current["version"]}
        )
        started = time.perf_counter()
        await asyncio.gather(*(capture(i, "off") for i in range(4)))
        off_seconds = time.perf_counter() - started
        await sink.settings(owner, {"enabled": True, "expected_version": disabled["version"]})
        started = time.perf_counter()
        identities = await asyncio.gather(*(capture(i, "on") for i in range(4)))
        on_seconds = time.perf_counter() - started
        assert service.capture_failures == 0
        listing = await sink.index(owner, {"run": invocation.run_id})
        complete = [e for e in listing["items"] if e["trace_id"] in identities]
        assert len(complete) == 4
        read_started = time.perf_counter()
        for event in complete:
            artifact = await sink.artifact(diagnostic_admin(owner), event["id"])
            assert artifact["capture_status"] == "COMPLETE"
            assert base64.b64decode(artifact["base64"]) == raw
        read_seconds = time.perf_counter() - read_started
        async with db.transaction() as cx:
            storage = await (
                await cx.execute(
                    "SELECT sum(octet_length(p.body)) AS "
                    "bytes,sum(pg_column_size(p.body)) AS column_bytes "
                    "FROM pii.llm_trace_payloads p JOIN pii.llm_trace_events e ON e.id=p.event_id "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) WHERE t.trace_id=ANY(%s)",
                    (identities,),
                )
            ).fetchone()
        assert storage["bytes"] == 4 * len(raw)
        print(
            json.dumps(
                {
                    "trace_benchmark": {
                        "concurrency": 4,
                        "artifact_bytes": len(raw),
                        "off_metadata_seconds": round(off_seconds, 4),
                        "on_full_capture_seconds": round(on_seconds, 4),
                        "four_download_reads_seconds": round(read_seconds, 4),
                        "retained_bytes": int(storage["bytes"]),
                        "postgres_column_size_bytes": int(storage["column_bytes"]),
                        "capture_failures": service.capture_failures,
                    }
                }
            )
        )

    run(exercise())
