"""Library search on PostgreSQL through the application role.

Real storage, real full-text and vector queries; a deterministic stand-in embedder
(no model download, no provider call).
"""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.models import ProductError
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from tests.integration.test_library_ingestion_postgres import HashEmbedder, Telemetry
from tests.library_fixtures import make_docx, make_pdf, make_pptx

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
OWNER = Principal(user_id="synthetic-search-owner", tenant_id="synthetic-tenant")
OTHER = Principal(user_id="synthetic-search-other", tenant_id="synthetic-tenant")
ELSEWHERE = Principal(user_id="synthetic-search-owner", tenant_id="synthetic-tenant-2")


async def rows_of(dsn, sql):
    async with Database(dsn).transaction() as cx:
        return [tuple(r.values()) for r in await (await cx.execute(sql)).fetchall()]


def test_search_is_owner_scoped_current_only_filterable_and_cited():
    async def scenario():
        assert DSN
        name = "pii_library_search_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                repository = PostgresLibrary(Database(make_conninfo(dsn, user="pii_app")))
                telemetry = Telemetry()
                embedder = HashEmbedder()
                # Word-hash vectors are far less similar than BGE vectors; scale the floor.
                service = LibraryService(
                    repository, embedder=embedder, telemetry=telemetry, min_meaning_similarity=0.3
                )
                ingestion = LibraryIngestion(repository, embedder, telemetry)

                async def search(principal=OWNER, **body):
                    return await service.search(principal, {"query": "x", **body})

                pricing = await service.upload(
                    OWNER,
                    "pricing.docx",
                    make_docx(
                        [
                            ("Heading1", "Pricing"),
                            (None, "Customers churn when the renewal price rises sharply."),
                            ("Heading1", "Office"),
                            (None, "Plants are watered every Monday by facilities staff."),
                        ]
                    ),
                )
                deck = await service.upload(
                    OWNER,
                    "q3.pptx",
                    make_pptx(
                        [
                            ("Q3 review", ["Revenue grew in Asia"], "Mention ACME-42 rollout"),
                            ("Hiring", ["Hire two engineers next quarter"], None),
                        ]
                    ),
                )
                # The same words in another owner's and another tenant's library.
                await service.upload(OTHER, "theirs.txt", b"Customers churn renewal price.")
                await service.upload(ELSEWHERE, "same.txt", b"Customers churn renewal price.")
                assert await ingestion.sweep(limit=10) == 4

                found = await search(query="customers churn renewal price")
                top = found["results"][0]
                assert top["document_id"] == pricing["id"] and top["title"] == "pricing"
                assert top["matched"] == ["keyword", "meaning"]
                assert top["locator"] == {} and top["text"].startswith("Pricing")
                owners = {r["document_id"] for r in found["results"]}
                assert owners <= {pricing["id"], deck["id"]}
                assert found["searched_documents"] == 2 and found["processing_documents"] == 0

                # Exact codes are found by keyword even when meaning cannot help.
                code = await search(query="ACME-42")
                assert code["results"][0]["document_id"] == deck["id"]
                assert code["results"][0]["locator"]["slide"] == 1
                assert "ACME-42" in code["results"][0]["text"]  # from the speaker notes
                assert code["results"][0]["all_terms"] is True
                # Search syntax characters are plain text, never a query error.
                await search(query='"two engineers" OR -plants & !(x) <-> :*')
                # Only stop words: an empty keyword query, not an error or a match.
                stop = await search(query="the and of")
                assert all("keyword" not in r["matched"] for r in stop["results"])
                assert (await search(query="zebra quantum"))["results"] == []

                # Collections and document lists narrow the search before ranking.
                board = await service.create_collection(OWNER, {"name": "Board"})
                await service.set_member(OWNER, board["id"], deck["id"], True)
                scoped = await search(query="customers churn renewal", collection_id=board["id"])
                assert {r["document_id"] for r in scoped["results"]} <= {deck["id"]}
                assert scoped["searched_documents"] == 1
                listed = await search(query="engineers", document_ids=[pricing["id"]])
                assert listed["results"] == [] and listed["searched_documents"] == 1
                with pytest.raises(ProductError, match="NOT_FOUND"):
                    await search(OTHER, query="churn", collection_id=board["id"])

                # Replacement: the old version answers until the new one is READY.
                await service.replace(
                    OWNER,
                    pricing["id"],
                    "pricing.pdf",
                    make_pdf([["Discounts are approved by the finance director."]]),
                )
                waiting = await search(query="customers churn renewal price")
                assert waiting["results"][0]["document_id"] == pricing["id"]
                assert waiting["results"][0]["version"] == 1
                assert waiting["processing_documents"] == 1
                await ingestion.sweep()
                assert not [
                    r
                    for r in (await search(query="customers churn renewal price"))["results"]
                    if r["document_id"] == pricing["id"]
                ]
                fresh = await search(query="discounts approved finance director")
                assert fresh["results"][0]["version"] == 2
                assert fresh["results"][0]["locator"] == {"page_start": 1, "page_end": 1}

                # Vectors from another model are never compared with this query.
                async with Database(dsn).transaction() as cx:
                    await cx.execute("UPDATE pii.library_embeddings SET model_revision='old'")
                stale = await search(query="discounts approved finance director")
                assert {tuple(r["matched"]) for r in stale["results"]} == {("keyword",)}
                # Documents waiting for this model's vectors count as still processing,
                # and the background sweep re-embeds them a batch at a time.
                assert stale["processing_documents"] >= 1
                while await ingestion.reembed(batch=3):
                    pass
                again = await search(query="discounts approved finance director")
                assert "meaning" in again["results"][0]["matched"]
                assert again["processing_documents"] == 0
                assert (
                    await rows_of(dsn, "SELECT DISTINCT model_revision FROM pii.library_embeddings")
                ) == [("v1",)]
                # Vectors of a known model must have its size.
                async with await psycopg.AsyncConnection.connect(dsn) as direct:
                    with pytest.raises(psycopg.errors.CheckViolation):
                        await direct.execute(
                            "UPDATE pii.library_embeddings SET model='BAAI/bge-base-en-v1.5'"
                        )

                # Deleted documents disappear from search immediately.
                await service.delete(OWNER, deck["id"])
                assert (await search(query="ACME-42"))["results"] == []
                assert (await search(OTHER, query="customers churn"))["searched_documents"] == 1

                recorded = repr([e.model_dump() for e in telemetry.events])
                assert "churn" not in recorded and "ACME" not in recorded
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())


