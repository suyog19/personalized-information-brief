"""Library search: merge keyword and meaning candidates into one ranked list.

Pure ranking logic with no I/O. Reciprocal-rank fusion uses ranks, not raw scores,
so PostgreSQL text ranks and cosine similarities never need a common scale.
"""

from dataclasses import dataclass, field
from typing import Any

SEARCH_VERSION = "library-search-v0.4"
RRF_K = 60
CANDIDATES = 40
DEFAULT_RESULTS = 8
MAX_RESULTS = 20
# Local cross-encoder reranking of the best fused candidates (step 5).
RERANK_CANDIDATES = 20
RERANK_MODE = "rrf"
# A keyword candidate is shown when its words carry this share of the question's
# rarity weight (BM25 idf), even below the meaning floor.
MIN_KEYWORD_COVERAGE = 0.6


@dataclass
class Hit:
    document_id: str
    title: str
    version: int
    chunk_no: int
    text: str
    locator: dict[str, Any]
    score: float = 0.0
    keyword_rank: int | None = None
    meaning_rank: int | None = None
    similarity: float | None = None
    all_terms: bool = False
    coverage: float | None = None
    matched: list[str] = field(default_factory=list)
    rerank_score: float | None = None


def _key(row: dict[str, Any]) -> tuple[str, int, int]:
    return row["document_id"], row["version"], row["chunk_no"]


def fuse(
    keyword: list[dict[str, Any]],
    meaning: list[dict[str, Any]],
    *,
    limit: int,
    min_meaning_similarity: float,
) -> list[Hit]:
    """Merge candidates that each source has already ordered best first.

    Rows carry their meaning `distance` (None when no vector for this model) and
    keyword rows say whether `all_terms` of the question occur and what share of
    the question's rarity weight their words carry (`coverage`). A passage is shown
    when every question word occurs in it, when its words carry at least
    MIN_KEYWORD_COVERAGE of that weight, or when its meaning similarity reaches
    `min_meaning_similarity`: nearest neighbours and single shared common words exist
    even for a question the library cannot answer.
    """
    hits: dict[tuple[str, int, int], Hit] = {}

    def hit(row: dict[str, Any]) -> Hit:
        key = _key(row)
        if key not in hits:
            hits[key] = Hit(
                document_id=row["document_id"],
                title=row["title"],
                version=row["version"],
                chunk_no=row["chunk_no"],
                text=row["body"],
                locator=dict(row["locator"]),
            )
        return hits[key]

    for rank, row in enumerate(keyword, 1):
        entry = hit(row)
        entry.keyword_rank = rank
        entry.all_terms = bool(row.get("all_terms"))
        if row.get("coverage") is not None:
            entry.coverage = float(row["coverage"])
        if row.get("distance") is not None:
            entry.similarity = 1.0 - float(row["distance"])
        entry.score += 1 / (RRF_K + rank)
        entry.matched.append("keyword")
    for rank, row in enumerate(meaning, 1):
        entry = hit(row)
        entry.meaning_rank = rank
        entry.similarity = 1.0 - float(row["distance"])
        entry.score += 1 / (RRF_K + rank)
        entry.matched.append("meaning")
    shown = [
        h
        for h in hits.values()
        if h.all_terms
        or (h.coverage is not None and h.coverage >= MIN_KEYWORD_COVERAGE)
        or (h.similarity is not None and h.similarity >= min_meaning_similarity)
    ]
    ordered = sorted(
        shown,
        key=lambda h: (
            -h.score,
            -(h.similarity if h.similarity is not None else -1.0),
            h.document_id,
            h.chunk_no,
        ),
    )
    return ordered[:limit]


def rerank(hits: list[Hit], scores: list[float], *, mode: str = RERANK_MODE) -> list[Hit]:
    """Reorder fused hits with cross-encoder scores (one per hit, same order).

    `replace` orders by the reranker alone; `rrf` adds a reciprocal-rank term for the
    reranker's order to the fused score, so a passage both searches ranked first is
    not displaced by the reranker's opinion alone."""
    if len(scores) != len(hits):
        raise ValueError("one score per hit")
    for h, value in zip(hits, scores, strict=True):
        h.rerank_score = value
    by_rerank = sorted(range(len(hits)), key=lambda i: (-scores[i], i))
    if mode == "replace":
        return [hits[i] for i in by_rerank]
    fused_score = {i: 1 / (RRF_K + i + 1) for i in range(len(hits))}
    for position, i in enumerate(by_rerank, 1):
        fused_score[i] += 1 / (RRF_K + position)
    return [hits[i] for i in sorted(range(len(hits)), key=lambda i: (-fused_score[i], i))]
