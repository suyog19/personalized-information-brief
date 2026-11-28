"""Links between Library documents and things the owner follows, with fakes.

No database, no model or provider: a fake reranker scores passages."""

import asyncio

import pytest

from pib.application.library import (
    MAX_TOPIC_DOCUMENTS,
    RELATED_FINDINGS,
    LibraryService,
)
from pib.application.models import ProductError
from pib.identity.models import Principal

OWNER = Principal(user_id="owner")
TRK = "trk_" + "1" * 32
DOC_A, DOC_B, COL = "doc_" + "a" * 32, "doc_" + "b" * 32, "col_" + "c" * 32


def row(document_id, chunk_no, body, distance=0.4):
    return {
        "document_id": document_id,
        "title": "Plan " + document_id[-1],
        "version": 1,
        "chunk_no": chunk_no,
        "body": body,
        "locator": {"page_start": 7},
        "distance": distance,
        "all_terms": False,
        "coverage": 0.9,
    }


class Repository:
    def __init__(self, linked=(DOC_A,)):
        self.linked, self.searches, self.saved = list(linked), [], None

    async def topic_document_ids(self, principal, tracking_id):
        return self.linked

    async def search(self, principal, **values):
        self.searches.append(values)
        rows = [
            row(DOC_A, 1, "The plan assumes the EU tariff stays at ten percent."),
            row(DOC_A, 2, "Office plants are watered on Mondays."),
        ]
        return {"keyword": rows, "meaning": rows, "searched": 1, "processing": 0}

    async def topic_links(self, principal, tracking_id):
        return {"documents": [DOC_A, DOC_B], "collections": [COL]}

    async def set_topic_links(self, principal, tracking_id, documents, collections):
        self.saved = (documents, collections)
        return DOC_B not in documents  # DOC_B stands for another owner's document

    async def list_documents(self, principal):
        return [{"document_id": DOC_A, "title": "Strategy"}]

    async def collections(self, principal):
        return [{"collection_id": COL, "name": "Planning"}]


class Embedder:
    model, model_revision, dimensions = "test-model", "r", 3

    def embed_query(self, text):
        return [1.0, 0.0, 0.0]


class Reranker:
    model, model_revision = "test-reranker", "r1"

    def score(self, question, passages):
        return [4.0 if "tariff" in p and "tariff" in question else -6.0 for p in passages]


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def service(repository, reranker=True):
    telemetry = Telemetry()
    library = LibraryService(
        repository,
        embedder=Embedder(),
        telemetry=telemetry,
        reranker=Reranker() if reranker else None,
    )
    return library, telemetry


def test_related_keeps_only_clearly_matching_passages_and_reports_no_text():
    async def exercise():
        repository = Repository()
        library, telemetry = service(repository)
        findings = [
            ("fnd_1", "The EU raised the tariff on steel to 25 percent."),
            ("fnd_2", "A new port opened in Rotterdam."),
        ]
        result = await library.related(OWNER, TRK, findings)
        assert result["linked_documents"] == 1 and result["reranker"] == "test-reranker"
        (group,) = result["groups"]
        assert group["finding_ref"] == "fnd_1"
        (passage,) = group["passages"]
        assert passage["document_id"] == DOC_A and passage["locator"] == {"page_start": 7}
        assert "tariff" in passage["text"]
        # Searches stay inside the linked documents.
        assert all(s["document_ids"] == [DOC_A] for s in repository.searches)
        recorded = repr([e.model_dump() for e in telemetry.events])
        assert "tariff" not in recorded and "Rotterdam" not in recorded

    asyncio.run(exercise())


def test_related_does_nothing_without_linked_documents_and_bounds_the_findings():
    async def exercise():
        empty = Repository(linked=())
        library, _ = service(empty)
        assert (await library.related(OWNER, TRK, [("f", "tariff")]))["groups"] == []
        assert empty.searches == []

        many = Repository()
        library, _ = service(many)
        findings = [(f"f{i}", f"tariff finding {i}") for i in range(RELATED_FINDINGS + 5)]
        result = await library.related(OWNER, TRK, findings)
        assert len(many.searches) == RELATED_FINDINGS
        # A passage is shown once, under the first finding it relates to.
        assert [g["finding_ref"] for g in result["groups"]] == ["f0"]

    asyncio.run(exercise())


