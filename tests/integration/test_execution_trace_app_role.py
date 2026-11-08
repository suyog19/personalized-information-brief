"""Fresh DEV bootstrap and authenticated serving-role trace witnesses, all synthetic."""

import base64
import hashlib
import os
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.models import ProductError
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    flush_trace,
    invocation_context,
    prepare_trace,
    trace,
)
from tests.integration.test_epic117_initial_migrations import isolated_test_target
from tests.integration.test_execution_trace_followup import tracking
from tests.integration.test_execution_trace_postgres import diagnostic_admin
from tests.integration.test_postgres_runtime import admitted
from tests.integration.test_research_storage import run
from tests.unit.test_guarded_model_accounting import Answer, build

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or not os.environ.get("PIB_TEST_POSTGRES_CONTAINER"),
    reason="explicit owned disposable PostgreSQL required",
)


async def serving_database(*, baseline_directory=None):
    isolated_test_target(DSN)
    name = "pib_trace_app_tests_" + uuid4().hex
    with psycopg.connect(DSN, autocommit=True) as cx:
        cx.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    db = Database(make_conninfo(DSN, dbname=name))
    # Mirror infra/postgres/init.sh default ACLs as this disposable schema owner.
    async with db.transaction() as cx:
        await cx.execute("CREATE SCHEMA pii")
        await cx.execute(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA pii "
            "GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO pii_app"
        )
        await cx.execute(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA pii GRANT USAGE,SELECT ON SEQUENCES TO pii_app"
        )
    await migrate_database(db, migrations_directory=baseline_directory or Path("migrations"))
    app = Database(
        make_conninfo(
            DSN,
            dbname=name,
            user="pii_app",
            password=conninfo_to_dict(DSN)["password"],
        )
    )
    async with app.transaction() as cx:
        identity = await (await cx.execute("SELECT current_user,session_user")).fetchone()
        assert identity == {"current_user": "pii_app", "session_user": "pii_app"}
    owner = Principal(user_id="synthetic-trace:" + uuid4().hex, roles=("ADMIN",))
    repo, _, snapshot = await admitted(db, owner)
    record = await repo.get(owner, snapshot.agent_run_id)
    item = await tracking(db, owner, snapshot.agent_run_id, record.conversation_id)
    async with db.transaction() as cx:
        await cx.execute("INSERT INTO pii.knowledge_restore_gate VALUES(true,'synthetic-epoch')")
        await cx.execute(
            "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) VALUES('',%s)",
            (owner_scope(owner),),
        )
    sink = PostgresExecutionTrace(app)
    sink.restore_check = PostgresRestoreFence(app, "synthetic-epoch").verify
    invocation = Invocation(
        owner,
        snapshot.agent_run_id,
        record.conversation_id,
        "synthetic:trace-operation",
        "synthetic:prompt:v1",
        "synthetic:schema:v1",
        tracking_ref=item.id,
        recorder=ExecutionTraceService(sink),
        defer_io=True,
        attempt=1,
    )
    if baseline_directory:
        # Original bytes from an existing v58 installation must survive v59.
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.llm_trace_invocations(trace_id,owner_scope,principal,"
                "runtime_run_ref,conversation_id,operation_ref,prompt_version,schema_version,"
                "generation,restore_epoch) VALUES('pre-upgrade',%s,%s,%s,%s,'old','v1','v1',"
                "0,'synthetic-epoch')",
                (
                    owner_scope(owner),
                    Jsonb(owner.model_dump(mode="json")),
                    invocation.run_id,
                    invocation.conversation_id,
                ),
            )
            row = await (
                await cx.execute(
                    "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                    'VALUES(\'pre-upgrade\',1,\'{"event":"RESPONSE",'
                    '"version":"llm-execution-trace:v0.2","capture_status":"COMPLETE"}\','
                    "clock_timestamp()) RETURNING id"
                )
            ).fetchone()
            await cx.execute(
                "INSERT INTO pii.llm_trace_payloads VALUES(%s,%s)",
                (row["id"], b"pre-upgrade original\x00"),
            )
        await migrate_database(db, migrations_directory=Path("migrations"))
        assert base64.b64decode(
            (await sink.artifact(diagnostic_admin(owner), row["id"]))["base64"]
        ) == (b"pre-upgrade original\x00")
    return db, app, sink, invocation


