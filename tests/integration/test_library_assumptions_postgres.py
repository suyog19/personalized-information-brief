"""Assumption Watch storage on PostgreSQL: owner scope, watch cap, one check per brief.

Real storage through the application role; a deterministic stand-in embedder."""

import asyncio
import os
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.library import PostgresLibrary
from pib.adapters.postgres.library_assumptions import PostgresAssumptions
from pib.application.library import LibraryIngestion, LibraryService
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.library.models import LibraryLimit
from tests.integration.test_library_ingestion_postgres import HashEmbedder, Telemetry

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
OWNER = Principal(user_id="synthetic-watch-owner", tenant_id="synthetic-tenant")
OTHER = Principal(user_id="synthetic-watch-other", tenant_id="synthetic-tenant")
TRK = "trk_" + "1" * 32
BRF = "brf_" + "2" * 32
SETTINGS = {"search_cadence": "WEEKLY", "compare_cadence": "IMMEDIATE", "watch_until": None}


def extraction(document_id, outcome="EXTRACTED"):
    return {
        "extraction_id": "asx_" + uuid4().hex, "document_id": document_id, "version": 1,
        "outcome": outcome, "failure_code": None if outcome != "FAILED" else "ANSWER_INVALID",
        "extractor_version": "x", "model_provider": "openai", "model_id": "m",
        "passages_read": 1, "passages_total": 1, "rejected": 0, "model_calls": 1,
        "cost_status": "KNOWN", "cost_usd": 0.001,
    }  # fmt: skip


def item(statement):
    return {"assumption_id": "asm_" + uuid4().hex, "chunk_no": 0, "kind": "ASSUMPTION",
            "statement": statement, "quote": "tariff stays at ten percent",
            "locator": {}, "queries": [{"text": "EU tariff changes", "flags": []}]}  # fmt: skip


def check(verdict):
    return {"check_id": "asc_" + uuid4().hex, "verdict": verdict, "failure_code": None,
            "finding_ref": "fnd_1", "finding_quote": "q", "statement_quote": "s",
            "explanation": "e", "check_version": "c", "model_provider": "openai",
            "model_id": "m", "model_calls": 1, "cost_status": "KNOWN",
            "cost_usd": 0.001}  # fmt: skip


