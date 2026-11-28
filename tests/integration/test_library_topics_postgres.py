"""Links between Library documents and things the owner follows, on PostgreSQL.

Real storage through the application role; a deterministic stand-in embedder."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.models import ProductError
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from tests.integration.test_library_ingestion_postgres import HashEmbedder, Telemetry

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
OWNER = Principal(user_id="synthetic-topic-owner", tenant_id="synthetic-tenant")
OTHER = Principal(user_id="synthetic-topic-other", tenant_id="synthetic-tenant")
TRK, GONE = "trk_" + "1" * 32, "trk_" + "2" * 32


def test_links_are_owner_scoped_follow_collections_and_vanish_with_documents():
    async def scenario():
        assert DSN
        name = "pii_library_topic_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                repository = PostgresLibrary(Database(make_conninfo(dsn, user="pii_app")))
                embedder, telemetry = HashEmbedder(), Telemetry()
                service = LibraryService(
                    repository, embedder=embedder, telemetry=telemetry, min_meaning_similarity=0.3
                )
                ingestion = LibraryIngestion(repository, embedder, telemetry)
                # Two live followed items of the owner, one removed.
                async with Database(dsn).transaction() as cx:
                    for identity, removed in ((TRK, False), (GONE, True)):
                        await cx.execute(
                            "INSERT INTO pii.tracking(id, owner_scope, record, removed_at) "
                            "VALUES (%s, %s, %s, CASE WHEN %s THEN now() END)",
                            (identity, owner_scope(OWNER), Jsonb({}), removed),
                        )
                plan = await service.upload(
                    OWNER, "plan.txt", b"The plan assumes the EU tariff stays at ten percent."
                )
                memo = await service.upload(OWNER, "memo.txt", b"Office plants need water.")
                theirs = await service.upload(OTHER, "theirs.txt", b"EU tariff notes.")
                while await ingestion.sweep():
                    pass
                planning = await service.create_collection(OWNER, {"name": "Planning"})
                await service.set_member(OWNER, planning["id"], memo["id"], True)

                # Another owner's document cannot be linked; nothing changes.
                with pytest.raises(ProductError, match="NOT_FOUND"):
                    await service.set_topic_links(
                        OWNER, TRK, {"document_ids": [theirs["id"]], "collection_ids": []}
                    )
                view = await service.set_topic_links(
                    OWNER,
                    TRK,
                    {"document_ids": [plan["id"]], "collection_ids": [planning["id"]]},
                )
                assert [d["id"] for d in view["documents"]] == [plan["id"]]
                assert [c["id"] for c in view["collections"]] == [planning["id"]]
                await service.set_topic_links(
                    OWNER, GONE, {"document_ids": [plan["id"]], "collection_ids": []}
                )
                # The other owner sees no links for the same item identifier.
                assert (await service.topic_links(OTHER, TRK))["documents"] == []

                # Linked directly or through the collection; removed items are ignored.
                assert sorted(await repository.topic_document_ids(OWNER, TRK)) == sorted(
                    [plan["id"], memo["id"]]
                )
                linked = {
                    d["id"]: d["linked_tracking_ids"]
                    for d in (await service.overview(OWNER))["documents"]
                }
                assert linked == {plan["id"]: [TRK], memo["id"]: [TRK]}

                related = await service.related(
                    OWNER, TRK, [("fnd_1", "EU tariff stays at ten percent")]
                )
                assert related["linked_documents"] == 2
                assert related["groups"][0]["passages"][0]["document_id"] == plan["id"]

                # Deleting a document or a collection removes its links.
                await service.delete(OWNER, plan["id"])
                await service.delete_collection(OWNER, planning["id"])
                assert await repository.topic_links(OWNER, TRK) == {
                    "documents": [],
                    "collections": [],
                }
                assert await repository.topic_document_ids(OWNER, TRK) == []
                recorded = repr([e.model_dump() for e in telemetry.events])
                assert "tariff" not in recorded
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