async def capture(sink, invocation):
    # Malformed/non-UTF-8 model response bytes are still exact diagnostic originals.
    originals = (b'{ "synthetic": "request", "schema": {} }\n', b"\xffinvalid response\x00\n")
    with invocation_context(invocation):
        await prepare_trace()
        for kind, original in zip(("REQUEST", "RESPONSE"), originals, strict=True):
            await trace(kind, artifact=original, provider="synthetic", model="not-dispatched")
        await flush_trace()
    assert invocation.recorder.capture_failures == 0
    listing = await sink.index(invocation.principal, {"run": invocation.run_id})
    rows = [row for row in listing["items"] if row["trace_id"] == invocation.trace_id]
    assert len(rows) == 2
    for row, original in zip(rows, originals, strict=True):
        artifact = await sink.artifact(diagnostic_admin(invocation.principal), row["id"])
        assert artifact["capture_status"] == "COMPLETE"
        assert base64.b64decode(artifact["base64"]) == original
        assert artifact["sha256"] == hashlib.sha256(original).hexdigest()
        assert artifact["byte_length"] == len(original)
    return rows


@pytest.mark.parametrize("upgrade", [False, True], ids=["fresh", "upgrade-58"])
def test_dev_serving_login_persists_and_downloads_exact_originals(tmp_path, upgrade):
    async def exercise():
        baseline = None
        if upgrade:
            baseline = tmp_path / "baseline-58"
            baseline.mkdir()
            for path in Path("migrations").glob("*.sql"):
                if int(path.name.split("_", 1)[0]) <= 58:
                    (baseline / path.name).write_bytes(path.read_bytes())
        db, _, sink, invocation = await serving_database(baseline_directory=baseline)
        # Repeated bootstrap must not undo the helper ACL or trace restrictions.
        await migrate_database(db, migrations_directory=Path("migrations"))
        await capture(sink, invocation)

    run(exercise())


def test_serving_role_permissions_stay_narrow_and_helper_is_not_public():
    async def exercise():
        db, app, _, _ = await serving_database()
        denied = (
            "SELECT 1 FROM pii.knowledge_restore_gate FOR SHARE",
            "UPDATE pii.knowledge_restore_gate SET epoch=epoch",
            "UPDATE pii.knowledge_restore_gate SET singleton=singleton",
            "INSERT INTO pii.knowledge_restore_gate VALUES(true,'forbidden')",
            "DELETE FROM pii.knowledge_restore_gate",
            "UPDATE pii.llm_trace_payloads SET body=body",
            "DELETE FROM pii.llm_trace_payloads",
            "TRUNCATE pii.llm_trace_payloads",
            "UPDATE pii.llm_trace_events SET event=event",
            "DELETE FROM pii.llm_trace_invocations",
            "UPDATE pii.llm_trace_erasure SET epoch=0",
            "SET ROLE pii_evidence_lifecycle",
            "ALTER FUNCTION pii.lock_llm_trace_restore() RENAME TO forbidden",
            "CREATE OR REPLACE FUNCTION pii.lock_llm_trace_restore() RETURNS void "
            "LANGUAGE plpgsql AS $$BEGIN RETURN; END$$",
        )
        async with await psycopg.AsyncConnection.connect(app.dsn, autocommit=True) as cx:
            for statement in denied:
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    await cx.execute(statement)
        async with db.transaction() as cx:
            role = await (
                await cx.execute(
                    "SELECT rolsuper,rolcreatedb,rolcreaterole,rolbypassrls FROM pg_roles "
                    "WHERE rolname='pii_app'"
                )
            ).fetchone()
            assert not any(role.values())
            helper = await (
                await cx.execute(
                    "SELECT r.rolname,r.rolcanlogin,p.prosecdef,p.proconfig FROM pg_proc p "
                    "JOIN pg_roles r ON r.oid=p.proowner "
                    "WHERE p.oid='pii.lock_llm_trace_restore()'::regprocedure"
                )
            ).fetchone()
            assert helper == {
                "rolname": "pii_evidence_lifecycle",
                "rolcanlogin": False,
                "prosecdef": True,
                "proconfig": ["search_path=pg_catalog, pii"],
            }
            privileges = await (
                await cx.execute(
                    "SELECT has_column_privilege('pii_evidence_lifecycle',"
                    "'pii.knowledge_restore_gate','singleton','UPDATE') AS singleton,"
                    "has_column_privilege('pii_evidence_lifecycle',"
                    "'pii.knowledge_restore_gate','epoch','UPDATE') AS epoch"
                )
            ).fetchone()
            assert privileges == {"singleton": True, "epoch": False}
            stranger = "trace_untrusted_" + uuid4().hex
            await cx.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(stranger)))
            await cx.execute(
                sql.SQL("GRANT USAGE ON SCHEMA pii TO {}").format(sql.Identifier(stranger))
            )
        async with await psycopg.AsyncConnection.connect(db.dsn, autocommit=True) as cx:
            await cx.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(stranger)))
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                await cx.execute("SELECT pii.lock_llm_trace_restore()")

    run(exercise())


