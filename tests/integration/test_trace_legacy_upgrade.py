"""A new retention policy must never resurrect previously denied originals."""

import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from pib.adapters.postgres.database import Database
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from tests.integration.test_epic117_initial_migrations import isolated_test_target
from tests.integration.test_research_storage import run

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or not os.environ.get("PIB_TEST_POSTGRES_CONTAINER"),
    reason="explicit owned disposable PostgreSQL required",
)


@pytest.mark.parametrize("baseline", [54, 56])
def test_upgrade_keeps_legacy_denial_without_reinterpreting_v2_business_changes(baseline):
    async def exercise():
        isolated_test_target(DSN)
        name = "pib_trace_upgrade_tests_" + uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as cx:
            cx.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        db = Database(make_conninfo(DSN, dbname=name))
        for path in sorted(Path("migrations").glob("*.sql")):
            if int(path.name.split("_", 1)[0]) <= baseline:
                await db.migrate(path)
        version = "llm-execution-trace:v0.1" if baseline == 54 else "llm-execution-trace:v0.2"
        raw = b'{"synthetic":"original before upgrade"}'
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
                "VALUES('synthetic','synthetic-owner')"
            )
            await cx.execute(
                "INSERT INTO pii.llm_trace_invocations(trace_id,owner_scope,principal,"
                "runtime_run_ref,conversation_id,operation_ref,prompt_version,schema_version,"
                "execution_kind,generation) VALUES('before-clear','synthetic-owner','{}',"
                "'application:synthetic','synthetic-conversation','synthetic-op','p:v1','s:v1',"
                "'APPLICATION',0)"
            )
            event = await (
                await cx.execute(
                    "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                    "VALUES('before-clear',1,jsonb_build_object('version',%s::text,"
                    "'event','RESPONSE','capture_status','COMPLETE'),clock_timestamp()) "
                    "RETURNING id",
                    (version,),
                )
            ).fetchone()
            await cx.execute("INSERT INTO pii.llm_trace_payloads VALUES(%s,%s)", (event["id"], raw))
            # Legacy cleanup catches this real permission failure, while generation commits.
            await cx.execute("REVOKE DELETE ON pii.llm_trace_payloads FROM pii_evidence_lifecycle")
            await cx.execute("UPDATE pii.user_knowledge_generations SET generation=1")
            await cx.execute("GRANT DELETE ON pii.llm_trace_payloads TO pii_evidence_lifecycle")
            live_before = await (
                await cx.execute("SELECT pii.llm_trace_live('before-clear') AS live")
            ).fetchone()
            assert live_before["live"] is (baseline == 56)
            retained = await (
                await cx.execute(
                    "SELECT body FROM pii.llm_trace_payloads WHERE event_id=%s", (event["id"],)
                )
            ).fetchone()
            assert bytes(retained["body"]) == raw
            # A valid original captured after the historical mutation must survive too.
            await cx.execute(
                "INSERT INTO pii.llm_trace_invocations SELECT 'after-clear',owner_scope,principal,"
                "runtime_run_ref,conversation_id,tracking_ref,research_run_ref,operation_ref,"
                "prompt_version,schema_version,versions,request_fingerprint,1,controls_revision,"
                "restore_epoch,created_at,expires_at,execution_kind"
                + (
                    ",retention_epoch,owner_erasure_generation,consent_erasure_epoch"
                    if baseline == 56
                    else ""
                )
                + " FROM pii.llm_trace_invocations WHERE trace_id='before-clear'"
            )
            valid = await (
                await cx.execute(
                    "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                    "SELECT 'after-clear',attempt,event,occurred_at FROM pii.llm_trace_events "
                    "WHERE id=%s RETURNING id",
                    (event["id"],),
                )
            ).fetchone()
            await cx.execute("INSERT INTO pii.llm_trace_payloads VALUES(%s,%s)", (valid["id"], raw))
        await migrate_database(db, migrations_directory=Path("migrations"))
        await migrate_database(db, migrations_directory=Path("migrations"))
        async with db.transaction() as cx:
            functions = await (
                await cx.execute(
                    "SELECT p.proconfig FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                    "WHERE n.nspname='pii' AND p.proname=ANY(%s)",
                    (
                        [
                            "purge_expired_evidence",
                            "purge_llm_trace_payloads",
                            "invalidate_llm_trace_private_copies",
                            "invalidate_llm_trace_restore",
                            "erase_llm_trace_owner",
                        ],
                    ),
                )
            ).fetchall()
            assert len(functions) == 5
            assert all(f["proconfig"] == ["search_path=pg_catalog, pii"] for f in functions)
            states = await (
                await cx.execute(
                    "SELECT trace_id,legacy_retention_denied,pii.llm_trace_live(trace_id) AS live "
                    "FROM pii.llm_trace_invocations ORDER BY trace_id"
                )
            ).fetchall()
            assert states == [
                {"trace_id": "after-clear", "legacy_retention_denied": False, "live": True},
                {
                    "trace_id": "before-clear",
                    "legacy_retention_denied": baseline == 54,
                    "live": baseline == 56,
                },
            ]
            retained = await (
                await cx.execute(
                    "SELECT body FROM pii.llm_trace_payloads WHERE event_id=%s", (event["id"],)
                )
            ).fetchone()
            assert bytes(retained["body"]) == raw
        if baseline == 54:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(
                        "UPDATE pii.llm_trace_invocations SET legacy_retention_denied=false"
                    )
            async with db.transaction() as cx:
                await cx.execute("SELECT pii.purge_llm_trace_payloads('synthetic-owner')")
                remaining = await (
                    await cx.execute("SELECT event_id,body FROM pii.llm_trace_payloads")
                ).fetchall()
                assert len(remaining) == 1
                assert (
                    remaining[0]["event_id"] == valid["id"] and bytes(remaining[0]["body"]) == raw
                )

    run(exercise())
