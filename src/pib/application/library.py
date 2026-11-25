"""Ask My Knowledge: owner Library management and background ingestion.

Uploaded documents are the owner's private material. They are not evidence, not
canonical intent and not user-knowledge narratives. Ingestion is local and unpaid:
text extraction in a bounded child process and a local embedding model.
"""

import asyncio
import hashlib
import io
import re
import time
import zipfile
from datetime import datetime
from typing import Any
from uuid import uuid4

from pib.application.models import ProductError
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.library import extract_worker as formats
from pib.library.chunking import CHUNKER_VERSION, Chunk, chunk_document, embedding_text
from pib.library.context import neighbour_keys, opening_keys, widen
from pib.library.extraction import ExtractionFailure, extract_document
from pib.library.models import Claim, LibraryConflict, LibraryLimit, Limits, Upload
from pib.library.ports import LibraryRepository, PassageEmbedder, PassageReranker
from pib.library.search import (
    CANDIDATES,
    DEFAULT_RESULTS,
    MAX_RESULTS,
    RERANK_CANDIDATES,
    SEARCH_VERSION,
    Hit,
    fuse,
    rerank,
)
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort

MAX_FILE_BYTES = formats.MAX_DOCUMENT_BYTES
LIMITS = Limits(owner_bytes=500 * 1024 * 1024, owner_documents=1000, owner_queued=20)
MAX_COLLECTIONS = 100
DOCUMENT_ID = re.compile(r"doc_[a-f0-9]{32}")
COLLECTION_ID = re.compile(r"col_[a-f0-9]{32}")
EXTENSIONS = {
    ".pdf": formats.PDF,
    ".docx": formats.DOCX,
    ".pptx": formats.PPTX,
    ".md": formats.MARKDOWN,
    ".markdown": formats.MARKDOWN,
    ".txt": formats.TEXT,
}
LEASE_SECONDS = 600
MAX_ATTEMPTS = 3
# Passages re-embedded per sweep after a model change (a few seconds of CPU).
REEMBED_BATCH = 32
MAX_QUERY_CHARACTERS = 1000
MAX_SEARCH_DOCUMENTS = 50
# Passages below this cosine similarity are shown only when every question word
# occurs in them (or their words carry enough of the question's rarity weight).
# Each embedding model has its own scale. bge-small: on 12 answerable and 10
# unanswerable synthetic development questions 0.55 kept every right passage and let
# one near topic through. bge-base scores the same passages about 0.07 lower
# (median right passage 0.64 against 0.71 on the 60 development questions), so its
# floor is the value that leaves the same number of right passages (3 of 56) to the
# keyword signals: 0.45. Unknown models (tests) use the bge-small value.
MIN_MEANING_SIMILARITY = 0.55
MODEL_MIN_MEANING_SIMILARITY = {
    "BAAI/bge-small-en-v1.5": 0.55,
    "BAAI/bge-base-en-v1.5": 0.45,
}


def media_type(filename: str, content: bytes) -> str:
    """Decide the type from the name and the bytes; the browser's claim is not trusted."""
    suffix = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    kind = EXTENSIONS.get(suffix)
    if kind is None:
        raise ProductError("LIBRARY_UNSUPPORTED_TYPE")
    if kind == formats.PDF and not content.startswith(b"%PDF-"):
        raise ProductError("LIBRARY_UNSUPPORTED_TYPE")
    if kind in (formats.DOCX, formats.PPTX):
        required = "word/document.xml" if kind == formats.DOCX else "ppt/presentation.xml"
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                present = required in archive.namelist()
        except (zipfile.BadZipFile, ValueError, OSError):
            present = False
        if not present:
            raise ProductError("LIBRARY_UNSUPPORTED_TYPE")
    if kind in (formats.MARKDOWN, formats.TEXT) and b"\x00" in content[:8192]:
        raise ProductError("LIBRARY_UNSUPPORTED_TYPE")
    return kind


