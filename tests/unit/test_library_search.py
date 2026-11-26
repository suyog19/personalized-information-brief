"""Library search ranking, request rules and route, with fakes; no database, no model."""

import asyncio

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.library import LibraryService
from pib.application.models import ProductError
from pib.identity.models import Principal
from pib.library.search import RERANK_CANDIDATES, RRF_K, Hit, fuse, rerank

OWNER = Principal(user_id="owner")
DOC_A, DOC_B = "doc_" + "a" * 32, "doc_" + "b" * 32
COLLECTION = "col_" + "c" * 32


def row(document_id, chunk_no, distance=None, version=1, body="text"):
    values = {
        "document_id": document_id,
        "title": "Title " + document_id[-1],
        "version": version,
        "chunk_no": chunk_no,
        "body": body,
        "locator": {"page_start": chunk_no + 1, "page_end": chunk_no + 1},
    }
    if distance is not None:
        values["distance"] = distance
    return values


def test_fusion_rewards_agreement_and_keeps_order_stable():
    keyword = [row(DOC_A, 0), row(DOC_B, 3)]
    meaning = [row(DOC_B, 3, 0.1), row(DOC_A, 5, 0.2), row(DOC_A, 0, 0.3)]
    hits = fuse(keyword, meaning, limit=10, min_meaning_similarity=0.5)
    # DOC_B/3 is first for meaning and second for keyword; DOC_A/0 is first and third.
    assert [(h.document_id, h.chunk_no) for h in hits] == [(DOC_B, 3), (DOC_A, 0), (DOC_A, 5)]
    assert hits[0].matched == ["keyword", "meaning"]
    assert hits[0].score == pytest.approx(1 / (RRF_K + 2) + 1 / (RRF_K + 1))
    assert hits[2].matched == ["meaning"] and hits[2].keyword_rank is None
    assert hits[2].similarity == pytest.approx(0.8)
    assert len(fuse(keyword, meaning, limit=1, min_meaning_similarity=0.5)) == 1


def test_weak_neighbours_and_single_shared_words_are_dropped_but_full_matches_stay():
    shared_word = dict(row(DOC_A, 0), distance=0.8)  # one shared word, unrelated meaning
    exact_code = dict(row(DOC_B, 2), distance=0.9, all_terms=True)  # e.g. "ACME-42"
    near = row(DOC_B, 1, 0.3)
    weak = row(DOC_A, 4, 0.7)
    hits = fuse([shared_word, exact_code], [near, weak], limit=10, min_meaning_similarity=0.5)
    assert [(h.document_id, h.chunk_no) for h in hits] == [(DOC_B, 1), (DOC_B, 2)]
    assert hits[1].all_terms and hits[1].similarity == pytest.approx(0.1)
    assert fuse([], [weak], limit=10, min_meaning_similarity=0.5) == []
    # Without a vector for the current model only a full keyword match can be shown.
    unembedded = dict(row(DOC_A, 6), distance=None)
    assert fuse([unembedded], [], limit=10, min_meaning_similarity=0.5) == []


class Embedder:
    model, model_revision, dimensions = "test-model", "test-revision", 3

    def __init__(self):
        self.queries = []

    def embed_query(self, text):
        self.queries.append(text)
        return [1.0, 0.0, 0.0]


class Repository:
    def __init__(self):
        self.calls = []

    async def collections(self, principal):
        return [{"collection_id": COLLECTION}]

    async def search(self, principal, **values):
        self.calls.append((principal.user_id, values))
        return {
            "keyword": [row(DOC_A, 0, body="Customers churn at renewal.")],
            "meaning": [row(DOC_A, 0, 0.1, body="Customers churn at renewal.")],
            "searched": 2,
            "processing": 1,
        }


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def service():
    repository, embedder, telemetry = Repository(), Embedder(), Telemetry()
    library = LibraryService(repository, embedder=embedder, telemetry=telemetry)
    return library, repository, embedder, telemetry


def test_search_passes_owner_scope_and_filters_and_reports_without_the_question():
    async def exercise():
        library, repository, embedder, telemetry = service()
        result = await library.search(
            OWNER,
            {
                "query": "  why do\ncustomers   leave? ",
                "collection_id": COLLECTION,
                "document_ids": [DOC_A],
                "limit": 3,
            },
        )
        assert embedder.queries == ["why do customers leave?"]
        owner, values = repository.calls[0]
        assert owner == "owner"
        assert values["collection_id"] == COLLECTION and values["document_ids"] == [DOC_A]
        assert values["model"] == "test-model" and values["model_revision"] == "test-revision"
        assert result["searched_documents"] == 2 and result["processing_documents"] == 1
        (hit,) = result["results"]
        assert hit["document_id"] == DOC_A and hit["locator"] == {"page_start": 1, "page_end": 1}
        assert hit["matched"] == ["keyword", "meaning"] and hit["similarity"] == 0.9
        recorded = repr([e.model_dump() for e in telemetry.events])
        assert "customers" not in recorded.lower() and "churn" not in recorded.lower()
        assert telemetry.events[0].attributes["results"] == 1

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"query": ""},
        {"query": "   "},
        {"query": 5},
        {"query": "x" * 1001},
        {"query": "ok", "limit": 0},
        {"query": "ok", "limit": 21},
        {"query": "ok", "limit": True},
        {"query": "ok", "collection_id": "col_bad"},
        {"query": "ok", "document_ids": []},
        {"query": "ok", "document_ids": [DOC_A, DOC_A]},
        {"query": "ok", "document_ids": ["doc_x"]},
        {"query": "ok", "document_ids": DOC_A},
        {"query": "ok", "debug": True},
    ],
)
def test_invalid_search_requests_are_refused_before_any_work(body):
    library, repository, embedder, _ = service()
    with pytest.raises(ProductError, match="INVALID_REQUEST"):
        asyncio.run(library.search(OWNER, body))
    assert embedder.queries == [] and repository.calls == []


