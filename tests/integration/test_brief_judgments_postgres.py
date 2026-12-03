"""Brief judgment history through the real application role; no providers."""

import asyncio
import os
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.brief_judgments import PostgresBriefJudgments
from pib.adapters.postgres.database import Database
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
TRACKING = "trk_" + "1" * 32
BRIEF = "brf_" + "2" * 32
OWNER = Principal(user_id="synthetic-owner", tenant_id="synthetic-tenant")
OTHER = Principal(user_id="synthetic-other", tenant_id="synthetic-tenant")


def record(judgment: str) -> dict:
    return {
        "judgment_id": judgment,
        "tracking_id": TRACKING,
        "brief_ref": BRIEF,
        "run_ref": "res_" + "3" * 32,
        "rubric_version": "brief-judge-v0.2-20261122",
        "prompt_version": "brief-judge-prompt-v0.2",
        "model_provider": "anthropic",
        "model_id": "claude-opus-5-5",
        "input_sha256": "a" * 64,
        "reserved_usd": "0.4000",
    }


def test_judgments_are_owner_scoped_single_flight_and_never_deleted_by_the_app() -> None:
    async def scenario() -> None:
        assert DSN
        name = "pii_brief_judgment_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                store = PostgresBriefJudgments(Database(make_conninfo(dsn, user="pii_app")))
                first, second = "bjg_" + "a" * 32, "bjg_" + "b" * 32
                assert await store.admit(OWNER, record(first))
                assert not await store.admit(OWNER, record(second))  # One in flight per brief.
                assert await store.admit(OTHER, record(second))  # Other owners are independent.
                await store.complete(
                    OWNER,
                    first,
                    {
                        "status": "COMPLETED",
                        "assessment": {"summary": "Fixture."},
                        "validation_errors": [],
                        "model_calls": 1,
                        "cost_status": "KNOWN",
                        "cost_usd": Decimal("0.0812"),
                    },
                )
                # A settled check is never rewritten.
                await store.complete(OWNER, first, {"status": "FAILED", "failure_code": "X"})
                rows = await store.list(OWNER, TRACKING, BRIEF)
                assert [r["judgment_id"] for r in rows] == [first]
                assert rows[0]["status"] == "COMPLETED" and rows[0]["cost_usd"] == Decimal("0.0812")
                assert rows[0]["assessment"] == {"summary": "Fixture."}
                assert await store.admit(OWNER, record(second))  # Free again once settled.
                app = Database(make_conninfo(dsn, user="pii_app"))
                with pytest.raises(PortError):  # The wrapper maps the privilege error.
                    async with app.transaction() as cx:
                        await cx.execute("DELETE FROM pii.brief_judgments")
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())


def test_admission_settles_only_abandoned_running_checks() -> None:
    async def scenario() -> None:
        assert DSN
        name = "pii_brief_judgment_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                store = PostgresBriefJudgments(Database(make_conninfo(dsn, user="pii_app")))
                first, second = "bjg_" + "a" * 32, "bjg_" + "b" * 32
                assert await store.admit(OWNER, record(first))
                # A recent RUNNING check may still be live: it keeps blocking.
                assert not await store.admit(OWNER, record(second), abandon_after_seconds=780)
                # Age it past any live check, as a restart mid-check would leave it.
                async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as owner:
                    await owner.execute(
                        "UPDATE pii.brief_judgments SET started_at = now() - interval '1 hour'"
                        " WHERE judgment_id = %s",
                        (first,),
                    )
                assert await store.admit(OTHER, record(second))  # Other owners untouched.
                assert await store.admit(OWNER, record(second), abandon_after_seconds=780)
                rows = {r["judgment_id"]: r for r in await store.list(OWNER, TRACKING, BRIEF)}
                assert rows[first]["status"] == "FAILED"
                assert rows[first]["failure_code"] == "JUDGE_ABANDONED"
                assert (rows[first]["cost_status"], rows[first]["cost_usd"]) == ("UNKNOWN", None)
                assert rows[first]["completed_at"] is not None
                assert rows[second]["status"] == "RUNNING"
                other = await store.list(OTHER, TRACKING, BRIEF)
                assert [r["status"] for r in other] == ["RUNNING"]
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
