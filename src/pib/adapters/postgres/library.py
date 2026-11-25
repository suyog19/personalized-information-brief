"""Owner-scoped Library persistence: documents, versions, passages, vectors, collections."""

import json
from typing import Any

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import Principal
from pib.library.models import Claim, LibraryConflict, LibraryLimit, Limits, Upload

DOCUMENT_COLUMNS = (
    "d.document_id, d.title, d.current_version, d.created_at, d.updated_at, "
    "v.version, v.original_filename, v.media_type, v.byte_size, v.ingestion_status, "
    "v.failure_code, v.page_count, v.chunk_count, v.created_at AS version_created_at, "
    "v.processed_at, COALESCE((SELECT array_agg(m.collection_id ORDER BY m.collection_id) "
    "FROM pii.library_collection_members m WHERE m.tenant_scope=d.tenant_scope "
    "AND m.owner_scope=d.owner_scope AND m.document_id=d.document_id), '{}') AS collections"
)
# The newest version is what the owner sees; it may still be processing while an
# older READY version keeps answering searches.
LATEST = (
    "JOIN LATERAL (SELECT * FROM pii.library_document_versions v WHERE "
    "v.tenant_scope=d.tenant_scope AND v.owner_scope=d.owner_scope AND "
    "v.document_id=d.document_id ORDER BY v.version DESC LIMIT 1) v ON true"
)


# BM25 parameters (the common defaults) and the shortest stem matched as a word family.
BM25_K1 = 1.2
BM25_B = 0.75
FAMILY_MIN = 5


def _scope(principal: Principal) -> tuple[str, str]:
    return principal.tenant_id or "", owner_scope(principal)


def _vector(values: list[float]) -> str:
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