def clean_filename(value: str) -> str:
    name = value.replace("\\", "/").rsplit("/", 1)[-1].strip()
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    if not 1 <= len(name) <= 255 or name in {".", ".."}:
        raise ProductError("INVALID_REQUEST")
    return name


def clean_text(value: Any, maximum: int) -> str:
    if not isinstance(value, str):
        raise ProductError("INVALID_REQUEST")
    text = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", value)).strip()
    if not 1 <= len(text) <= maximum:
        raise ProductError("INVALID_REQUEST")
    return text


def _time(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def document_view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["document_id"],
        "title": row["title"],
        "searchable": row["current_version"] is not None,
        "collections": list(row["collections"]),
        "created_at": _time(row["created_at"]),
        "updated_at": _time(row["updated_at"]),
        "latest": {
            "version": row["version"],
            "filename": row["original_filename"],
            "media_type": row["media_type"],
            "byte_size": row["byte_size"],
            "status": row["ingestion_status"],
            "failure_code": row["failure_code"],
            "pages_or_slides": row["page_count"],
            "passages": row["chunk_count"],
            "uploaded_at": _time(row["version_created_at"]),
            "processed_at": _time(row["processed_at"]),
        },
    }


def collection_view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["collection_id"],
        "name": row["name"],
        "documents": row["document_count"],
        "created_at": _time(row["created_at"]),
        "updated_at": _time(row["updated_at"]),
    }


def hit_view(hit: Hit) -> dict[str, Any]:
    return {
        "document_id": hit.document_id,
        "title": hit.title,
        "version": hit.version,
        "passage": hit.chunk_no,
        "text": hit.text,
        "locator": hit.locator,
        "score": round(hit.score, 6),
        "matched": hit.matched,
        "all_terms": hit.all_terms,
        "keyword_rank": hit.keyword_rank,
        "meaning_rank": hit.meaning_rank,
        "similarity": round(hit.similarity, 4) if hit.similarity is not None else None,
    }


