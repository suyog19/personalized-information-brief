"""Docker DEV grant sequence and real pii_app login; isolated PostgreSQL only."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.models import ProductError
from pib.application.provider_administration import ProviderControlUpdate
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from tests.integration.test_postgres_runtime import admitted, evidence, waiting

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PIB_TEST_POSTGRES_DSN required")
TABLES = (
    "provider_administration",
    "operator_provider_controls",
    "operator_provider_usage",
    "operator_provider_control_audit",
)
ADMIN = Principal(user_id="synthetic-privilege-admin", roles=("ADMIN",))


def run(coro):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coro)


@pytest.fixture
def databases():
    # DEV's initializer uses the same private password for migrator/application.
    # Connect as the real non-owner login, never SET ROLE on a privileged connection.
    assert DSN
    run(migrate_database(Database(DSN), migrations_directory=Path("migrations")))
    return Database(DSN), Database(make_conninfo(DSN, user="pii_app"))


async def assert_grants(app):
    async with app.transaction() as cx:
        assert (await (await cx.execute("SELECT current_user AS name")).fetchone())[
            "name"
        ] == "pii_app"
        for table in TABLES:
            for privilege in (
                "SELECT",
                "INSERT",
                "UPDATE",
                "DELETE",
                "TRUNCATE",
                "REFERENCES",
                "TRIGGER",
                "MAINTAIN",
            ):
                expected = privilege == "SELECT" or (
                    table == "operator_provider_control_audit" and privilege == "INSERT"
                )
                row = await (
                    await cx.execute(
                        "SELECT has_table_privilege(current_user,%s,%s) AS allowed",
                        ("pii." + table, privilege),
                    )
                ).fetchone()
                assert row["allowed"] is expected, (table, privilege)
            columns = await (
                await cx.execute(
                    "SELECT attname,has_column_privilege(current_user,attrelid,attnum,'INSERT') "
                    "AS ins,has_column_privilege(current_user,attrelid,attnum,'UPDATE') AS upd,"
                    "has_column_privilege(current_user,attrelid,attnum,'REFERENCES') AS refs "
                    "FROM pg_attribute WHERE attrelid=%s::regclass "
                    "AND attnum>0 AND NOT attisdropped",
                    ("pii." + table,),
                )
            ).fetchall()
            for column in columns:
                assert column["ins"] is (table == "operator_provider_control_audit")
                assert column["upd"] is (
                    table == "provider_administration" and column["attname"] != "provider"
                )
                assert not column["refs"]
        for column in (
            "provider",
            "enabled",
            "budget_usd",
            "model_id",
            "version",
            "updated_by",
            "updated_at",
        ):
            row = await (
                await cx.execute(
                    "SELECT has_column_privilege(current_user,%s,%s,'UPDATE') AS allowed",
                    ("pii.provider_administration", column),
                )
            ).fetchone()
            assert row["allowed"] is (column != "provider")
        for privilege in ("USAGE", "SELECT", "UPDATE"):
            row = await (
                await cx.execute(
                    "SELECT has_sequence_privilege(current_user,%s,%s) AS allowed",
                    ("pii.operator_provider_control_audit_audit_id_seq", privilege),
                )
            ).fetchone()
            assert row["allowed"] is (privilege == "USAGE")
        row = await (
            await cx.execute(
                "SELECT rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls,"
                "pg_has_role(current_user,'pii_migrator','MEMBER') AS migrator "
                "FROM pg_roles WHERE rolname=current_user"
            )
        ).fetchone()
        assert not any(row.values())
        owners = await (
            await cx.execute(
                "SELECT relname FROM pg_class WHERE relnamespace='pii'::regnamespace AND "
                "relowner=(SELECT oid FROM pg_roles WHERE rolname=current_user)"
            )
        ).fetchall()
        assert owners == []


def test_actual_bootstrap_repairs_table_column_and_public_grants_on_rerun(databases):
    async def scenario():
        migrator, app = databases
        await assert_grants(app)
        async with migrator.transaction() as cx:
            # Simulate grants independent of the broad table grant. Table-only
            # revocation would leave these column/PUBLIC bypasses in place.
            await cx.execute(
                "GRANT UPDATE(provider),INSERT(provider) ON pii.provider_administration TO "
                "pii_app,PUBLIC"
            )
            await cx.execute("GRANT UPDATE(state) ON pii.operator_provider_usage TO pii_app,PUBLIC")
            await cx.execute("GRANT ALL ON pii.operator_provider_controls TO PUBLIC")
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        await assert_grants(app)
        # Repeat at schema 0043; the broad grant must not undo the correction.
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        await assert_grants(app)

    run(scenario())


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO pii.provider_administration(provider) VALUES('exa')",
        "UPDATE pii.provider_administration SET provider=provider WHERE false",
        "DELETE FROM pii.provider_administration WHERE false",
        "TRUNCATE pii.provider_administration",
        "INSERT INTO pii.operator_provider_controls(provider,operation) VALUES('exa','synthetic')",
        "UPDATE pii.operator_provider_controls SET enabled=enabled WHERE false",
        "DELETE FROM pii.operator_provider_controls WHERE false",
        "TRUNCATE pii.operator_provider_controls CASCADE",
        "INSERT INTO pii.operator_provider_usage(operation_ref) VALUES('synthetic')",
        "UPDATE pii.operator_provider_usage SET state=state WHERE false",
        "DELETE FROM pii.operator_provider_usage WHERE false",
        "TRUNCATE pii.operator_provider_usage",
        "UPDATE pii.operator_provider_control_audit SET actor=actor WHERE false",
        "DELETE FROM pii.operator_provider_control_audit WHERE false",
        "TRUNCATE pii.operator_provider_control_audit",
    ],
)
def test_application_login_forbidden_direct_mutation_is_permission_denied(databases, statement):
    async def scenario():
        _, app = databases
        async with await psycopg.AsyncConnection.connect(app.dsn) as cx:
            try:
                with pytest.raises(psycopg.errors.InsufficientPrivilege) as error:
                    await cx.execute(statement)
                assert error.value.sqlstate == "42501"
            finally:
                # Even a failing regression must never commit an unexpected write.
                await cx.rollback()

    run(scenario())


def test_application_admin_update_audit_cas_and_failure_rollback(databases):
    async def scenario():
        migrator, app = databases
        controls = PostgresOperatorProviderControls(app)
        assert len((await controls.list(ADMIN))["items"]) == 12
        with pytest.raises(ProductError):
            await controls.list(Principal(user_id="synthetic-user"))
        before = await controls.current("exa")
        results = await asyncio.gather(
            *(
                controls.update(
                    ADMIN,
                    "exa",
                    ProviderControlUpdate(
                        expected_version=before["version"], enabled=True, budget_usd=value
                    ),
                )
                for value in (0, 5)
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(item, dict) for item in results) == 1
        assert sum(isinstance(item, ProductError) for item in results) == 1
        current = await controls.current("exa")
        async with app.transaction() as cx:
            audit = await (
                await cx.execute(
                    "SELECT actor,next_version FROM pii.operator_provider_control_audit WHERE "
                    "provider='exa' ORDER BY audit_id DESC LIMIT 1"
                )
            ).fetchone()
            assert audit == {"actor": ADMIN.user_id, "next_version": current["version"]}
        # A failed audit insertion must roll back an otherwise permitted UPDATE.
        name = "privilege_test_" + uuid4().hex
        async with migrator.transaction() as cx:
            await cx.execute(
                f"CREATE FUNCTION pii.{name}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN "
                f"RAISE EXCEPTION 'synthetic audit failure'; END $$"
            )
            await cx.execute(
                f"CREATE TRIGGER {name} BEFORE INSERT ON pii.operator_provider_control_audit "
                f"FOR EACH ROW EXECUTE FUNCTION pii.{name}()"
            )
        try:
            with pytest.raises(PortError):
                await controls.update(
                    ADMIN, "exa", ProviderControlUpdate(expected_version=current["version"])
                )
            assert await controls.current("exa") == current
        finally:
            async with migrator.transaction() as cx:
                await cx.execute(f"DROP TRIGGER {name} ON pii.operator_provider_control_audit")
                await cx.execute(f"DROP FUNCTION pii.{name}()")
        await controls.update(
            ADMIN,
            "exa",
            ProviderControlUpdate(
                expected_version=current["version"],
                enabled=before["enabled"],
                budget_usd=before["budget_usd"],
            ),
        )

    run(scenario())


def test_application_runtime_replay_resume_and_prototype_receipts_unchanged(databases):
    async def scenario():
        migrator, app = databases
        async with app.transaction() as cx:
            before = await (
                await cx.execute("SELECT * FROM pii.operator_provider_usage ORDER BY operation_ref")
            ).fetchall()
        principal = Principal(user_id="privilege-runtime:" + uuid4().hex)
        repository, start, snapshot = await admitted(app, principal)
        assert (await repository.get(principal, start.agent_run_id)).snapshot == snapshot
        assert (
            await repository.create(start, "conversation:1", evidence(), {"input": "Hello"})
            == snapshot
        )
        repository, response = await waiting(app, Principal(user_id="resume:" + uuid4().hex))
        resumed = await repository.resume(response, evidence(ref="turn:2"), {"resumed": True})
        assert resumed == await repository.resume(
            response, evidence(ref="turn:2"), {"resumed": True}
        )
        operation = RuntimeOperationRecord(
            agent_run_id=response.agent_run_id,
            operation_ref="synthetic-model-attempt",
            kind=OperationKind.MODEL,
            request_fingerprint="synthetic-request",
            status=OperationStatus.STARTED,
        )
        claimed = await repository.begin_operation(response.principal, operation)
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await repository.begin_operation(response.principal, operation)
        completed = claimed.model_copy(
            update={"status": OperationStatus.SUCCEEDED, "result": {"synthetic": True}}
        )
        await repository.finish_operation(response.principal, completed, {"input_tokens": 10})
        replay = await repository.begin_operation(response.principal, operation)
        assert replay.attempt_count == 1 and replay.usage == {"input_tokens": 10}
        record = await repository.get(response.principal, response.agent_run_id)
        assert record.snapshot.usage.model_calls == 1
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        async with app.transaction() as cx:
            assert (
                await (
                    await cx.execute(
                        "SELECT * FROM pii.operator_provider_usage ORDER BY operation_ref"
                    )
                ).fetchall()
                == before
            )
            # Existing unrelated financial authority restrictions survive too.
            assert not (
                await (
                    await cx.execute(
                        "SELECT "
                        "has_table_privilege(current_user,'pii.research_programs','UPDATE') AS "
                        "allowed"
                    )
                ).fetchone()
            )["allowed"]
            assert (
                await (
                    await cx.execute(
                        "SELECT has_column_privilege(current_user,%s,%s,'UPDATE') AS allowed",
                        ("pii.research_programs", "lock_revision"),
                    )
                ).fetchone()
            )["allowed"]

    run(scenario())