def test_owner_admin_access_and_persisted_capture_switch():
    async def exercise():
        _, app, sink, invocation = await serving_database()
        rows = await capture(sink, invocation)
        for principal in (
            Principal(user_id=invocation.principal.user_id),
            Principal(user_id="foreign", tenant_id="foreign-tenant", roles=("ADMIN",)),
        ):
            with pytest.raises(ProductError, match="NOT_FOUND"):
                await sink.artifact(principal, rows[0]["id"])
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await sink.settings(Principal(user_id="not-admin"))
        current = await sink.settings(invocation.principal)
        saved = await sink.settings(
            invocation.principal, {"enabled": False, "expected_version": current["version"]}
        )
        restarted = PostgresExecutionTrace(Database(app.dsn))
        assert await restarted.settings(invocation.principal) == saved
        off = replace(invocation, trace_id=uuid4().hex, pending=[])
        with invocation_context(off):
            await prepare_trace()
            await trace("REQUEST", artifact=b"not retained while OFF")
            await flush_trace()
        listing = await sink.index(invocation.principal, {"run": invocation.run_id})
        assert listing["items"][-1]["event"]["capture_status"] == "DISABLED"
        assert (await sink.artifact(diagnostic_admin(invocation.principal), rows[0]["id"]))[
            "capture_status"
        ] == "COMPLETE"
        await sink.settings(
            invocation.principal, {"enabled": True, "expected_version": saved["version"]}
        )
        assert (await restarted.settings(invocation.principal))["enabled"]

    run(exercise())