def test_without_the_reranker_only_high_meaning_similarity_counts():
    async def exercise():
        library, _ = service(Repository(), reranker=False)
        result = await library.related(OWNER, TRK, [("f", "tariff")])
        assert result["groups"] == [] and result["reranker"] is None  # similarity 0.6 < 0.55 + 0.15

    asyncio.run(exercise())


def test_topic_links_validate_and_name_only_the_owners_items():
    async def exercise():
        repository = Repository()
        library, telemetry = service(repository)
        view = await library.topic_links(OWNER, TRK)
        # DOC_B is not in the owner's library listing, so it is not shown.
        assert view["documents"] == [{"id": DOC_A, "title": "Strategy"}]
        assert view["collections"] == [{"id": COL, "name": "Planning"}]
        saved = await library.set_topic_links(
            OWNER, TRK, {"document_ids": [DOC_A], "collection_ids": [COL]}
        )
        assert repository.saved == ([DOC_A], [COL]) and saved["tracking_id"] == TRK
        assert telemetry.events[-1].attributes == {"documents": 1, "collections": 1}
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await library.set_topic_links(
                OWNER, TRK, {"document_ids": [DOC_B], "collection_ids": []}
            )
        for body in [
            {"document_ids": [DOC_A]},
            {"document_ids": [DOC_A, DOC_A], "collection_ids": []},
            {"document_ids": ["doc_x"], "collection_ids": []},
            {"document_ids": [DOC_A] * (MAX_TOPIC_DOCUMENTS + 1), "collection_ids": []},
            {"document_ids": "doc", "collection_ids": []},
        ]:
            with pytest.raises(ProductError, match="INVALID_REQUEST"):
                await library.set_topic_links(OWNER, TRK, body)
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await library.topic_links(OWNER, "trk_bad")

    asyncio.run(exercise())


class Authority:
    async def authenticate(self, token):
        return Principal(user_id=token)


class Tracking:
    async def owned(self, principal, identity):
        if principal.user_id != "owner" or identity != TRK:
            raise ProductError("NOT_FOUND")


class Briefs:
    def __init__(self):
        self.reads = []

    async def read(self, principal, identity, brief_ref, sources_only=False):
        self.reads.append((principal.user_id, identity, brief_ref))
        return {"content": {"findings": [{"finding_ref": "fnd_1", "text": "EU tariff rose."}]}}


class Research:
    def __init__(self):
        self.briefs = Briefs()


def test_routes_check_the_followed_item_and_read_the_brief_with_the_owners_rights():
    import httpx

    from pib.api.product_api import ProductAPI

    async def exercise():
        repository, research = Repository(), Research()
        library, _ = service(repository)
        api = ProductAPI(Tracking(), Authority(), library=library, research=research)
        owner = {"Authorization": "Bearer owner"}
        brief = "brf_" + "9" * 32
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            assert (await http.get(f"/api/v1/tracking/{TRK}/library")).status_code == 401
            got = await http.get(f"/api/v1/tracking/{TRK}/library", headers=owner)
            assert got.status_code == 200 and got.json()["collections"][0]["name"] == "Planning"
            other = {"Authorization": "Bearer someone"}
            assert (
                await http.get(f"/api/v1/tracking/{TRK}/library", headers=other)
            ).status_code == 404
            put = await http.put(
                f"/api/v1/tracking/{TRK}/library",
                headers=owner,
                json={"document_ids": [DOC_A], "collection_ids": []},
            )
            assert put.status_code == 200 and repository.saved == ([DOC_A], [])
            assert (
                await http.put(
                    f"/api/v1/tracking/{TRK}/library",
                    headers={**owner, "Content-Type": "text/plain"},
                    content=b"{}",
                )
            ).status_code == 400
            related = await http.get(
                f"/api/v1/tracking/{TRK}/briefs/{brief}/library", headers=owner
            )
            assert related.status_code == 200, related.text
            assert related.json()["groups"][0]["finding_ref"] == "fnd_1"
            assert research.briefs.reads == [("owner", TRK, brief)]
            assert (
                await http.post(f"/api/v1/tracking/{TRK}/briefs/{brief}/library", headers=owner)
            ).status_code == 400

    asyncio.run(exercise())
