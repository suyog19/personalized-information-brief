"""Ask My Knowledge answer limit on PostgreSQL through the application role."""

import asyncio
import os
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary
from pib.bootstrap.demo_setup import require_empty
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.library.models import LibraryConflict

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
ADMIN = Principal(user_id="synthetic-limit-admin", tenant_id="synthetic-tenant", roles=("ADMIN",))


def answer_id():
    return "ans_" + uuid4().hex


def test_limit_defaults_concurrency_settlement_and_history():
    async def scenario():
        assert DSN
        name = "pii_library_limit_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                owner_db = Database(dsn)
                await migrate_database(owner_db, migrations_directory=Path("migrations"))
                repository = PostgresLibrary(Database(make_conninfo(dsn, user="pii_app")))

                # The seeded default never blocks a fresh Academic Demo install.
                await require_empty(owner_db)
                fresh = await repository.answer_limit()
                assert fresh["limit"]["max_calls"] == 200
                assert fresh["limit"]["max_usd"] == Decimal(10)
                assert fresh["usage"] == {"calls": 0, "usd": 0, "open": 0, "unknown": 0}

                # Eight answers race for room for three (6 of 6 calls): never more.
                await repository.set_answer_limit(ADMIN, 6, Decimal(10), 1)
                # A changed limit is retained state, never adopted as a fresh demo.
                with pytest.raises(ValueError):
                    await require_empty(owner_db)
                results = await asyncio.gather(
                    *(repository.admit_answer(answer_id(), 2, Decimal("0.18")) for _ in range(8))
                )
                assert sum(results) == 3
                usage = (await repository.answer_limit())["usage"]
                assert usage["calls"] == 6 and usage["open"] == 3

                # Settling frees the unused worst case; unknown keeps it.
                async with owner_db.transaction() as cx:
                    rows = await (
                        await cx.execute(
                            "SELECT answer_id FROM pii.library_answer_admissions ORDER BY 1"
                        )
                    ).fetchall()
                first, second, third = (r["answer_id"] for r in rows)
                await repository.settle_answer(first, known=True, calls=2, usd=Decimal("0.006"))
                await repository.settle_answer(second, known=True, calls=0, usd=Decimal(0))
                await repository.settle_answer(third, known=False, calls=2, usd=Decimal(0))
                # A second settlement never changes a settled row.
                await repository.settle_answer(first, known=True, calls=0, usd=Decimal(0))
                usage = (await repository.answer_limit())["usage"]
                assert usage == {
                    "calls": 4,
                    "usd": Decimal("0.186"),
                    "open": 0,
                    "unknown": 1,
                }
                assert await repository.admit_answer(answer_id(), 2, Decimal("0.18"))
                assert not await repository.admit_answer(answer_id(), 2, Decimal("0.18"))

                # Dollar limit applies independently of calls.
                await repository.set_answer_limit(ADMIN, 100, Decimal("0.5"), 2)
                assert not await repository.admit_answer(answer_id(), 2, Decimal("0.18"))

                # Changes are versioned and recorded; stale versions are refused.
                with pytest.raises(LibraryConflict):
                    await repository.set_answer_limit(ADMIN, 400, Decimal(20), 2)
                await repository.set_answer_limit(ADMIN, 400, Decimal(20), 3)
                shown = await repository.answer_limit()
                assert shown["limit"]["version"] == 4
                assert shown["limit"]["updated_by"] == "synthetic-limit-admin"
                assert [(h["old_max_calls"], h["new_max_calls"]) for h in shown["history"]] == [
                    (100, 400),
                    (6, 100),
                    (200, 6),
                ]

                # The serving role cannot rewrite history or delete admissions.
                app = Database(make_conninfo(dsn, user="pii_app"))
                for statement in (
                    "DELETE FROM pii.library_answer_limit_changes",
                    "UPDATE pii.library_answer_limit_changes SET new_max_calls=0",
                    "DELETE FROM pii.library_answer_admissions",
                ):
                    with pytest.raises(PortError):
                        async with app.transaction() as cx:
                            await cx.execute(statement)
                assert len((await repository.answer_limit())["history"]) == 3
                async with owner_db.transaction() as cx:
                    rights = await (
                        await cx.execute(
                            "SELECT table_name, string_agg(privilege_type::text, ','"
                            " ORDER BY privilege_type::text) AS p"
                            " FROM information_schema.role_table_grants"
                            " WHERE grantee='pii_app'"
                            " AND table_name IN ('library_answer_limit',"
                            " 'library_answer_limit_changes', 'library_answer_admissions')"
                            " GROUP BY 1 ORDER BY 1"
                        )
                    ).fetchall()
                assert {r["table_name"]: r["p"] for r in rights} == {
                    "library_answer_admissions": "INSERT,SELECT,UPDATE",
                    "library_answer_limit": "SELECT,UPDATE",
                    "library_answer_limit_changes": "INSERT,SELECT",
                }
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
