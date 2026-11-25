"""Library HTTP routes and ingestion control flow with fakes; no database, no model."""

import asyncio
from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from pib.api.product_api import ProductAPI
from pib.application.library import LibraryIngestion, LibraryService
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.library import extract_worker as w
from pib.library.models import Claim
from pib.runtime.policy import fail
from tests.library_fixtures import make_docx


class Authority:
    async def authenticate(self, token):
        return Principal(user_id=token)


class FakeRepository:
    def __init__(self):
        self.created = []
        self.rows = {}

    async def usage(self, principal):
        return {"bytes": 0, "documents": len(self.rows), "queued": 0}

    async def linked_topics(self, principal):
        return {}

    async def create(self, principal, document_id, title, upload, limits, collection_id=None):
        self.created.append((principal.user_id, title, upload.original_filename, upload.media_type))
        now = datetime(2026, 11, 20, tzinfo=UTC)
        self.rows[(principal.user_id, document_id)] = {
            "document_id": document_id,
            "title": title,
            "current_version": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
            "original_filename": upload.original_filename,
            "media_type": upload.media_type,
            "byte_size": len(upload.content),
            "ingestion_status": "PENDING",
            "failure_code": None,
            "page_count": None,
            "chunk_count": None,
            "version_created_at": now,
            "processed_at": None,
            "collections": [],
        }

    async def document(self, principal, document_id):
        return self.rows.get((principal.user_id, document_id))

    async def list_documents(self, principal):
        return [r for (owner, _), r in self.rows.items() if owner == principal.user_id]

    async def collections(self, principal):
        return []

    async def delete(self, principal, document_id):
        return self.rows.pop((principal.user_id, document_id), None) is not None


def client(api):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url="http://test")


def test_upload_list_read_delete_and_owner_isolation():
    async def exercise():
        repository = FakeRepository()
        api = ProductAPI(None, Authority(), library=LibraryService(repository))
        owner = {"Authorization": "Bearer owner"}
        async with client(api) as http:
            assert (await http.get("/api/v1/library")).status_code == 401
            caps = await http.get("/api/v1/capabilities", headers=owner)
            assert caps.json()["library"] is True
            body = make_docx([(None, "Customers churn when renewal prices rise.")])
            response = await http.post(
                "/api/v1/library/documents",
                headers={
                    **owner,
                    "X-PIB-Filename": quote("Q3 plan – final.docx"),
                    "Content-Type": "application/octet-stream",
                },
                content=body,
            )
            assert response.status_code == 202, response.text
            view = response.json()
            assert view["title"] == "Q3 plan – final"
            assert view["latest"]["status"] == "PENDING" and view["searchable"] is False
            assert repository.created == [
                ("owner", "Q3 plan – final", "Q3 plan – final.docx", w.DOCX)
            ]
            listing = (await http.get("/api/v1/library", headers=owner)).json()
            assert [d["id"] for d in listing["documents"]] == [view["id"]]
            assert listing["usage"]["file_byte_limit"] == 25 * 1024 * 1024
            other = {"Authorization": "Bearer someone-else"}
            assert (
                await http.get(f"/api/v1/library/documents/{view['id']}", headers=other)
            ).status_code == 404
            assert (
                await http.delete(f"/api/v1/library/documents/{view['id']}", headers=other)
            ).status_code == 404
            deleted = await http.delete(f"/api/v1/library/documents/{view['id']}", headers=owner)
            assert deleted.json() == {"deleted": True, "id": view["id"]}

    asyncio.run(exercise())


def test_upload_errors_are_specific_and_never_store_anything():
    async def exercise():
        repository = FakeRepository()
        api = ProductAPI(None, Authority(), library=LibraryService(repository))
        owner = {"Authorization": "Bearer owner"}
        async with client(api) as http:
            unsupported = await http.post(
                "/api/v1/library/documents",
                headers={**owner, "X-PIB-Filename": "photo.png"},
                content=b"\x89PNG....",
            )
            assert unsupported.status_code == 415
            assert unsupported.json()["error"]["code"] == "LIBRARY_UNSUPPORTED_TYPE"
            too_big = await http.post(
                "/api/v1/library/documents",
                headers={**owner, "X-PIB-Filename": "big.txt"},
                content=b"x" * (25 * 1024 * 1024 + 1),
            )
            assert too_big.status_code == 413
            missing_name = await http.post(
                "/api/v1/library/documents", headers=owner, content=b"hi"
            )
            assert missing_name.status_code == 400
            query = await http.get("/api/v1/library?debug=1", headers=owner)
            assert query.status_code == 400
            unknown = await http.post("/api/v1/library/anything", headers=owner, content=b"{}")
            assert unknown.status_code == 404
        assert repository.created == []

    asyncio.run(exercise())


