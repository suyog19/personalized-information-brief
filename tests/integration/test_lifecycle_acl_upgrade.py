"""Reproduce recorded earlier-schema ACL exposure, then verify append-only recovery."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from pib.adapters.postgres.database import Database
from pib.core.errors import PortError

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL admin DSN required")
FUNCTIONS = (
    "purge_expired_evidence",
    "purge_expired_evidence_v32",
    "purge_research_artifacts",
    "purge_research_artifacts_v33",
)


def test_recorded_earlier_schema_acl_is_repaired_by_append_only_upgrade():
    async def exercise():
        # Keep this deliberate vulnerable-schema control isolated from other tests
        # and retain its database, including on failure, for exact diagnosis.
        name = "pii_acl_upgrade_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        args = conninfo_to_dict(DSN)
        args["dbname"] = name
        db = Database(make_conninfo(**args))
        print("Retained isolated ACL upgrade database:", name)
        for path in sorted(Path("migrations").glob("*.sql")):
            if int(path.name.split("_", 1)[0]) < 35:
                await db.migrate(path)
        async with db.transaction() as cx:
            for function in FUNCTIONS:
                await cx.execute(
                    sql.SQL("GRANT EXECUTE ON FUNCTION pii.{}(text,text) TO PUBLIC").format(
                        sql.Identifier(function)
                    )
                )
            before = await (
                await cx.execute(
                    "SELECT has_function_privilege('pg_read_all_data',"
                    "'pii.purge_expired_evidence(text,text)','EXECUTE') AS exposed"
                )
            ).fetchone()
            assert before["exposed"]
            assert await (
                await cx.execute("SELECT 1 FROM pii.schema_migrations WHERE version=33")
            ).fetchone()
        # Already-recorded historic migrations must remain skipped. The new version
        # alone repairs both a real old wrapper and any inherited PUBLIC predecessor ACL.
        await db.migrate_all(Path("migrations"))
        await db.migrate_all(Path("migrations"))
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT p.proname,p.prosecdef,pg_get_userbyid(p.proowner) AS owner,"
                    "p.proconfig,has_function_privilege('pii_app',p.oid,'EXECUTE') AS app,"
                    "has_function_privilege('pg_read_all_data',p.oid,'EXECUTE') AS reader "
                    "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                    "WHERE n.nspname='pii' AND p.proname=ANY(%s)",
                    (list(FUNCTIONS),),
                )
            ).fetchall()
            assert len(rows) == 4
            assert all(not row["app"] and not row["reader"] for row in rows)
            assert all(
                row["prosecdef"] and row["owner"] == "pii_evidence_lifecycle" for row in rows
            )
            assert all(row["proconfig"] == ["search_path=pg_catalog, pii"] for row in rows)
            membership = await (
                await cx.execute(
                    "SELECT pg_has_role('pii_app','pii_evidence_lifecycle','MEMBER') AS member"
                )
            ).fetchone()
            assert not membership["member"]
            assert (
                await (
                    await cx.execute(
                        "SELECT count(*) AS count FROM pii.schema_migrations WHERE version=35"
                    )
                ).fetchone()
            )["count"] == 1
        for function in FUNCTIONS:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute("SET LOCAL ROLE pg_read_all_data")
                    await cx.execute(
                        sql.SQL("SELECT * FROM pii.{}(%s,%s)").format(sql.Identifier(function)),
                        ("synthetic-no-owner:" + name, "denied"),
                    )
        # Ordinary access is denied while the established lifecycle owner can
        # perform real idempotent purge work. No sensitive records are seeded.
        async with db.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            owner = "synthetic-no-owner:" + name
            assert (
                await (
                    await cx.execute(
                        "SELECT pii.purge_expired_evidence(%s,%s) AS purged", (owner, "allowed")
                    )
                ).fetchone()
            )["purged"] == 0
            result = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,%s)", (owner, "allowed-research")
                )
            ).fetchone()
            assert result["purged_count"] == result["pending_count"] == 0

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())