def test_assumptions_are_owner_scoped_capped_checked_once_and_vanish_with_the_document():
    async def scenario():
        assert DSN
        name = "pii_library_watch_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                app = Database(make_conninfo(dsn, user="pii_app"))
                repository, store = PostgresLibrary(app), PostgresAssumptions(app)
                embedder, telemetry = HashEmbedder(), Telemetry()
                service = LibraryService(repository, embedder=embedder, telemetry=telemetry)
                ingestion = LibraryIngestion(repository, embedder, telemetry)
                plan = await service.upload(
                    OWNER, "plan.txt", b"The plan assumes the EU tariff stays at ten percent."
                )
                while await ingestion.sweep():
                    pass
                source = await store.source(OWNER, plan["id"])
                assert source and source["filename"] == "plan.txt" and len(source["chunks"]) == 1
                assert await store.source(OTHER, plan["id"]) is None

                first, second = item("Tariff stays at 10%"), item("Demand grows")
                await store.save_extraction(OWNER, extraction(plan["id"]), [first, second])
                assert await store.assumptions(OTHER) == []
                assert await store.set_status(OWNER, second["assumption_id"], "DISMISSED")
                identity = OWNER.model_dump(mode="json")
                assert await store.watch(
                    OWNER,
                    first["assumption_id"],
                    ["EU tariff changes"],
                    TRK,
                    identity,
                    10,
                    SETTINGS,
                )
                # A new extraction replaces only proposed items and never repeats kept ones.
                await store.save_extraction(
                    OWNER, extraction(plan["id"]), [item("tariff stays at 10%"), item("New")]
                )
                rows = {r["statement"]: r["status"] for r in await store.assumptions(OWNER)}
                assert rows == {"Tariff stays at 10%": "WATCHED", "Demand grows": "DISMISSED",
                                "New": "PROPOSED"}  # fmt: skip
                await store.save_extraction(OWNER, extraction(plan["id"], "FAILED"), [])
                assert len(await store.assumptions(OWNER)) == 3
                new = next(r for r in await store.assumptions(OWNER) if r["statement"] == "New")
                with pytest.raises(LibraryLimit):
                    await store.watch(
                        OWNER, new["assumption_id"], ["x y"], TRK, identity, 1, SETTINGS
                    )

                (watched,) = await store.watched(10)
                assert watched["principal"] == identity and watched["tracking_id"] == TRK
                tenant, owner = watched["tenant_scope"], watched["owner_scope"]
                assert owner == owner_scope(OWNER)
                assert await store.save_check(tenant, owner, first["assumption_id"], BRF,
                                              check("CHANGES"))  # fmt: skip
                assert not await store.save_check(tenant, owner, first["assumption_id"], BRF,
                                                  check("SUPPORTS"))  # fmt: skip
                assert await store.checked_briefs(tenant, owner, first["assumption_id"]) == {BRF}
                (seen,) = await store.checks_for_brief(OWNER, TRK, BRF)
                assert seen["verdict"] == "CHANGES"
                assert await store.checks_for_brief(OTHER, TRK, BRF) == []
                assert (await store.freshness(OWNER))[plan["id"]] == {
                    "watched": 1, "challenged": 1, "proposed": 1}  # fmt: skip
                latest = next(r for r in await store.assumptions(OWNER, watched_only=True))
                assert latest["check_verdict"] == "CHANGES" and latest["checks"] == 1

                # Pause, resume and owner-wide pause decide what the sweep sees.
                asm = first["assumption_id"]
                assert await store.update_settings(OWNER, asm, {"paused": True})
                assert await store.watched(10) == []
                assert await store.update_settings(
                    OWNER, asm, {"paused": False, "compare_cadence": "WEEKLY"}
                )
                (due,) = await store.watched(10)
                assert due["resume_pending"] and due["compare_cadence"] == "WEEKLY"
                await store.mark_compared(tenant, owner, asm, compared=True, briefs_after=None)
                (due,) = await store.watched(10)
                assert due["resume_pending"] and due["last_compared_at"] is not None
                await store.mark_compared(
                    tenant, owner, asm, compared=False, briefs_after=due["last_compared_at"]
                )
                (due,) = await store.watched(10)
                assert not due["resume_pending"] and due["briefs_after"]
                await store.set_preferences(OWNER, {"paused_all": True})
                assert await store.watched(10) == []
                assert (await store.preferences(OTHER))["paused_all"] is False
                await store.set_preferences(OWNER, {"paused_all": False})
                (due,) = await store.watched(10)
                assert due["resume_pending"]
                assert not await store.update_settings(
                    OWNER, new["assumption_id"], {"paused": True}
                )

                # Comparisons stop at the monthly cap; the Admin change is versioned.
                cap = await store.comparison_limit()
                assert cap["max_usd_month"] == 1 and cap["version"] == 1
                assert await store.admit_comparison("asc_" + uuid4().hex, Decimal("0.6")) is None
                assert (
                    await store.admit_comparison("asc_" + uuid4().hex, Decimal("0.6"))
                    == "WATCH_MONTHLY_LIMIT"
                )
                assert await store.set_comparison_limit(OWNER, Decimal("2"), 1)
                assert not await store.set_comparison_limit(OWNER, Decimal("3"), 1)
                assert await store.admit_comparison("asc_" + uuid4().hex, Decimal("0.6")) is None
                cap = await store.comparison_limit()
                assert cap["used_usd_month"] == Decimal("1.2") and len(cap["history"]) == 1

                assert await store.unwatch(OWNER, first["assumption_id"])
                assert await store.watched(10) == []
                # The extraction and check reserve under the Library answer limit.
                assert await repository.admit_answer("asx_" + uuid4().hex, 1, Decimal("0.01"))
                assert await repository.admit_answer("asc_" + uuid4().hex, 1, Decimal("0.01"))

                # The owner's own statements: optional quote, kept across extractions.
                def mine(statement, quote=None):
                    return {"assumption_id": "asm_" + uuid4().hex, "document_id": plan["id"],
                            "version": 1, "chunk_no": 0 if quote else None, "kind": "CLAIM",
                            "statement": statement, "quote": quote,
                            "locator": {} if quote else None,
                            "queries": [{"text": "EU diesel prices", "flags": []}]}  # fmt: skip

                assert await store.add_own(OWNER, mine("Diesel stays cheap"), 30) == "ADDED"
                assert await store.add_own(OWNER, mine("diesel stays CHEAP"), 30) == "DUPLICATE"
                assert await store.add_own(OWNER, mine("Quoted", "ten percent"), 30) == "ADDED"
                assert await store.add_own(OWNER, mine("Third"), 2) == "LIMIT"
                await store.save_extraction(OWNER, extraction(plan["id"]), [item("Fresh")])
                origins = {r["statement"]: r["origin"] for r in await store.assumptions(OWNER)}
                assert origins["Diesel stays cheap"] == "OWNER" and origins["Fresh"] == "EXTRACTED"
                assert "New" not in origins  # the extraction replaced only its own proposals
                bad = {**mine("Broken", "ten percent"), "chunk_no": None}
                with pytest.raises(PortError):  # the origin CHECK refuses it
                    await store.add_own(OWNER, bad, 30)

                await service.delete(OWNER, plan["id"])
                assert await store.assumptions(OWNER) == []
                async with Database(dsn).transaction() as cx:
                    left = await (
                        await cx.execute("SELECT count(*) AS n FROM pii.library_assumption_checks")
                    ).fetchone()
                assert left and left["n"] == 0
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
