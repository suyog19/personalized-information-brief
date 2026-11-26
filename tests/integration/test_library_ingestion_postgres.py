"""Library upload and ingestion on PostgreSQL through the application role.

Real extraction child process and real storage; a deterministic stand-in embedder
(no model download, no provider call).
"""

import asyncio
import hashlib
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
from pib.library.models import Limits
from tests.library_fixtures import make_docx, make_pdf

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
OWNER = Principal(user_id="synthetic-library-owner", tenant_id="synthetic-tenant")
OTHER = Principal(user_id="synthetic-library-other", tenant_id="synthetic-tenant")


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class HashEmbedder:
    """Deterministic unit vectors from word hashes; stands in for the local model."""

    model, model_revision, dimensions = "synthetic-hash", "v1", 384

    def _vector(self, text):
        values = [0.0] * 384
        for word in text.lower().split():
            values[int(hashlib.sha256(word.encode()).hexdigest(), 16) % 384] += 1.0
        norm = sum(v * v for v in values) ** 0.5 or 1.0
        return [v / norm for v in values]

    def embed_passages(self, texts):
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


async def rows(database, sql, *params):
    async with database.transaction() as cx:
        return await (await cx.execute(sql, params)).fetchall()


def test_upload_ingest_replace_fail_delete_and_collections():
    async def scenario():
        assert DSN
        name = "pii_library_ingestion_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                owner_db = Database(dsn)
                await migrate_database(owner_db, migrations_directory=Path("migrations"))
                app = Database(make_conninfo(dsn, user="pii_app"))
                repository = PostgresLibrary(app)
                limits = Limits(owner_bytes=200_000, owner_documents=5, owner_queued=3)
                service = LibraryService(repository, limits)
                telemetry = Telemetry()
                ingestion = LibraryIngestion(repository, HashEmbedder(), telemetry, lease_seconds=1)

                pricing = make_docx(
                    [
                        ("Heading1", "Pricing"),
                        (None, "Customers churn when the renewal price rises above ten percent."),
                        ("Heading1", "Onboarding"),
                        (None, "The onboarding checklist has seven steps for new accounts."),
                    ]
                )
                first = await service.upload(OWNER, "pricing.docx", pricing)
                assert first["latest"]["status"] == "PENDING"
                assert (await service.overview(OTHER))["documents"] == []
                assert await ingestion.sweep() == 1
                ready = await service.document(OWNER, first["id"])
                assert ready["searchable"] and ready["latest"]["status"] == "READY"
                assert ready["latest"]["passages"] == 2
                stored = await rows(
                    owner_db,
                    "SELECT c.body, c.locator, e.model, e.model_revision FROM pii.library_chunks c "
                    "JOIN pii.library_embeddings e USING (tenant_scope,owner_scope,document_id,"
                    "version,chunk_no) WHERE c.document_id=%s ORDER BY c.chunk_no",
                    first["id"],
                )
                assert stored[0]["body"].startswith("Pricing")
                assert {r["model"] for r in stored} == {"synthetic-hash"}

                # Replacement: the old version keeps answering until the new one is READY.
                minutes = make_pdf([["Board minutes: the board approved a new pricing model."]])
                replaced = await service.replace(OWNER, first["id"], "minutes.pdf", minutes)
                assert replaced["latest"]["version"] == 2 and replaced["searchable"]
                with pytest.raises(ProductError, match="CONFLICT"):
                    await service.replace(OWNER, first["id"], "again.pdf", minutes)
                versions = await rows(
                    owner_db,
                    "SELECT version, ingestion_status FROM pii.library_document_versions "
                    "WHERE document_id=%s ORDER BY version",
                    first["id"],
                )
                assert [(r["version"], r["ingestion_status"]) for r in versions] == [
                    (1, "READY"),
                    (2, "PENDING"),
                ]
                await ingestion.sweep()
                versions = await rows(
                    owner_db,
                    "SELECT version FROM pii.library_document_versions WHERE document_id=%s",
                    first["id"],
                )
                assert [r["version"] for r in versions] == [2]
                chunks = await rows(
                    owner_db,
                    "SELECT body, locator FROM pii.library_chunks WHERE document_id=%s",
                    first["id"],
                )
                assert len(chunks) == 1 and chunks[0]["locator"] == {"page_start": 1, "page_end": 1}

                # An unreadable file fails visibly with a safe code; nothing is indexed.
                broken = await service.upload(OWNER, "broken.pdf", b"%PDF-1.4 truncated")
                await ingestion.sweep()
                failed = await service.document(OWNER, broken["id"])
                assert failed["latest"]["status"] == "FAILED"
                assert failed["latest"]["failure_code"] == "DOCUMENT_UNREADABLE"
                assert not failed["searchable"]

                # A crashed worker's claim expires and is retried; then attempts run out.
                stuck = await service.upload(OWNER, "notes.txt", b"Plain notes about renewals.")
                for _ in range(3):
                    claim = await repository.claim(lease_seconds=1, max_attempts=3)
                    assert claim is not None and claim.document_id == stuck["id"]
                    await asyncio.sleep(1.1)  # the worker "crashes" holding the claim
                assert await repository.claim(lease_seconds=1, max_attempts=3) is None
                gave_up = await service.document(OWNER, stuck["id"])
                assert gave_up["latest"]["failure_code"] == "PROCESSING_ATTEMPTS"

                # Deleted while processing: the late result is discarded, not resurrected.
                late = await service.upload(OWNER, "late.txt", b"Words that arrive after deletion.")
                claim = await repository.claim(lease_seconds=60, max_attempts=3)
                assert claim is not None and claim.document_id == late["id"]
                await service.delete(OWNER, late["id"])
                assert await ingestion.process(claim) == "SUPERSEDED"
                assert (
                    await rows(
                        owner_db,
                        "SELECT 1 FROM pii.library_chunks WHERE document_id=%s",
                        late["id"],
                    )
                    == []
                )

                # Collections group documents; deleting a collection keeps its documents.
                group = await service.create_collection(OWNER, {"name": "Board"})
                with pytest.raises(ProductError, match="CONFLICT"):
                    await service.create_collection(OWNER, {"name": " board "})
                member = await service.set_member(OWNER, group["id"], first["id"], True)
                assert member["collections"] == [group["id"]]
                with pytest.raises(ProductError, match="NOT_FOUND"):
                    await service.set_member(OTHER, group["id"], first["id"], True)
                renamed = await service.rename_collection(
                    OWNER, group["id"], {"name": "Board 2026"}
                )
                assert renamed["name"] == "Board 2026" and renamed["documents"] == 1
                await service.delete_collection(OWNER, group["id"])
                assert (await service.document(OWNER, first["id"]))["collections"] == []

                # Quotas hold under the owner lock; other owners are unaffected.
                with pytest.raises(ProductError, match="LIBRARY_STORAGE_LIMIT"):
                    await service.upload(OWNER, "huge.txt", b"word " * 50_000)
                assert (await service.upload(OTHER, "own.txt", b"Another owner's notes."))["id"]

                # Deleting a document removes bytes, passages and vectors.
                await service.delete(OWNER, first["id"])
                for table in ("library_document_contents", "library_chunks", "library_embeddings"):
                    left = await rows(
                        owner_db,
                        SQL("SELECT 1 FROM pii.{} WHERE document_id=%s").format(Identifier(table)),
                        first["id"],
                    )
                    assert left == [], table
                assert all("Customers" not in repr(e.model_dump()) for e in telemetry.events)
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