def test_unknown_collection_is_not_found_and_missing_model_is_unavailable():
    library, repository, _, _ = service()
    with pytest.raises(ProductError, match="NOT_FOUND"):
        asyncio.run(library.search(OWNER, {"query": "ok", "collection_id": "col_" + "d" * 32}))
    assert repository.calls == []
    with pytest.raises(ProductError, match="LIBRARY_UNAVAILABLE"):
        asyncio.run(LibraryService(Repository()).search(OWNER, {"query": "ok"}))


class Authority:
    async def authenticate(self, token):
        return Principal(user_id=token)


def test_search_route_takes_json_in_the_body_never_the_url():
    async def exercise():
        library, repository, _, _ = service()
        api = ProductAPI(None, Authority(), library=library)
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            owner = {"Authorization": "Bearer owner"}
            assert (
                await http.post("/api/v1/library/search", json={"query": "churn"})
            ).status_code == 401
            response = await http.post(
                "/api/v1/library/search", headers=owner, json={"query": "churn"}
            )
            assert response.status_code == 200, response.text
            assert response.json()["results"][0]["title"] == "Title a"
            in_url = await http.post(
                "/api/v1/library/search?q=churn", headers=owner, json={"query": "churn"}
            )
            assert in_url.status_code == 400
            not_json = await http.post(
                "/api/v1/library/search", headers=owner, content=b"query=churn"
            )
            assert not_json.status_code == 400
            assert (await http.get("/api/v1/library/search", headers=owner)).status_code == 404
        assert len(repository.calls) == 1

    asyncio.run(exercise())


def hits(n):
    return [Hit(DOC_A, "A", 1, i, f"passage {i}", {}) for i in range(n)]


def test_rerank_blends_the_reranker_order_with_the_fused_order():
    # The reranker prefers passage 2 strongly; blended, it rises but a passage
    # first in the fused order and second for the reranker stays first.
    ordered = rerank(hits(4), [0.5, -1.0, 3.0, -2.0], mode="rrf")
    assert [h.chunk_no for h in ordered] == [0, 2, 1, 3]
    assert ordered[1].rerank_score == 3.0
    assert [h.chunk_no for h in rerank(hits(4), [0.5, -1.0, 3.0, -2.0], mode="replace")] == [
        2,
        0,
        1,
        3,
    ]
    with pytest.raises(ValueError):
        rerank(hits(2), [1.0])


class Reranker:
    model, model_revision = "test-reranker", "r1"

    def __init__(self, broken=False):
        self.broken, self.calls = broken, []

    def score(self, question, passages):
        if self.broken:
            raise RuntimeError("reranker crashed")
        self.calls.append((question, passages))
        return [float(len(p)) for p in passages]


class ManyRepository(Repository):
    async def search(self, principal, **values):
        bodies = ["short", "a much longer passage about renewal churn"]
        return {
            "keyword": [row(DOC_A, i, body=b) for i, b in enumerate(bodies)],
            "meaning": [row(DOC_A, i, 0.1 + i / 10, body=b) for i, b in enumerate(bodies)],
            "searched": 1,
            "processing": 0,
        }


def test_search_reranks_the_best_candidates_and_survives_a_failing_reranker():
    async def exercise():
        reranker = Reranker()
        library = LibraryService(
            ManyRepository(), embedder=Embedder(), telemetry=Telemetry(), reranker=reranker
        )
        result = await library.search(OWNER, {"query": "why churn?", "limit": 1})
        ((question, passages),) = reranker.calls
        assert question == "why churn?" and len(passages) == 2 <= RERANK_CANDIDATES
        assert result["reranker"] == "test-reranker"
        # Fused order puts passage 0 first and the reranker passage 1: the blended
        # scores tie, and a tie keeps the fused order.
        assert [r["passage"] for r in result["results"]] == [0]

        telemetry = Telemetry()
        broken = LibraryService(
            ManyRepository(), embedder=Embedder(), telemetry=telemetry, reranker=Reranker(True)
        )
        fallback = await broken.search(OWNER, {"query": "why churn?", "limit": 2})
        assert fallback["reranker"] is None
        assert [r["passage"] for r in fallback["results"]] == [0, 1]
        assert telemetry.events[0].attributes["reranked"] is False

    asyncio.run(exercise())