class PostgresLibrary:
    def __init__(self, database: Database) -> None:
        self.database = database

    # ---- owner reads -------------------------------------------------------
    async def usage(self, principal: Principal) -> dict[str, int]:
        async with self.database.transaction() as cx:
            return await self._usage(cx, *_scope(principal))

    async def _usage(self, cx: Any, tenant: str, owner: str) -> dict[str, int]:
        row = await (
            await cx.execute(
                "SELECT COALESCE(sum(byte_size),0)::bigint AS bytes, "
                "count(DISTINCT document_id) AS documents, "
                "count(*) FILTER (WHERE ingestion_status IN ('PENDING','PROCESSING')) AS queued "
                "FROM pii.library_document_versions WHERE tenant_scope=%s AND owner_scope=%s",
                (tenant, owner),
            )
        ).fetchone()
        return {"bytes": int(row["bytes"]), "documents": row["documents"], "queued": row["queued"]}

    async def list_documents(self, principal: Principal) -> list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            return list(
                await (
                    await cx.execute(
                        f"SELECT {DOCUMENT_COLUMNS} FROM pii.library_documents d {LATEST} "
                        "WHERE d.tenant_scope=%s AND d.owner_scope=%s "
                        "ORDER BY d.updated_at DESC, d.document_id",
                        _scope(principal),
                    )
                ).fetchall()
            )

    async def document(self, principal: Principal, document_id: str) -> dict[str, Any] | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    f"SELECT {DOCUMENT_COLUMNS} FROM pii.library_documents d {LATEST} "
                    "WHERE d.tenant_scope=%s AND d.owner_scope=%s AND d.document_id=%s",
                    (*_scope(principal), document_id),
                )
            ).fetchone()
            return dict(row) if row else None

    # ---- owner writes ------------------------------------------------------
    async def _lock_owner(self, cx: Any, owner: str) -> None:
        # Serializes one owner's quota checks; other owners are unaffected.
        await cx.execute("SELECT pg_advisory_xact_lock(710064, hashtext(%s))", (owner,))

    async def _admit(
        self, cx: Any, tenant: str, owner: str, upload: Upload, limits: Limits, new_document: bool
    ) -> None:
        usage = await self._usage(cx, tenant, owner)
        if usage["bytes"] + len(upload.content) > limits.owner_bytes:
            raise LibraryLimit("LIBRARY_STORAGE_LIMIT")
        if new_document and usage["documents"] >= limits.owner_documents:
            raise LibraryLimit("LIBRARY_DOCUMENT_LIMIT")
        if usage["queued"] >= limits.owner_queued:
            raise LibraryLimit("LIBRARY_QUEUE_LIMIT")

    async def _insert_version(
        self, cx: Any, tenant: str, owner: str, document_id: str, version: int, upload: Upload
    ) -> None:
        await cx.execute(
            "INSERT INTO pii.library_document_versions(tenant_scope,owner_scope,document_id,"
            "version,original_filename,media_type,byte_size,content_sha256) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                tenant,
                owner,
                document_id,
                version,
                upload.original_filename,
                upload.media_type,
                len(upload.content),
                upload.content_sha256,
            ),
        )
        await cx.execute(
            "INSERT INTO pii.library_document_contents VALUES (%s,%s,%s,%s,%s)",
            (tenant, owner, document_id, version, upload.content),
        )

    async def create(
        self,
        principal: Principal,
        document_id: str,
        title: str,
        upload: Upload,
        limits: Limits,
        collection_id: str | None = None,
    ) -> None:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout = '60s'")
            await self._lock_owner(cx, owner)
            await self._admit(cx, tenant, owner, upload, limits, True)
            if collection_id is not None and not await self._collection_exists(
                cx, tenant, owner, collection_id
            ):
                raise LibraryConflict("Collection not found")
            await cx.execute(
                "INSERT INTO pii.library_documents(tenant_scope,owner_scope,document_id,title) "
                "VALUES (%s,%s,%s,%s)",
                (tenant, owner, document_id, title),
            )
            await self._insert_version(cx, tenant, owner, document_id, 1, upload)
            if collection_id is not None:
                await cx.execute(
                    "INSERT INTO pii.library_collection_members(tenant_scope,owner_scope,"
                    "collection_id,document_id) VALUES (%s,%s,%s,%s)",
                    (tenant, owner, collection_id, document_id),
                )

    async def replace(
        self, principal: Principal, document_id: str, upload: Upload, limits: Limits
    ) -> bool:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout = '60s'")
            await self._lock_owner(cx, owner)
            document = await (
                await cx.execute(
                    "SELECT 1 FROM pii.library_documents WHERE tenant_scope=%s AND owner_scope=%s "
                    "AND document_id=%s FOR UPDATE",
                    (tenant, owner, document_id),
                )
            ).fetchone()
            if document is None:
                return False
            latest = await (
                await cx.execute(
                    "SELECT version, ingestion_status FROM pii.library_document_versions "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND document_id=%s "
                    "ORDER BY version DESC LIMIT 1",
                    (tenant, owner, document_id),
                )
            ).fetchone()
            if latest and latest["ingestion_status"] in ("PENDING", "PROCESSING"):
                raise LibraryConflict("A previous upload is still being processed")
            await self._admit(cx, tenant, owner, upload, limits, False)
            # A failed newest version is superseded by the replacement.
            await cx.execute(
                "DELETE FROM pii.library_document_versions WHERE tenant_scope=%s AND "
                "owner_scope=%s AND document_id=%s AND ingestion_status='FAILED'",
                (tenant, owner, document_id),
            )
            await self._insert_version(
                cx, tenant, owner, document_id, (latest["version"] if latest else 0) + 1, upload
            )
            await cx.execute(
                "UPDATE pii.library_documents SET updated_at=now() WHERE tenant_scope=%s "
                "AND owner_scope=%s AND document_id=%s",
                (tenant, owner, document_id),
            )
            return True

    async def rename(self, principal: Principal, document_id: str, title: str) -> bool:
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "UPDATE pii.library_documents SET title=%s, updated_at=now() "
                "WHERE tenant_scope=%s AND owner_scope=%s AND document_id=%s",
                (title, *_scope(principal), document_id),
            )
            return result.rowcount == 1

    async def delete(self, principal: Principal, document_id: str) -> bool:
        # Cascades to every version, original bytes, passage, vector, membership and
        # any stored answer citation that quoted this document.
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout = '60s'")
            result = await cx.execute(
                "DELETE FROM pii.library_documents WHERE tenant_scope=%s AND owner_scope=%s "
                "AND document_id=%s",
                (*_scope(principal), document_id),
            )
            return result.rowcount == 1

    # ---- collections -------------------------------------------------------
    async def _collection_exists(
        self, cx: Any, tenant: str, owner: str, collection_id: str
    ) -> bool:
        row = await (
            await cx.execute(
                "SELECT 1 FROM pii.library_collections WHERE tenant_scope=%s AND owner_scope=%s "
                "AND collection_id=%s",
                (tenant, owner, collection_id),
            )
        ).fetchone()
        return row is not None

    async def collections(self, principal: Principal) -> list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            return list(
                await (
                    await cx.execute(
                        "SELECT c.collection_id, c.name, c.created_at, c.updated_at, "
                        "(SELECT count(*) FROM pii.library_collection_members m WHERE "
                        "m.tenant_scope=c.tenant_scope AND m.owner_scope=c.owner_scope AND "
                        "m.collection_id=c.collection_id) AS document_count "
                        "FROM pii.library_collections c WHERE c.tenant_scope=%s AND "
                        "c.owner_scope=%s ORDER BY lower(c.name), c.collection_id",
                        _scope(principal),
                    )
                ).fetchall()
            )

    async def create_collection(
        self, principal: Principal, collection_id: str, name: str, maximum: int
    ) -> None:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await self._lock_owner(cx, owner)
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.library_collections WHERE tenant_scope=%s "
                    "AND owner_scope=%s",
                    (tenant, owner),
                )
            ).fetchone()
            if count is None or count["n"] >= maximum:
                raise LibraryLimit("LIBRARY_COLLECTION_LIMIT")
            if await self._name_taken(cx, tenant, owner, name, None):
                raise LibraryConflict("Collection name already used")
            await cx.execute(
                "INSERT INTO pii.library_collections(tenant_scope,owner_scope,collection_id,name) "
                "VALUES (%s,%s,%s,%s)",
                (tenant, owner, collection_id, name),
            )

    async def _name_taken(
        self, cx: Any, tenant: str, owner: str, name: str, collection_id: str | None
    ) -> bool:
        row = await (
            await cx.execute(
                "SELECT 1 FROM pii.library_collections WHERE tenant_scope=%s AND owner_scope=%s "
                "AND lower(btrim(name))=lower(btrim(%s)) AND collection_id IS DISTINCT FROM %s",
                (tenant, owner, name, collection_id),
            )
        ).fetchone()
        return row is not None

    async def rename_collection(self, principal: Principal, collection_id: str, name: str) -> bool:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await self._lock_owner(cx, owner)
            if await self._name_taken(cx, tenant, owner, name, collection_id):
                raise LibraryConflict("Collection name already used")
            result = await cx.execute(
                "UPDATE pii.library_collections SET name=%s, updated_at=now() WHERE "
                "tenant_scope=%s AND owner_scope=%s AND collection_id=%s",
                (name, tenant, owner, collection_id),
            )
            return result.rowcount == 1

    async def delete_collection(self, principal: Principal, collection_id: str) -> bool:
        # Removes the group only; its documents stay in the Library.
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "DELETE FROM pii.library_collections WHERE tenant_scope=%s AND owner_scope=%s "
                "AND collection_id=%s",
                (*_scope(principal), collection_id),
            )
            return result.rowcount == 1

    async def set_member(
        self, principal: Principal, collection_id: str, document_id: str, member: bool
    ) -> bool:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            if member:
                result = await cx.execute(
                    "INSERT INTO pii.library_collection_members(tenant_scope,owner_scope,"
                    "collection_id,document_id) SELECT %s,%s,c.collection_id,d.document_id "
                    "FROM pii.library_collections c JOIN pii.library_documents d ON "
                    "d.tenant_scope=c.tenant_scope AND d.owner_scope=c.owner_scope "
                    "WHERE c.tenant_scope=%s AND c.owner_scope=%s AND c.collection_id=%s "
                    "AND d.document_id=%s ON CONFLICT DO NOTHING RETURNING 1",
                    (tenant, owner, tenant, owner, collection_id, document_id),
                )
                if result.rowcount == 1:
                    return True
                # Already a member is success; a missing collection or document is not.
                row = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.library_collection_members WHERE tenant_scope=%s "
                        "AND owner_scope=%s AND collection_id=%s AND document_id=%s",
                        (tenant, owner, collection_id, document_id),
                    )
                ).fetchone()
                return row is not None
            result = await cx.execute(
                "DELETE FROM pii.library_collection_members WHERE tenant_scope=%s AND "
                "owner_scope=%s AND collection_id=%s AND document_id=%s",
                (tenant, owner, collection_id, document_id),
            )
            return result.rowcount == 1

    # ---- background ingestion (no principal: keys come from stored rows) -----
    async def claim(self, *, lease_seconds: int, max_attempts: int) -> Claim | None:
        async with self.database.transaction() as cx:
            # Exhausted claims fail visibly instead of retrying forever.
            await cx.execute(
                "UPDATE pii.library_document_versions SET ingestion_status='FAILED', "
                "failure_code='PROCESSING_ATTEMPTS', claimed_at=NULL, processed_at=now() "
                "WHERE ingestion_status='PROCESSING' AND attempts>=%s AND "
                "claimed_at < now() - make_interval(secs => %s)",
                (max_attempts, lease_seconds),
            )
            row = await (
                await cx.execute(
                    "UPDATE pii.library_document_versions v SET ingestion_status='PROCESSING', "
                    "claimed_at=clock_timestamp(), attempts=v.attempts+1 FROM ("
                    "SELECT tenant_scope,owner_scope,document_id,version FROM "
                    "pii.library_document_versions WHERE ingestion_status='PENDING' OR "
                    "(ingestion_status='PROCESSING' AND attempts<%s AND "
                    "claimed_at < now() - make_interval(secs => %s)) "
                    "ORDER BY created_at, document_id, version LIMIT 1 FOR UPDATE SKIP LOCKED) n "
                    "WHERE v.tenant_scope=n.tenant_scope AND v.owner_scope=n.owner_scope AND "
                    "v.document_id=n.document_id AND v.version=n.version RETURNING v.tenant_scope,"
                    "v.owner_scope,v.document_id,v.version,v.media_type,v.claimed_at,v.attempts",
                    (max_attempts, lease_seconds),
                )
            ).fetchone()
            return Claim(**row) if row else None

    async def content(self, claim: Claim) -> bytes | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT content FROM pii.library_document_contents WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND document_id=%s AND version=%s",
                    (claim.tenant_scope, claim.owner_scope, claim.document_id, claim.version),
                )
            ).fetchone()
            return bytes(row["content"]) if row else None

    async def _held(self, cx: Any, claim: Claim) -> bool:
        row = await (
            await cx.execute(
                "SELECT 1 FROM pii.library_document_versions WHERE tenant_scope=%s AND "
                "owner_scope=%s AND document_id=%s AND version=%s AND "
                "ingestion_status='PROCESSING' AND claimed_at=%s FOR UPDATE",
                (
                    claim.tenant_scope,
                    claim.owner_scope,
                    claim.document_id,
                    claim.version,
                    claim.claimed_at,
                ),
            )
        ).fetchone()
        return row is not None

    async def complete(
        self,
        claim: Claim,
        *,
        extractor_version: str,
        chunker_version: str,
        units: int,
        chunks: list[tuple[str, dict[str, Any]]],
        vectors: list[list[float]],
        model: str,
        model_revision: str,
    ) -> bool:
        """Store passages and vectors and make this version current, atomically."""
        keys = (claim.tenant_scope, claim.owner_scope, claim.document_id, claim.version)
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout = '300s'")
            if not await self._held(cx, claim):
                return False  # Deleted, replaced or reclaimed meanwhile; nothing to store.
            async with cx.cursor() as cursor:
                await cursor.executemany(
                    "INSERT INTO pii.library_chunks(tenant_scope,owner_scope,document_id,version,"
                    "chunk_no,body,locator) VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb)",
                    [
                        (*keys, number, body, json.dumps(locator))
                        for number, (body, locator) in enumerate(chunks)
                    ],
                )
                await cursor.executemany(
                    "INSERT INTO pii.library_embeddings VALUES (%s,%s,%s,%s,%s,%s,%s,%s::vector)",
                    [
                        (*keys, number, model, model_revision, _vector(vector))
                        for number, vector in enumerate(vectors)
                    ],
                )
            await cx.execute(
                "UPDATE pii.library_document_versions SET ingestion_status='READY', "
                "failure_code=NULL, claimed_at=NULL, processed_at=now(), chunk_count=%s, "
                "page_count=%s, chunker_version=%s, extractor_version=%s WHERE tenant_scope=%s "
                "AND owner_scope=%s AND document_id=%s AND version=%s",
                (len(chunks), units, chunker_version, extractor_version, *keys),
            )
            await cx.execute(
                "UPDATE pii.library_documents SET current_version=%s, updated_at=now() "
                "WHERE tenant_scope=%s AND owner_scope=%s AND document_id=%s",
                (claim.version, *keys[:3]),
            )
            # The replaced version, its bytes, passages and vectors are removed now.
            await cx.execute(
                "DELETE FROM pii.library_document_versions WHERE tenant_scope=%s AND "
                "owner_scope=%s AND document_id=%s AND version<%s",
                keys,
            )
            return True

    async def fail(self, claim: Claim, code: str) -> bool:
        async with self.database.transaction() as cx:
            if not await self._held(cx, claim):
                return False
            await cx.execute(
                "UPDATE pii.library_document_versions SET ingestion_status='FAILED', "
                "failure_code=%s, claimed_at=NULL, processed_at=now() WHERE tenant_scope=%s "
                "AND owner_scope=%s AND document_id=%s AND version=%s",
                (code, claim.tenant_scope, claim.owner_scope, claim.document_id, claim.version),
            )
            return True

    async def release(self, claim: Claim) -> None:
        """Return a claim untouched (busy worker); the attempt is not counted."""
        async with self.database.transaction() as cx:
            if await self._held(cx, claim):
                await cx.execute(
                    "UPDATE pii.library_document_versions SET ingestion_status='PENDING', "
                    "claimed_at=NULL, attempts=GREATEST(attempts-1,0) WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND document_id=%s AND version=%s",
                    (claim.tenant_scope, claim.owner_scope, claim.document_id, claim.version),
                )

    # ---- search ------------------------------------------------------------
    async def search(
        self,
        principal: Principal,
        *,
        text: str,
        vector: list[float],
        model: str,
        model_revision: str,
        collection_id: str | None,
        document_ids: list[str] | None,
        candidates: int,
    ) -> dict[str, Any]:
        """Keyword and meaning candidates over the owner's current READY versions only."""
        tenant, owner = _scope(principal)
        dims = int(len(vector))  # an integer from the embedder, never request text
        params = {
            "t": tenant,
            "o": owner,
            "col": collection_id,
            "docs": document_ids,
            "q": text,
            "v": _vector(vector),
            "m": model,
            "r": model_revision,
            "n": candidates,
        }
        # Owner, collection and document filters apply before ranking, so another
        # owner's passages can never be candidates.
        in_scope = (
            "d.tenant_scope=%(t)s AND d.owner_scope=%(o)s "
            "AND (%(col)s::text IS NULL OR EXISTS (SELECT 1 FROM "
            "pii.library_collection_members m WHERE m.tenant_scope=d.tenant_scope AND "
            "m.owner_scope=d.owner_scope AND m.document_id=d.document_id AND "
            "m.collection_id=%(col)s)) "
            "AND (%(docs)s::text[] IS NULL OR d.document_id = ANY(%(docs)s::text[]))"
        )
        current = (
            "WITH current AS MATERIALIZED (SELECT d.document_id, d.title, "
            f"d.current_version AS version FROM pii.library_documents d WHERE {in_scope} "
            "AND d.current_version IS NOT NULL) "
        )
        passages = (
            "JOIN pii.library_chunks c ON c.tenant_scope=%(t)s AND c.owner_scope=%(o)s "
            "AND c.document_id=cur.document_id AND c.version=cur.version "
        )
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout = '10s'")
            # Filtered approximate search keeps scanning until enough rows pass.
            await cx.execute("SET LOCAL hnsw.iterative_scan = 'relaxed_order'")
            await cx.execute("SET LOCAL hnsw.ef_search = 200")
            # Keyword candidates are ranked by BM25: a word scores by how rare it is
            # among the passages in scope, so words that occur almost everywhere (in
            # a data protection law, "personal" and "data") cannot outweigh the rare
            # word that identifies the passage. Words match by family: an English
            # stem without its trailing vowels, when five letters or longer, matches
            # every stem it begins (employee, employer and employment). Matching all
            # exact words is kept as a strong signal for the display floor, and every
            # candidate carries its meaning distance.
            keyword = await (
                await cx.execute(
                    current + ", terms AS (SELECT DISTINCT u.lexeme, CASE WHEN length(f) >= "
                    f"{FAMILY_MIN} THEN f END AS family FROM "
                    "unnest(to_tsvector('english', %(q)s)) u, "
                    "regexp_replace(u.lexeme, '[aeiouy]+$', '') f), "
                    "anyq AS (SELECT CAST(string_agg(CASE WHEN family IS NULL THEN "
                    "quote_literal(lexeme) ELSE quote_literal(family) || ':*' END, ' | ') "
                    "AS tsquery) AS q FROM terms), "
                    "scoped AS MATERIALIZED (SELECT cur.document_id, cur.title, c.version, "
                    "c.chunk_no, c.body, c.locator, c.search, length(c.search) AS dl "
                    "FROM current cur " + passages + "), stats AS (SELECT count(*)::float8 AS n, "
                    "GREATEST(avg(dl), 1)::float8 AS avgdl FROM scoped), "
                    "matched AS MATERIALIZED (SELECT s.* FROM scoped s, anyq "
                    "WHERE s.search @@ anyq.q), "
                    "tf AS (SELECT m.document_id, m.version, m.chunk_no, t.lexeme AS term, "
                    "sum(COALESCE(array_length(x.positions, 1), 1))::float8 AS tf "
                    "FROM matched m CROSS JOIN LATERAL unnest(m.search) x JOIN terms t ON "
                    "x.lexeme = t.lexeme OR (t.family IS NOT NULL AND "
                    "left(x.lexeme, length(t.family)) = t.family) GROUP BY 1, 2, 3, 4), "
                    "df AS (SELECT term, count(*)::float8 AS df FROM tf GROUP BY term), "
                    "idf AS (SELECT t.lexeme AS term, "
                    "ln(1 + (stats.n - COALESCE(df.df, 0) + 0.5) / "
                    "(COALESCE(df.df, 0) + 0.5)) AS idf FROM terms t LEFT JOIN df ON "
                    "df.term = t.lexeme CROSS JOIN stats), "
                    "total AS (SELECT sum(idf) AS idf FROM idf), "
                    "scores AS (SELECT tf.document_id, tf.version, tf.chunk_no, "
                    "sum(idf.idf * tf.tf * "
                    f"({BM25_K1} + 1) / (tf.tf + {BM25_K1} * (1 - {BM25_B} + {BM25_B} * "
                    "m.dl / stats.avgdl))) AS rank, sum(idf.idf) AS matched_idf "
                    "FROM tf JOIN idf USING (term) "
                    "JOIN matched m USING (document_id, version, chunk_no) CROSS JOIN stats "
                    "GROUP BY 1, 2, 3) "
                    "SELECT m.document_id, m.title, m.version, m.chunk_no, m.body, m.locator, "
                    "sc.rank, m.search @@ allq AS all_terms, "
                    "sc.matched_idf / NULLIF(total.idf, 0) AS coverage, "
                    f"e.embedding::vector({dims}) <=> %(v)s::vector({dims}) AS distance "
                    "FROM scores sc "
                    "JOIN matched m USING (document_id, version, chunk_no) "
                    "LEFT JOIN pii.library_embeddings e ON e.tenant_scope=%(t)s AND "
                    "e.owner_scope=%(o)s AND e.document_id=m.document_id AND "
                    "e.version=m.version AND e.chunk_no=m.chunk_no AND e.model=%(m)s AND "
                    "e.model_revision=%(r)s CROSS JOIN total, "
                    "plainto_tsquery('english', %(q)s) allq "
                    "ORDER BY sc.rank DESC, m.document_id, m.chunk_no LIMIT %(n)s",
                    params,
                )
            ).fetchall()
            meaning = await (
                await cx.execute(
                    current + "SELECT s.* FROM (SELECT cur.document_id, cur.title, c.version, "
                    "c.chunk_no, c.body, c.locator, "
                    f"e.embedding::vector({dims}) <=> %(v)s::vector({dims}) AS distance "
                    "FROM current cur "
                    + passages
                    + "JOIN pii.library_embeddings e ON e.tenant_scope=c.tenant_scope AND "
                    "e.owner_scope=c.owner_scope AND e.document_id=c.document_id AND "
                    "e.version=c.version AND e.chunk_no=c.chunk_no AND e.model=%(m)s AND "
                    "e.model_revision=%(r)s ORDER BY distance LIMIT %(n)s) s "
                    "ORDER BY s.distance, s.document_id, s.chunk_no",
                    params,
                )
            ).fetchall()
            counts = await (
                await cx.execute(
                    "SELECT count(*) FILTER (WHERE d.current_version IS NOT NULL) AS searched, "
                    "count(*) FILTER (WHERE v.ingestion_status IN ('PENDING','PROCESSING') "
                    "OR (d.current_version IS NOT NULL AND EXISTS (SELECT 1 FROM "
                    "pii.library_chunks c WHERE c.tenant_scope=d.tenant_scope AND "
                    "c.owner_scope=d.owner_scope AND c.document_id=d.document_id AND "
                    "c.version=d.current_version AND NOT EXISTS (SELECT 1 FROM "
                    "pii.library_embeddings e WHERE e.tenant_scope=c.tenant_scope AND "
                    "e.owner_scope=c.owner_scope AND e.document_id=c.document_id AND "
                    "e.version=c.version AND e.chunk_no=c.chunk_no AND e.model=%(m)s AND "
                    "e.model_revision=%(r)s)))) "
                    f"AS processing FROM pii.library_documents d {LATEST} WHERE {in_scope}",
                    params,
                )
            ).fetchone()
        assert counts is not None  # an aggregate always returns one row
        return {
            "keyword": [dict(r) for r in keyword],
            "meaning": [dict(r) for r in meaning],
            "searched": counts["searched"],
            "processing": counts["processing"],
        }

    # ---- links to things the owner follows ------------------------------------
    async def topic_links(self, principal: Principal, tracking_id: str) -> dict[str, list[str]]:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            documents = await (
                await cx.execute(
                    "SELECT document_id FROM pii.library_topic_documents WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND tracking_id=%s ORDER BY linked_at, document_id",
                    (tenant, owner, tracking_id),
                )
            ).fetchall()
            collections = await (
                await cx.execute(
                    "SELECT collection_id FROM pii.library_topic_collections WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND tracking_id=%s "
                    "ORDER BY linked_at, collection_id",
                    (tenant, owner, tracking_id),
                )
            ).fetchall()
        return {
            "documents": [r["document_id"] for r in documents],
            "collections": [r["collection_id"] for r in collections],
        }

    async def set_topic_links(
        self,
        principal: Principal,
        tracking_id: str,
        document_ids: list[str],
        collection_ids: list[str],
    ) -> bool:
        """Replace the links of one followed item; False (and no change) when any
        document or collection is not the owner's."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            owned_documents = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.library_documents WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND document_id = ANY(%s::text[])",
                    (tenant, owner, document_ids),
                )
            ).fetchone()
            owned_collections = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.library_collections WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND collection_id = ANY(%s::text[])",
                    (tenant, owner, collection_ids),
                )
            ).fetchone()
            assert owned_documents is not None and owned_collections is not None
            if owned_documents["n"] != len(document_ids) or owned_collections["n"] != len(
                collection_ids
            ):
                return False
            await cx.execute(
                "DELETE FROM pii.library_topic_documents WHERE tenant_scope=%s AND "
                "owner_scope=%s AND tracking_id=%s",
                (tenant, owner, tracking_id),
            )
            await cx.execute(
                "DELETE FROM pii.library_topic_collections WHERE tenant_scope=%s AND "
                "owner_scope=%s AND tracking_id=%s",
                (tenant, owner, tracking_id),
            )
            async with cx.cursor() as cursor:
                await cursor.executemany(
                    "INSERT INTO pii.library_topic_documents(tenant_scope,owner_scope,"
                    "tracking_id,document_id) VALUES (%s,%s,%s,%s)",
                    [(tenant, owner, tracking_id, d) for d in document_ids],
                )
                await cursor.executemany(
                    "INSERT INTO pii.library_topic_collections(tenant_scope,owner_scope,"
                    "tracking_id,collection_id) VALUES (%s,%s,%s,%s)",
                    [(tenant, owner, tracking_id, c) for c in collection_ids],
                )
        return True

    async def topic_document_ids(self, principal: Principal, tracking_id: str) -> list[str]:
        """Documents linked directly or through a linked collection, current ones only."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT d.document_id FROM pii.library_documents d WHERE "
                    "d.tenant_scope=%(t)s AND d.owner_scope=%(o)s AND "
                    "d.current_version IS NOT NULL AND (EXISTS (SELECT 1 FROM "
                    "pii.library_topic_documents l WHERE l.tenant_scope=d.tenant_scope AND "
                    "l.owner_scope=d.owner_scope AND l.document_id=d.document_id AND "
                    "l.tracking_id=%(k)s) OR EXISTS (SELECT 1 FROM "
                    "pii.library_topic_collections l JOIN pii.library_collection_members m ON "
                    "m.tenant_scope=l.tenant_scope AND m.owner_scope=l.owner_scope AND "
                    "m.collection_id=l.collection_id WHERE l.tenant_scope=d.tenant_scope AND "
                    "l.owner_scope=d.owner_scope AND m.document_id=d.document_id AND "
                    "l.tracking_id=%(k)s)) ORDER BY d.document_id",
                    {"t": tenant, "o": owner, "k": tracking_id},
                )
            ).fetchall()
        return [r["document_id"] for r in rows]

    async def linked_topics(self, principal: Principal) -> dict[str, list[str]]:
        """For each of the owner's documents, the live followed items it is linked to
        (directly or through a collection). Removed items are left out."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT document_id, tracking_id FROM (SELECT l.document_id, l.tracking_id "
                    "FROM pii.library_topic_documents l WHERE l.tenant_scope=%(t)s AND "
                    "l.owner_scope=%(o)s UNION SELECT m.document_id, l.tracking_id FROM "
                    "pii.library_topic_collections l JOIN pii.library_collection_members m ON "
                    "m.tenant_scope=l.tenant_scope AND m.owner_scope=l.owner_scope AND "
                    "m.collection_id=l.collection_id WHERE l.tenant_scope=%(t)s AND "
                    "l.owner_scope=%(o)s) links WHERE EXISTS (SELECT 1 FROM pii.tracking k "
                    "WHERE k.id=links.tracking_id AND k.owner_scope=%(o)s AND "
                    "k.removed_at IS NULL) ORDER BY document_id, tracking_id",
                    {"t": tenant, "o": owner},
                )
            ).fetchall()
        linked: dict[str, list[str]] = {}
        for r in rows:
            linked.setdefault(r["document_id"], []).append(r["tracking_id"])
        return linked

    # ---- re-embedding --------------------------------------------------------
    async def missing_embeddings(
        self, *, model: str, model_revision: str, limit: int
    ) -> list[dict[str, Any]]:
        """Passages of current versions, any owner, without a vector from this model.

        Used only by the background re-embedding sweep after a model change; the rows
        never leave this process and are not shown to anyone."""
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT c.tenant_scope, c.owner_scope, c.document_id, c.version, "
                    "c.chunk_no, c.body, c.locator FROM pii.library_documents d "
                    "JOIN pii.library_chunks c ON c.tenant_scope=d.tenant_scope AND "
                    "c.owner_scope=d.owner_scope AND c.document_id=d.document_id AND "
                    "c.version=d.current_version WHERE NOT EXISTS (SELECT 1 FROM "
                    "pii.library_embeddings e WHERE e.tenant_scope=c.tenant_scope AND "
                    "e.owner_scope=c.owner_scope AND e.document_id=c.document_id AND "
                    "e.version=c.version AND e.chunk_no=c.chunk_no AND e.model=%s AND "
                    "e.model_revision=%s) ORDER BY d.updated_at, c.tenant_scope, "
                    "c.owner_scope, c.document_id, c.chunk_no LIMIT %s",
                    (model, model_revision, limit),
                )
            ).fetchall()
        return [dict(r) for r in rows]

    async def add_embeddings(
        self,
        rows: list[tuple[str, str, str, int, int]],
        vectors: list[list[float]],
        *,
        model: str,
        model_revision: str,
    ) -> int:
        """Store vectors for (tenant, owner, document, version, passage) keys.

        A passage deleted meanwhile is skipped; vectors from other models stay."""
        added = 0
        async with self.database.transaction() as cx:
            for key, vector in zip(rows, vectors, strict=True):
                cursor = await cx.execute(
                    "INSERT INTO pii.library_embeddings SELECT c.tenant_scope, c.owner_scope, "
                    "c.document_id, c.version, c.chunk_no, %s, %s, %s::vector FROM "
                    "pii.library_chunks c WHERE c.tenant_scope=%s AND c.owner_scope=%s AND "
                    "c.document_id=%s AND c.version=%s AND c.chunk_no=%s "
                    "ON CONFLICT (tenant_scope, owner_scope, document_id, version, chunk_no, "
                    "model) DO UPDATE SET model_revision=EXCLUDED.model_revision, "
                    "embedding=EXCLUDED.embedding",
                    (model, model_revision, _vector(vector), *key),
                )
                added += cursor.rowcount
        return added

    async def passages(
        self, principal: Principal, keys: list[tuple[str, int, int]]
    ) -> list[dict[str, Any]]:
        """The owner's stored passages for (document, version, passage) keys."""
        if not keys:
            return []
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT c.document_id, c.version, c.chunk_no, c.body, c.locator "
                    "FROM unnest(%s::text[], %s::int[], %s::int[]) AS k(document_id, version, "
                    "chunk_no) JOIN pii.library_chunks c ON c.tenant_scope=%s AND "
                    "c.owner_scope=%s AND c.document_id=k.document_id AND "
                    "c.version=k.version AND c.chunk_no=k.chunk_no",
                    (
                        [k[0] for k in keys],
                        [k[1] for k in keys],
                        [k[2] for k in keys],
                        tenant,
                        owner,
                    ),
                )
            ).fetchall()
        return [dict(r) for r in rows]

    async def section_openings(
        self, principal: Principal, keys: list[tuple[str, int, str, int]]
    ) -> list[dict[str, Any]]:
        """For (document, version, section, passage) keys: the first passage of the
        uninterrupted run of that section number that ends at the given passage.
        Each row carries `for_passage`, the passage it opens."""
        if not keys:
            return []
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT k.chunk_no AS for_passage, o.document_id, o.version, o.chunk_no, "
                    "o.body, o.locator FROM unnest(%s::text[], %s::int[], %s::text[], "
                    "%s::int[]) AS k(document_id, version, section, chunk_no) "
                    "CROSS JOIN LATERAL (SELECT c.document_id, c.version, c.chunk_no, c.body, "
                    "c.locator FROM pii.library_chunks c WHERE c.tenant_scope=%s AND "
                    "c.owner_scope=%s AND c.document_id=k.document_id AND c.version=k.version "
                    "AND c.chunk_no<k.chunk_no AND c.locator->>'section'=k.section AND "
                    "c.chunk_no > COALESCE((SELECT max(b.chunk_no) FROM pii.library_chunks b "
                    "WHERE b.tenant_scope=c.tenant_scope AND b.owner_scope=c.owner_scope AND "
                    "b.document_id=k.document_id AND b.version=k.version AND "
                    "b.chunk_no<k.chunk_no AND b.locator->>'section' IS DISTINCT FROM "
                    "k.section), -1) ORDER BY c.chunk_no LIMIT 1) o",
                    (
                        [k[0] for k in keys],
                        [k[1] for k in keys],
                        [k[2] for k in keys],
                        [k[3] for k in keys],
                        tenant,
                        owner,
                    ),
                )
            ).fetchall()
        return [dict(r) for r in rows]

    # ---- answers -----------------------------------------------------------
    async def save_answer(self, principal: Principal, record: dict[str, Any]) -> None:
        """Store an answer and its verified citations atomically.

        A citation whose passage was deleted while the answer was being written is
        not stored; the answer then shows that source as deleted.
        """
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.library_answers(tenant_scope,owner_scope,answer_id,question,"
                "outcome,answer_text,prompt_version,model_provider,model_id,retrieval_version,"
                "failure_code,checker_version,sentences,unanswered_part,removed_sentences,"
                "removed,previous_answer_id,scope,model_calls,input_tokens,output_tokens,"
                "cost_usd,cost_status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,"
                "%s,%s,%s::jsonb,%s,%s::jsonb,%s,%s,%s,%s,%s)",
                (
                    tenant,
                    owner,
                    record["answer_id"],
                    record["question"],
                    record["outcome"],
                    record["answer_text"],
                    record["prompt_version"],
                    record["model_provider"],
                    record["model_id"],
                    record["retrieval_version"],
                    record["failure_code"],
                    record["checker_version"],
                    json.dumps(record["sentences"]),
                    record["unanswered_part"],
                    record["removed_sentences"],
                    json.dumps(record.get("removed", [])),
                    record["previous_answer_id"],
                    json.dumps(record["scope"]),
                    record["model_calls"],
                    record["input_tokens"],
                    record["output_tokens"],
                    record["cost_usd"],
                    record["cost_status"],
                ),
            )
            async with cx.cursor() as cursor:
                await cursor.executemany(
                    "INSERT INTO pii.library_answer_citations(tenant_scope,owner_scope,answer_id,"
                    "citation_no,sentence_no,document_id,version,chunk_no,quote) "
                    "SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s WHERE EXISTS (SELECT 1 FROM "
                    "pii.library_chunks c WHERE c.tenant_scope=%s AND c.owner_scope=%s AND "
                    "c.document_id=%s AND c.version=%s AND c.chunk_no=%s)",
                    [
                        (
                            tenant,
                            owner,
                            record["answer_id"],
                            number,
                            citation.sentence_no,
                            citation.passage.document_id,
                            citation.passage.version,
                            citation.passage.chunk_no,
                            citation.quote[:1000],
                            tenant,
                            owner,
                            citation.passage.document_id,
                            citation.passage.version,
                            citation.passage.chunk_no,
                        )
                        for number, citation in enumerate(record["citations"], 1)
                    ],
                )

    async def answer(
        self, principal: Principal, answer_id: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.library_answers WHERE tenant_scope=%s AND owner_scope=%s "
                    "AND answer_id=%s",
                    (tenant, owner, answer_id),
                )
            ).fetchone()
            if row is None:
                return None
            citations = await (
                await cx.execute(
                    "SELECT a.citation_no, a.document_id, a.version, a.chunk_no, a.quote, "
                    "c.locator, d.title FROM pii.library_answer_citations a "
                    "JOIN pii.library_chunks c ON c.tenant_scope=a.tenant_scope AND "
                    "c.owner_scope=a.owner_scope AND c.document_id=a.document_id AND "
                    "c.version=a.version AND c.chunk_no=a.chunk_no "
                    "JOIN pii.library_documents d ON d.tenant_scope=a.tenant_scope AND "
                    "d.owner_scope=a.owner_scope AND d.document_id=a.document_id "
                    "WHERE a.tenant_scope=%s AND a.owner_scope=%s AND a.answer_id=%s "
                    "ORDER BY a.citation_no",
                    (tenant, owner, answer_id),
                )
            ).fetchall()
            return dict(row), [dict(c) for c in citations]

    async def answers(self, principal: Principal, limit: int = 50) -> list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            return list(
                await (
                    await cx.execute(
                        "SELECT answer_id, question, outcome, scope, created_at "
                        "FROM pii.library_answers "
                        "WHERE tenant_scope=%s AND owner_scope=%s "
                        "ORDER BY created_at DESC, answer_id LIMIT %s",
                        (*_scope(principal), limit),
                    )
                ).fetchall()
            )

    async def delete_answer(self, principal: Principal, answer_id: str) -> bool:
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "DELETE FROM pii.library_answers WHERE tenant_scope=%s AND owner_scope=%s "
                "AND answer_id=%s",
                (*_scope(principal), answer_id),
            )
            return result.rowcount == 1

    # ---- answer limit (installation-wide brake inside the shared model ledger) --
    USAGE = (
        "SELECT COALESCE(sum(CASE WHEN status='SETTLED' THEN settled_calls "
        "ELSE reserved_calls END),0)::integer AS calls, "
        "COALESCE(sum(CASE WHEN status='SETTLED' THEN settled_usd ELSE reserved_usd END),0) "
        "AS usd, count(*) FILTER (WHERE status='RESERVED')::integer AS open, "
        "count(*) FILTER (WHERE status='UNKNOWN')::integer AS unknown "
        "FROM pii.library_answer_admissions"
    )

    async def answer_limit(self) -> dict[str, Any]:
        async with self.database.transaction() as cx:
            limit = await (await cx.execute("SELECT * FROM pii.library_answer_limit")).fetchone()
            usage = await (await cx.execute(self.USAGE)).fetchone()
            history = await (
                await cx.execute(
                    "SELECT changed_at, changed_by, old_max_calls, old_max_usd, new_max_calls, "
                    "new_max_usd, new_version FROM pii.library_answer_limit_changes "
                    "ORDER BY change_no DESC LIMIT 20"
                )
            ).fetchall()
        assert limit is not None and usage is not None
        return {"limit": dict(limit), "usage": dict(usage), "history": [dict(r) for r in history]}

    async def set_answer_limit(
        self, principal: Principal, max_calls: int, max_usd: Any, expected_version: int
    ) -> None:
        async with self.database.transaction() as cx:
            before = await (
                await cx.execute("SELECT * FROM pii.library_answer_limit FOR UPDATE")
            ).fetchone()
            if before is None or before["version"] != expected_version:
                raise LibraryConflict("Limit changed meanwhile")
            await cx.execute(
                "UPDATE pii.library_answer_limit SET max_calls=%s, max_usd=%s, "
                "version=version+1, updated_at=clock_timestamp(), updated_by=%s",
                (max_calls, max_usd, principal.user_id),
            )
            await cx.execute(
                "INSERT INTO pii.library_answer_limit_changes(changed_by,old_max_calls,"
                "old_max_usd,new_max_calls,new_max_usd,new_version) VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    principal.user_id,
                    before["max_calls"],
                    before["max_usd"],
                    max_calls,
                    max_usd,
                    before["version"] + 1,
                ),
            )

    async def admit_answer(self, answer_id: str, calls: int, usd: Any) -> bool:
        """Reserve an answer's worst case if it fits under both limits."""
        async with self.database.transaction() as cx:
            # The singleton row lock serializes every admission and limit change.
            limit = await (
                await cx.execute(
                    "SELECT max_calls, max_usd FROM pii.library_answer_limit FOR UPDATE"
                )
            ).fetchone()
            usage = await (await cx.execute(self.USAGE)).fetchone()
            assert limit is not None and usage is not None
            if usage["calls"] + calls > limit["max_calls"] or usage["usd"] + usd > limit["max_usd"]:
                return False
            await cx.execute(
                "INSERT INTO pii.library_answer_admissions(answer_id,reserved_calls,reserved_usd) "
                "VALUES (%s,%s,%s)",
                (answer_id, calls, usd),
            )
            return True

    async def settle_answer(self, answer_id: str, *, known: bool, calls: int, usd: Any) -> None:
        """Replace a reservation with recorded use; an unknown charge keeps it."""
        async with self.database.transaction() as cx:
            if known:
                await cx.execute(
                    "UPDATE pii.library_answer_admissions SET status='SETTLED', settled_calls=%s,"
                    " settled_usd=%s, settled_at=now() WHERE answer_id=%s AND status='RESERVED'",
                    (calls, usd, answer_id),
                )
            else:
                await cx.execute(
                    "UPDATE pii.library_answer_admissions SET status='UNKNOWN', settled_at=now() "
                    "WHERE answer_id=%s AND status='RESERVED'",
                    (answer_id,),
                )
