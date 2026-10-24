"""Fresh and pre-epic upgrades on newly created, explicitly isolated databases."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.application.capabilities import FLAGS, CapabilityPatch
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from pib.persistence.research_execution import SourcePermit
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import program

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Explicit isolated PostgreSQL required")
ADMIN = Principal(user_id="synthetic-migration-admin", roles=("ADMIN",))
ORIGINAL_FLAGS = (
    "allow_fetch_all_public",
    "allow_inspect_all_public",
    "allow_store_all_public",
    "enable_brief_composition",
    "enable_recurring_monitoring",
)


@pytest.mark.parametrize("upgrade", [False, True], ids=["fresh", "pre-epic-upgrade"])
def test_fresh_and_pre_epic_upgrade_preserve_funding_and_source_policy(
    tmp_path, monkeypatch, upgrade
):
    async def scenario():
        values = conninfo_to_dict(DSN)
        assert values.get("host") == "127.0.0.1" and values.get("port") == "55417"
        assert values.get("user") == "pib_test", "Task-owned cluster only"
        name = "pib_epic117_migration_tests_" + uuid4().hex
        # Preserve each fixture database rather than erase historical test attempts.
        with psycopg.connect(DSN, autocommit=True) as cx:
            cx.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        isolated_dsn = make_conninfo(DSN, dbname=name)
        db = Database(isolated_dsn)
        original = program().model_dump(mode="json")
        first = tmp_path / "pre-epic"
        first.mkdir()
        epic = tmp_path / "epic-first-three"
        epic.mkdir()
        for migration in Path("migrations").glob("*.sql"):
            number = int(migration.name.split("_", 1)[0])
            if number <= 44:
                (first / migration.name).write_bytes(migration.read_bytes())
            if number <= 47:
                (epic / migration.name).write_bytes(migration.read_bytes())
        if upgrade:
            await db.migrate_all(first)
            from tests.integration import test_research_storage as storage

            migrate_all = Database.migrate_all
            with monkeypatch.context() as patch:
                patch.setattr(storage, "DSN", isolated_dsn)
                patch.setattr(Database, "migrate_all", lambda self, _: migrate_all(self, first))
                seeded = await storage.setup()
            _, principal, _, _, _, admission, repository, observation, _ = seeded
            await repository.admit(principal, admission)
            await repository.store_observation(principal, admission.run_ref, observation)
            permit = SourcePermit(
                observation_ref=observation.observation_ref,
                rights_ref="synthetic-historical-source-rights",
                expires_at=program().expires_at,
                display_excerpt=True,
                offset=0,
                source_type="text/plain",
                truncated=False,
                source_lineage=(str(observation.source_url),),
                lineage_rights_refs=("synthetic-historical-source-rights",),
            ).model_dump(mode="json")
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.research_programs(program_ref,fingerprint,body) "
                    "VALUES(%s,%s,%s)",
                    (original["program_ref"], fingerprint(original), Jsonb(original)),
                )
                await cx.execute(
                    "INSERT INTO pii.research_source_permits VALUES(%s,%s,%s,%s)",
                    (
                        owner_scope(principal),
                        admission.run_ref,
                        observation.observation_ref,
                        Jsonb(permit),
                    ),
                )
        await migrate_database(db, migrations_directory=epic)
        async with db.transaction() as cx:
            row = await (await cx.execute("SELECT * FROM pii.admin_capabilities")).fetchone()
            assert row["version"] == 0 and all(not row[f] for f in ORIGINAL_FLAGS)
            versions = await (
                await cx.execute(
                    "SELECT version FROM pii.schema_migrations WHERE version BETWEEN 45 AND 47 "
                    "ORDER BY version"
                )
            ).fetchall()
            assert [v["version"] for v in versions] == [45, 46, 47]
            if upgrade:
                retained = await (
                    await cx.execute(
                        "SELECT body,fingerprint FROM pii.research_programs WHERE program_ref=%s",
                        (original["program_ref"],),
                    )
                ).fetchone()
                assert retained == {"body": original, "fingerprint": fingerprint(original)}
                source = await (
                    await cx.execute(
                        "SELECT body FROM pii.research_observations "
                        "WHERE owner_scope=%s AND run_ref=%s",
                        (owner_scope(principal), admission.run_ref),
                    )
                ).fetchone()
                rights = await (
                    await cx.execute(
                        "SELECT body FROM pii.research_source_permits "
                        "WHERE owner_scope=%s AND run_ref=%s",
                        (owner_scope(principal), admission.run_ref),
                    )
                ).fetchone()
                assert source["body"] == observation.model_dump(mode="json")
                assert rights["body"] == permit
        # Also permit this regression to remain useful after later additive migrations.
        await migrate_database(db, migrations_directory=Path("migrations"))
        controls = PostgresCapabilities(Database(make_conninfo(isolated_dsn, user="pii_app")))
        initial = await controls.current()
        assert all(not getattr(initial, flag) for flag in FLAGS)
        saved = await controls.update(
            ADMIN,
            CapabilityPatch(
                expected_version=initial.version,
                enable_recurring_monitoring=True,
                enable_world_knowledge=True,
                enable_attention_intelligence=True,
                enable_personalized_research=True,
                enable_feedback_adaptation=True,
            ),
        )
        assert await PostgresCapabilities(Database(isolated_dsn)).current() == saved
        # A new Database instance simulates connection/process lifecycle reopening.
        for statement in (
            "DELETE FROM pii.admin_capabilities",
            "TRUNCATE pii.admin_capability_audit",
            "UPDATE pii.admin_capability_audit SET actor='forged'",
        ):
            from pib.core.errors import PortError

            with pytest.raises(PortError):
                async with controls.database.transaction() as cx:
                    await cx.execute(statement)
        await migrate_database(Database(isolated_dsn), migrations_directory=Path("migrations"))
        assert await controls.current() == saved

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