@pytest.mark.parametrize(
    "barrier", ["expiry", "erasure", "restore", "tracking", "consent", "clear"]
)
def test_serving_reads_and_buffered_writes_obey_lifecycle_barriers(barrier, monkeypatch):
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")

    async def exercise():
        db, app, sink, invocation = await serving_database()
        knowledge = PostgresUserKnowledgeRepository(app)
        if barrier == "consent":
            await knowledge.set_controls(invocation.principal, learning=True, personalization=True)
        rows = await capture(sink, invocation)
        # Ordinary revisions are not erasure instructions.
        async with app.transaction() as cx:
            await cx.execute("UPDATE pii.user_knowledge_generations SET generation=generation+1")
        assert (await sink.artifact(diagnostic_admin(invocation.principal), rows[0]["id"]))[
            "capture_status"
        ] == "COMPLETE"
        pending = replace(invocation, trace_id=uuid4().hex, pending=[])
        with invocation_context(pending):
            await prepare_trace()
            await trace("RESPONSE", artifact=b"buffered before lifecycle change")
            if barrier in {"consent", "clear"}:
                # Real cleanup failure must not block the authoritative owner mutation.
                async with db.transaction() as cx:
                    await cx.execute(
                        "REVOKE DELETE ON pii.llm_trace_payloads FROM pii_evidence_lifecycle"
                    )
                if barrier == "consent":
                    await knowledge.set_controls(
                        invocation.principal, learning=False, personalization=False
                    )
                else:
                    await knowledge.clear_all(invocation.principal)
            target = app if barrier in {"erasure", "tracking"} else db
            async with target.transaction() as cx:
                if barrier == "expiry":
                    await cx.execute(
                        "UPDATE pii.llm_trace_invocations SET expires_at=now()-interval '1 second'"
                    )
                    # Same invocation, not a new lifetime, for a delayed flush.
                    pending.trace_id = invocation.trace_id
                    pending.pending = [
                        (replace(item, trace_id=invocation.trace_id), event)
                        for item, event in pending.pending
                    ]
                elif barrier == "erasure":
                    await cx.execute(
                        "SELECT pii.erase_llm_trace_owner(%s)", (owner_scope(invocation.principal),)
                    )
                elif barrier == "restore":
                    await cx.execute(
                        "UPDATE pii.knowledge_restore_gate SET epoch='rotated-by-operator'"
                    )
                elif barrier == "tracking":
                    await cx.execute(
                        "UPDATE pii.tracking SET removed_at=now() WHERE id=%s",
                        (invocation.tracking_ref,),
                    )
            await flush_trace()
        assert invocation.recorder.capture_failures == 0
        listing = await sink.index(invocation.principal, {"run": invocation.run_id})
        flushed = listing["items"][-1]
        assert flushed["trace_id"] == pending.trace_id
        assert flushed["event"]["capture_status"] == "WITHHELD_BY_POLICY"
        async with app.transaction() as cx:
            new_payload = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.llm_trace_payloads WHERE event_id=%s",
                    (flushed["id"],),
                )
            ).fetchone()
            assert new_payload["n"] == 0  # No reinsertion even before the retention sweep.
        for row in rows:
            assert (await sink.artifact(diagnostic_admin(invocation.principal), row["id"]))[
                "capture_status"
            ] == "WITHHELD_BY_POLICY"
        if barrier in {"consent", "clear"}:
            async with db.transaction() as cx:
                await cx.execute("GRANT DELETE ON pii.llm_trace_payloads TO pii_evidence_lifecycle")
        async with app.transaction() as cx:
            await cx.execute(
                "SELECT pii.purge_expired_evidence(%s,%s)",
                (owner_scope(invocation.principal), "synthetic-purge:" + uuid4().hex),
            )
            count = await (
                await cx.execute("SELECT count(*) AS n FROM pii.llm_trace_payloads")
            ).fetchone()
            assert count["n"] == 0

    run(exercise())


def test_helper_retains_row_lock_until_calling_transaction_finishes():
    async def exercise():
        db, app, _, _ = await serving_database()
        async with app.transaction() as cx:
            await cx.execute("SELECT pii.lock_llm_trace_restore()")
            async with await psycopg.AsyncConnection.connect(db.dsn) as operator:
                await operator.execute("SET LOCAL lock_timeout='100ms'")
                with pytest.raises(psycopg.errors.LockNotAvailable):
                    await operator.execute("UPDATE pii.knowledge_restore_gate SET epoch='blocked'")
                await operator.rollback()
        async with db.transaction() as cx:
            await cx.execute("UPDATE pii.knowledge_restore_gate SET epoch='after-lock-release'")

    run(exercise())


def test_denied_database_lock_remains_nonblocking_for_results_replay_and_finance():
    async def exercise():
        db, _, _, invocation = await serving_database()
        baseline, request, _, baseline_ops, baseline_finance = build()
        expected = await baseline.generate(request, Answer)
        gateway, request, provider, operations, finance = build()
        response = provider.generate.return_value

        async def generate(request, output_type):
            await trace("REQUEST", artifact=b"synthetic request")
            await trace("RESPONSE", artifact=b"synthetic response")
            return response

        provider.generate.side_effect = generate
        async with db.transaction() as cx:
            await cx.execute("REVOKE EXECUTE ON FUNCTION pii.lock_llm_trace_restore() FROM pii_app")
        with invocation_context(invocation):
            await prepare_trace()
            actual = await gateway.generate(request, Answer)
            replay = await gateway.generate(request, Answer)
            await flush_trace()
        assert actual == replay == expected
        assert provider.generate.await_count == operations.record.attempt_count == 1
        assert operations.record.model_dump(exclude={"usage"}) == baseline_ops.record.model_dump(
            exclude={"usage"}
        )
        assert finance.reservations == baseline_finance.reservations
        assert finance.settlements == baseline_finance.settlements
        assert invocation.recorder.capture_failures > 0

    run(exercise())