def test_library_without_its_model_reports_unavailable():
    async def exercise():
        async with client(ProductAPI(None, Authority())) as http:
            owner = {"Authorization": "Bearer owner"}
            response = await http.get("/api/v1/library", headers=owner)
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "LIBRARY_UNAVAILABLE"
            assert "library" not in (await http.get("/api/v1/capabilities", headers=owner)).json()

    asyncio.run(exercise())


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class Embedder:
    model, model_revision, dimensions = "test-model", "test-revision", 384

    def __init__(self, broken=False):
        self.broken = broken

    def embed_passages(self, texts):
        if self.broken:
            raise RuntimeError("model crashed")
        return [[1.0] + [0.0] * 383 for _ in texts]

    def embed_query(self, text):
        return [1.0] + [0.0] * 383


class IngestionRepository:
    def __init__(self, body, kind=w.TEXT, storage_down=False):
        self.claim_value = Claim("t", "o", "doc_" + "a" * 32, 1, kind, datetime.now(UTC), 1)
        self.body, self.storage_down = body.encode(), storage_down
        self.completed, self.failed, self.released = None, None, False

    async def content(self, claim):
        if self.storage_down:
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "postgres_unavailable")
        return self.body

    async def complete(self, claim, **values):
        self.completed = values
        return True

    async def fail(self, claim, code):
        self.failed = code
        return True

    async def release(self, claim):
        self.released = True


def test_ingestion_outcomes_and_telemetry_without_document_text():
    async def exercise():
        telemetry = Telemetry()
        secret = "Confidential acquisition target is Example Corp."
        ok = IngestionRepository((secret + " ") * 3)
        ingestion = LibraryIngestion(ok, Embedder(), telemetry)
        assert await ingestion.process(ok.claim_value) == "READY"
        assert ok.completed["model"] == "test-model" and len(ok.completed["vectors"]) == 1
        assert ok.completed["chunker_version"] == "library-chunk-v0.2"

        empty = IngestionRepository("   ")
        assert (
            await LibraryIngestion(empty, Embedder(), telemetry).process(empty.claim_value)
            == "FAILED"
        )
        assert empty.failed == "DOCUMENT_NO_TEXT"

        crashing = IngestionRepository("Enough words to embed here.")
        assert (
            await LibraryIngestion(crashing, Embedder(broken=True), telemetry).process(
                crashing.claim_value
            )
            == "FAILED"
        )
        assert crashing.failed == "EMBEDDING_FAILED"

        down = IngestionRepository("text", storage_down=True)
        assert (
            await LibraryIngestion(down, Embedder(), telemetry).process(down.claim_value) == "RETRY"
        )
        assert down.failed is None  # the lease expires and a later sweep retries

        recorded = repr([e.model_dump() for e in telemetry.events])
        assert "Confidential" not in recorded and "Example Corp" not in recorded
        assert [e.attributes["outcome"] for e in telemetry.events] == [
            "READY",
            "FAILED",
            "FAILED",
            "RETRY",
        ]

    asyncio.run(exercise())


class ReembedRepository:
    def __init__(self, rows):
        self.rows, self.added = rows, []

    async def claim(self, **_):
        return None

    async def missing_embeddings(self, *, model, model_revision, limit):
        assert (model, model_revision) == ("test-model", "test-revision")
        missing = [r for r in self.rows if r["chunk_no"] not in {k[4] for k in self.added}]
        return missing[:limit]

    async def add_embeddings(self, rows, vectors, *, model, model_revision):
        assert all(len(v) == 384 for v in vectors) and model == "test-model"
        self.added.extend(rows)
        return len(rows)


def test_existing_passages_are_re_embedded_in_batches_after_new_documents():
    async def exercise():
        telemetry = Telemetry()
        rows = [
            {
                "tenant_scope": "t",
                "owner_scope": "o",
                "document_id": "doc_" + "b" * 32,
                "version": 1,
                "chunk_no": n,
                "body": f"Private clause {n} about the acquisition.",
                "locator": {"section": str(n)},
            }
            for n in range(5)
        ]
        repository = ReembedRepository(rows)
        ingestion = LibraryIngestion(repository, Embedder(), telemetry)
        assert await ingestion.reembed(batch=2) == 2
        assert await ingestion.sweep() == 3  # nothing to claim, so the rest in one batch
        assert await ingestion.reembed(batch=2) == 0
        assert [k[4] for k in repository.added] == [0, 1, 2, 3, 4]
        recorded = repr([e.model_dump() for e in telemetry.events])
        assert "acquisition" not in recorded and "Private" not in recorded
        assert {e.name for e in telemetry.events} == {"library.reembedding"}

    asyncio.run(exercise())
