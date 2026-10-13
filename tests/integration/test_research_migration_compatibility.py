"""Additive migration preserves research evidence behind an older marker16."""

import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from tests.integration import test_research_storage as storage

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")

INTEGRATED_TABLES = (
    "research_programs",
    "research_uat_releases",
    "research_launches",
    "research_events",
    "research_source_permits",
    "research_completions",
    "research_budget_operations",
    "research_workbench_retention_audit",
)


class LegacyDatabase(Database):
    async def migrate_all(self, directory):
        for path in sorted(directory.glob("*.sql")):
            if int(path.name.split("_", 1)[0]) <= 15:
                await self.migrate(path)


async def isolated_database(exercise):
    name = "pii_migration_17_tests_" + uuid4().hex
    async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
        await admin.execute(SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name)))
        try:
            await exercise(make_conninfo(DSN, dbname=name))
        finally:
            await admin.execute(SQL("DROP DATABASE {}").format(Identifier(name)))


async def signature(database):
    async with database.transaction() as cx:
        return await (
            await cx.execute(
                "SELECT c.relname,c.oid FROM pg_class c JOIN pg_namespace n "
                "ON n.oid=c.relnamespace WHERE n.nspname='pii' AND c.relname=ANY(%s) "
                "ORDER BY c.relname",
                (list(INTEGRATED_TABLES),),
            )
        ).fetchall()


def test_historical_marker16_preserves_prior_admissions_observations_and_publications(monkeypatch):
    async def exercise(dsn):
        monkeypatch.setattr(storage, "DSN", dsn)
        monkeypatch.setattr(storage, "Database", LegacyDatabase)
        (
            database,
            principal,
            _,
            _,
            _,
            admission,
            repository,
            observation,
            publication,
        ) = await storage.setup()
        await repository.admit(principal, admission)
        await repository.store_observation(principal, admission.run_ref, observation)
        await repository.publish(principal, admission.run_ref, publication)
        async with database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.schema_migrations(version,applied_at) "
                "VALUES(16,'2026-10-09T00:00:00Z')"
            )
            before = await (
                await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
            ).fetchall()
            run_before = await (await cx.execute("SELECT * FROM pii.research_runs")).fetchall()
            source_before = await (
                await cx.execute("SELECT * FROM pii.research_observations")
            ).fetchall()
            publication_before = await (
                await cx.execute("SELECT * FROM pii.research_publications")
            ).fetchall()
        assert await signature(database) == []
        await database.migrate(Path("migrations/0017_integrated_research_compatibility.sql"))
        assert len(await signature(database)) == len(INTEGRATED_TABLES)
        async with database.transaction() as cx:
            after = await (
                await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
            ).fetchall()
            assert after[:16] == before
            assert after[-1]["version"] == 17
            assert (
                await (await cx.execute("SELECT * FROM pii.research_runs")).fetchall() == run_before
            )
            assert (
                await (await cx.execute("SELECT * FROM pii.research_observations")).fetchall()
                == source_before
            )
            assert (
                await (await cx.execute("SELECT * FROM pii.research_publications")).fetchall()
                == publication_before
            )
            assert (
                await (
                    await cx.execute(
                        "SELECT to_regprocedure('pii.purge_research_artifacts_v15(text,text)') "
                        "AS retained"
                    )
                ).fetchone()
            )["retained"]
        assert await repository.get(principal, admission.run_ref) == publication
        await database.migrate(Path("migrations/0017_integrated_research_compatibility.sql"))

    storage.run(isolated_database(exercise))


def test_current_integrated16_takes_noop17_and_retains_all_relation_identities():
    async def exercise(dsn):
        database = Database(dsn)
        for path in sorted(Path("migrations").glob("*.sql")):
            if int(path.name.split("_", 1)[0]) <= 16:
                await database.migrate(path)
        before = await signature(database)
        assert len(before) == len(INTEGRATED_TABLES)
        await database.migrate(Path("migrations/0017_integrated_research_compatibility.sql"))
        assert await signature(database) == before
        async with database.transaction() as cx:
            rows = await (
                await cx.execute("SELECT version FROM pii.schema_migrations ORDER BY version")
            ).fetchall()
            assert [row["version"] for row in rows] == list(range(1, 18))

    storage.run(isolated_database(exercise))