class LibraryService:
    def __init__(
        self,
        repository: LibraryRepository,
        limits: Limits = LIMITS,
        *,
        embedder: PassageEmbedder | None = None,
        telemetry: TelemetryPort | None = None,
        min_meaning_similarity: float | None = None,
        reranker: PassageReranker | None = None,
    ) -> None:
        self.reranker = reranker
        self.repository = repository
        self.limits = limits
        self.embedder = embedder
        self.telemetry = telemetry
        if min_meaning_similarity is None:
            model = embedder.model if embedder is not None else ""
            min_meaning_similarity = MODEL_MIN_MEANING_SIMILARITY.get(model, MIN_MEANING_SIMILARITY)
        self.min_meaning_similarity = min_meaning_similarity

    def _upload(self, filename: str, content: bytes) -> Upload:
        name = clean_filename(filename)
        if not content:
            raise ProductError("INVALID_REQUEST")
        if len(content) > MAX_FILE_BYTES:
            raise ProductError("LIBRARY_FILE_TOO_LARGE")
        return Upload(name, media_type(name, content), content, hashlib.sha256(content).hexdigest())

    async def overview(self, principal: Principal) -> dict[str, Any]:
        usage = await self.repository.usage(principal)
        return {
            "usage": {
                "bytes": usage["bytes"],
                "byte_limit": self.limits.owner_bytes,
                "documents": usage["documents"],
                "document_limit": self.limits.owner_documents,
                "file_byte_limit": MAX_FILE_BYTES,
            },
            "documents": [
                document_view(r) for r in await self.repository.list_documents(principal)
            ],
            "collections": [
                collection_view(r) for r in await self.repository.collections(principal)
            ],
        }

    async def document(self, principal: Principal, document_id: str) -> dict[str, Any]:
        row = await self.repository.document(principal, document_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        return document_view(row)

    async def upload(
        self,
        principal: Principal,
        filename: str,
        content: bytes,
        title: str | None = None,
        collection_id: str | None = None,
    ) -> dict[str, Any]:
        upload = self._upload(filename, content)
        name = (
            clean_text(title, 300)
            if title
            else clean_text(
                upload.original_filename.rsplit(".", 1)[0] or upload.original_filename, 300
            )
        )
        if collection_id is not None and not COLLECTION_ID.fullmatch(collection_id):
            raise ProductError("INVALID_REQUEST")
        document_id = "doc_" + uuid4().hex
        try:
            await self.repository.create(
                principal, document_id, name, upload, self.limits, collection_id
            )
        except LibraryLimit as error:
            raise ProductError(error.code) from None
        except LibraryConflict:
            raise ProductError("NOT_FOUND") from None
        return await self.document(principal, document_id)

    async def replace(
        self, principal: Principal, document_id: str, filename: str, content: bytes
    ) -> dict[str, Any]:
        upload = self._upload(filename, content)
        try:
            found = await self.repository.replace(principal, document_id, upload, self.limits)
        except LibraryLimit as error:
            raise ProductError(error.code) from None
        except LibraryConflict:
            raise ProductError("CONFLICT") from None
        if not found:
            raise ProductError("NOT_FOUND")
        return await self.document(principal, document_id)

    async def rename(
        self, principal: Principal, document_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        if set(body) != {"title"}:
            raise ProductError("INVALID_REQUEST")
        if not await self.repository.rename(principal, document_id, clean_text(body["title"], 300)):
            raise ProductError("NOT_FOUND")
        return await self.document(principal, document_id)

    async def delete(self, principal: Principal, document_id: str) -> dict[str, Any]:
        if not await self.repository.delete(principal, document_id):
            raise ProductError("NOT_FOUND")
        return {"deleted": True, "id": document_id}

    async def create_collection(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        if set(body) != {"name"}:
            raise ProductError("INVALID_REQUEST")
        collection_id = "col_" + uuid4().hex
        try:
            await self.repository.create_collection(
                principal, collection_id, clean_text(body["name"], 120), MAX_COLLECTIONS
            )
        except LibraryLimit as error:
            raise ProductError(error.code) from None
        except LibraryConflict:
            raise ProductError("CONFLICT") from None
        return await self._collection(principal, collection_id)

    async def _collection(self, principal: Principal, collection_id: str) -> dict[str, Any]:
        for row in await self.repository.collections(principal):
            if row["collection_id"] == collection_id:
                return collection_view(row)
        raise ProductError("NOT_FOUND")

    async def rename_collection(
        self, principal: Principal, collection_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        if set(body) != {"name"}:
            raise ProductError("INVALID_REQUEST")
        try:
            found = await self.repository.rename_collection(
                principal, collection_id, clean_text(body["name"], 120)
            )
        except LibraryConflict:
            raise ProductError("CONFLICT") from None
        if not found:
            raise ProductError("NOT_FOUND")
        return await self._collection(principal, collection_id)

    async def delete_collection(self, principal: Principal, collection_id: str) -> dict[str, Any]:
        if not await self.repository.delete_collection(principal, collection_id):
            raise ProductError("NOT_FOUND")
        return {"deleted": True, "id": collection_id}

    async def set_member(
        self, principal: Principal, collection_id: str, document_id: str, member: bool
    ) -> dict[str, Any]:
        if not await self.repository.set_member(principal, collection_id, document_id, member):
            raise ProductError("NOT_FOUND")
        return await self.document(principal, document_id)

    async def search(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        """Search-only mode: ranked passages from the owner's documents; no model cost."""
        if self.embedder is None:
            raise ProductError("LIBRARY_UNAVAILABLE")
        if "query" not in body or not set(body) <= {
            "query",
            "collection_id",
            "document_ids",
            "limit",
        }:
            raise ProductError("INVALID_REQUEST")
        query = clean_text(body["query"], MAX_QUERY_CHARACTERS)
        limit = body.get("limit", DEFAULT_RESULTS)
        if type(limit) is not int or not 1 <= limit <= MAX_RESULTS:
            raise ProductError("INVALID_REQUEST")
        collection_id = body.get("collection_id")
        if collection_id is not None:
            if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
                raise ProductError("INVALID_REQUEST")
            if not any(
                r["collection_id"] == collection_id
                for r in await self.repository.collections(principal)
            ):
                raise ProductError("NOT_FOUND")
        document_ids = body.get("document_ids")
        if document_ids is not None:
            if (
                not isinstance(document_ids, list)
                or not 1 <= len(document_ids) <= MAX_SEARCH_DOCUMENTS
                or not all(isinstance(d, str) and DOCUMENT_ID.fullmatch(d) for d in document_ids)
                or len(set(document_ids)) != len(document_ids)
            ):
                raise ProductError("INVALID_REQUEST")
        started = time.monotonic()
        try:
            vector = await asyncio.to_thread(self.embedder.embed_query, query)
        except Exception:
            raise ProductError("LIBRARY_UNAVAILABLE") from None
        if len(vector) != self.embedder.dimensions:
            raise ProductError("LIBRARY_UNAVAILABLE")
        found = await self.repository.search(
            principal,
            text=query,
            vector=vector,
            model=self.embedder.model,
            model_revision=self.embedder.model_revision,
            collection_id=collection_id,
            document_ids=document_ids,
            candidates=CANDIDATES,
        )
        hits = fuse(
            found["keyword"],
            found["meaning"],
            limit=max(limit, RERANK_CANDIDATES) if self.reranker is not None else limit,
            min_meaning_similarity=self.min_meaning_similarity,
        )
        reranked = False
        if self.reranker is not None and len(hits) > 1:
            head = hits[:RERANK_CANDIDATES]
            texts = [embedding_text(Chunk(body=h.text, locator=h.locator)) for h in head]
            try:
                scores = await asyncio.to_thread(self.reranker.score, query, texts)
                hits = rerank(head, scores) + hits[RERANK_CANDIDATES:]
                reranked = True
            except Exception:
                pass  # The fused order stands; the response says it was not reranked.
        hits = hits[:limit]
        if self.telemetry is not None:
            # Bounded facts only: never the question, passages or titles.
            self.telemetry.emit(
                TelemetryEvent(
                    name="library.search",
                    agent_run_id="library:search",
                    trace_ref="library:search:" + uuid4().hex,
                    attributes={
                        "search_version": SEARCH_VERSION,
                        "results": len(hits),
                        "keyword_candidates": len(found["keyword"]),
                        "meaning_candidates": len(found["meaning"]),
                        "searched_documents": found["searched"],
                        "scoped": collection_id is not None or document_ids is not None,
                        "reranked": reranked,
                        "duration_ms": int((time.monotonic() - started) * 1000),
                    },
                )
            )
        return {
            "query": query,
            "search_version": SEARCH_VERSION,
            "model": self.embedder.model,
            "reranker": self.reranker.model if reranked and self.reranker else None,
            "searched_documents": found["searched"],
            "processing_documents": found["processing"],
            "results": [hit_view(h) for h in hits],
        }

    async def context(
        self, principal: Principal, results: list[dict[str, Any]], limit: int
    ) -> list[dict[str, Any]]:
        """The first `limit` results, each widened by its neighbouring passages and,
        inside a numbered section, the section's opening sentence."""
        neighbours = await self.repository.passages(principal, neighbour_keys(results, limit))
        openings = await self.repository.section_openings(principal, opening_keys(results, limit))
        return widen(results, neighbours, limit=limit, openings=openings)


class LibraryIngestion:
    """Durable background processing: claim, extract, chunk, embed, store."""

    def __init__(
        self,
        repository: LibraryRepository,
        embedder: PassageEmbedder,
        telemetry: TelemetryPort,
        *,
        lease_seconds: int = LEASE_SECONDS,
        max_attempts: int = MAX_ATTEMPTS,
    ) -> None:
        self.repository = repository
        self.embedder = embedder
        self.telemetry = telemetry
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts

    async def sweep(self, limit: int = 5) -> int:
        processed = 0
        for _ in range(limit):
            claim = await self.repository.claim(
                lease_seconds=self.lease_seconds, max_attempts=self.max_attempts
            )
            if claim is None:
                break
            await self.process(claim)
            processed += 1
        if processed == 0:
            # New documents first; then passages still lacking a vector from the
            # current model (after a model change) are re-embedded a batch at a time.
            processed = await self.reembed()
        return processed

    async def reembed(self, batch: int = REEMBED_BATCH) -> int:
        """Embed one batch of current passages that lack this model's vector."""
        started = time.monotonic()
        model, revision = self.embedder.model, self.embedder.model_revision
        rows = await self.repository.missing_embeddings(
            model=model, model_revision=revision, limit=batch
        )
        if not rows:
            return 0
        texts = [embedding_text(Chunk(body=r["body"], locator=r["locator"])) for r in rows]
        vectors = await asyncio.to_thread(self.embedder.embed_passages, texts)
        if len(vectors) != len(rows) or any(len(v) != self.embedder.dimensions for v in vectors):
            raise ExtractionFailure("EMBEDDING_FAILED")
        keys = [
            (r["tenant_scope"], r["owner_scope"], r["document_id"], r["version"], r["chunk_no"])
            for r in rows
        ]
        added = await self.repository.add_embeddings(
            keys, vectors, model=model, model_revision=revision
        )
        # Bounded facts only: counts and duration, never text, titles or owners.
        self.telemetry.emit(
            TelemetryEvent(
                name="library.reembedding",
                agent_run_id="library:reembedding",
                trace_ref="library:reembedding:" + uuid4().hex,
                attributes={
                    "model": model,
                    "passages": added,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                },
            )
        )
        return len(rows)

    async def process(self, claim: Claim) -> str:
        started = time.monotonic()
        outcome, code, passages = "FAILED", None, 0
        try:
            content = await self.repository.content(claim)
            if content is None:
                return self._report(claim, "SUPERSEDED", None, 0, started)
            document = await extract_document(content, claim.media_type)
            chunks = chunk_document(document)
            vectors = await asyncio.to_thread(
                self.embedder.embed_passages, [embedding_text(c) for c in chunks]
            )
            if len(vectors) != len(chunks) or any(
                len(v) != self.embedder.dimensions for v in vectors
            ):
                raise ExtractionFailure("EMBEDDING_FAILED")
            stored = await self.repository.complete(
                claim,
                extractor_version=document.extractor,
                chunker_version=CHUNKER_VERSION,
                units=document.units,
                chunks=[(c.body, c.locator) for c in chunks],
                vectors=vectors,
                model=self.embedder.model,
                model_revision=self.embedder.model_revision,
            )
            outcome, passages = ("READY" if stored else "SUPERSEDED"), len(chunks)
        except ExtractionFailure as failure:
            if failure.code == "EXTRACTION_BUSY":
                await self.repository.release(claim)
                return self._report(claim, "DEFERRED", None, 0, started)
            code = failure.code
            await self.repository.fail(claim, code)
        except PortError:
            # Storage unavailable: the lease expires and a later sweep retries.
            outcome = "RETRY"
        except Exception:
            code = "EMBEDDING_FAILED"
            try:
                await self.repository.fail(claim, code)
            except PortError:
                outcome = "RETRY"
        return self._report(claim, outcome, code, passages, started)

    def _report(
        self, claim: Claim, outcome: str, code: str | None, passages: int, started: float
    ) -> str:
        # Bounded facts only: never document text, titles or filenames.
        self.telemetry.emit(
            TelemetryEvent(
                name="library.ingestion",
                agent_run_id="library:" + claim.document_id,
                trace_ref="library:" + claim.document_id + ":" + str(claim.version),
                attributes={
                    "outcome": outcome,
                    "failure_code": code,
                    "media_type": claim.media_type,
                    "passages": passages,
                    "attempt": claim.attempts,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                },
            )
        )
        return outcome