def test_rare_words_and_word_families_rank_and_neighbours_widen_the_writer_context():
    async def scenario():
        assert DSN
        name = "pii_library_ranking_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                await migrate_database(Database(dsn), migrations_directory=Path("migrations"))
                repository = PostgresLibrary(Database(make_conninfo(dsn, user="pii_app")))
                embedder = HashEmbedder()
                service = LibraryService(
                    repository, embedder=embedder, telemetry=Telemetry(), min_meaning_similarity=0.3
                )
                ingestion = LibraryIngestion(repository, embedder, Telemetry())
                filler = (
                    " The personal data of the person concerned must be processed fairly,"
                    " and personal data must be kept accurate and secure at all times."
                )
                sections = [
                    f"{n}. Personal data rules for topic {n}." + filler * 3 for n in range(1, 7)
                ]
                # Section 4 is the only one about employment; its lead-in sits in section 4
                # just before it, split by the chunker into a neighbouring passage.
                sections[3] = (
                    "4. (1) A controller may process personal data for certain uses."
                    + filler * 2
                    + "\n\n(2) For the purposes of employment, an employer may process the"
                    " personal data of its staff to provide benefits." + filler * 2
                )
                await service.upload(OWNER, "law.txt", "\n\n".join(sections).encode())
                await ingestion.sweep()

                found = await service.search(
                    OWNER,
                    {"query": "Can an employer use the personal data of an employee?", "limit": 8},
                )
                top = found["results"][0]
                # "employee" matches "employment" and "employer" by family, and that rare
                # word outweighs "personal" and "data", which occur in every passage.
                assert "employment" in top["text"]
                assert top["keyword_rank"] == 1 and top["locator"]["section"] == "4"

                context = await service.context(OWNER, found["results"], 1)
                (passage,) = context
                assert [p.chunk_no for p in passage["parts"]] == [
                    top["passage"] - 1,
                    top["passage"],
                ]
                assert passage["text"].startswith("4. (1) A controller may process")
                assert "topic 5" not in passage["text"]  # the next section is not added
                assert passage["text"].count(filler.strip()[:40]) == 4

                # Passages are read only within the owner's scope.
                keys = [(top["document_id"], top["version"], top["passage"])]
                assert len(await repository.passages(OWNER, keys)) == 1
                assert await repository.passages(OTHER, keys) == []

                # A section's opening is the first passage of its uninterrupted run.
                opening = [(top["document_id"], top["version"], "4", top["passage"])]
                (first,) = await repository.section_openings(OWNER, opening)
                assert (first["chunk_no"], first["for_passage"]) == (
                    top["passage"] - 1,
                    top["passage"],
                )
                assert first["body"].startswith("4. (1) A controller may process")
                wrong = [(top["document_id"], top["version"], "5", top["passage"])]
                assert await repository.section_openings(OWNER, wrong) == []
                assert await repository.section_openings(OTHER, opening) == []
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
