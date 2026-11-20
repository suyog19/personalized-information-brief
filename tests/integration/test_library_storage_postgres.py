"""Library storage on the pgvector image through the real application role; no providers."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from pib.bootstrap.local_dev import migrate_database

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
TENANT = "synthetic-tenant"
MODEL = ("BAAI/bge-small-en-v1.5", "synthetic-revision")


def vector(*weights: float) -> str:
    values = list(weights) + [0.0] * (384 - len(weights))
    return "[" + ",".join(str(v) for v in values) + "]"


async def add_document(cx, owner: str, document_id: str, chunks: list[tuple[str, str]]) -> None:
    await cx.execute(
        "INSERT INTO pii.library_documents(tenant_scope,owner_scope,document_id,title,"
        "current_version) VALUES (%s,%s,%s,%s,1)",
        (TENANT, owner, document_id, "Synthetic " + document_id),
    )
    await cx.execute(
        "INSERT INTO pii.library_document_versions(tenant_scope,owner_scope,document_id,"
        "version,original_filename,media_type,byte_size,content_sha256,ingestion_status,"
        "chunker_version,chunk_count,processed_at) "
        "VALUES (%s,%s,%s,1,'notes.md','text/markdown',5,%s,'READY','synthetic-v1',%s,now())",
        (TENANT, owner, document_id, "a" * 64, len(chunks)),
    )
    await cx.execute(
        "INSERT INTO pii.library_document_contents VALUES (%s,%s,%s,1,%s)",
        (TENANT, owner, document_id, b"bytes"),
    )
    for number, (body, embedding) in enumerate(chunks):
        await cx.execute(
            "INSERT INTO pii.library_chunks(tenant_scope,owner_scope,document_id,version,"
            "chunk_no,body,locator) VALUES (%s,%s,%s,1,%s,%s,'{\"page\":1}')",
            (TENANT, owner, document_id, number, body),
        )
        await cx.execute(
            "INSERT INTO pii.library_embeddings VALUES (%s,%s,%s,1,%s,%s,%s,%s::vector)",
            (TENANT, owner, document_id, number, *MODEL, embedding),
        )


async def nearest(cx, owner: str, query: str) -> list[str]:
    rows = await (
        await cx.execute(
            "SELECT c.body FROM pii.library_embeddings e JOIN pii.library_chunks c "
            "USING (tenant_scope,owner_scope,document_id,version,chunk_no) "
            "WHERE e.tenant_scope=%s AND e.owner_scope=%s AND e.model=%s "
            "ORDER BY e.embedding <=> %s::vector LIMIT 5",
            (TENANT, owner, MODEL[0], query),
        )
    ).fetchall()
    return [row["body"] for row in rows]


async def keyword(cx, owner: str, words: str) -> list[str]:
    rows = await (
        await cx.execute(
            "SELECT body FROM pii.library_chunks WHERE tenant_scope=%s AND owner_scope=%s "
            "AND search @@ websearch_to_tsquery('english',%s) "
            "ORDER BY ts_rank_cd(search, websearch_to_tsquery('english',%s)) DESC",
            (TENANT, owner, words, words),
        )
    ).fetchall()
    return [row["body"] for row in rows]


@pytest.mark.parametrize("upgrade", [False, True], ids=["fresh", "retained-upgrade"])
def test_library_storage_is_owner_scoped_searchable_and_deletes_completely(upgrade):
    async def scenario():
        assert DSN
        name = "pii_library_storage_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                database = Database(dsn)
                if upgrade:
                    for path in sorted(Path("migrations").glob("*.sql")):
                        if int(path.name.split("_", 1)[0]) <= 63:
                            await database.migrate(path)
                    async with database.transaction() as cx:
                        old_markers = await (
                            await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
                        ).fetchall()
                await migrate_database(database, migrations_directory=Path("migrations"))
                async with database.transaction() as cx:
                    markers = await (
                        await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
                    ).fetchall()
                    extension = await (
                        await cx.execute(
                            "SELECT extversion FROM pg_extension WHERE extname='vector'"
                        )
                    ).fetchone()
                assert extension and extension["extversion"] == "0.8.7"
                assert 64 in [m["version"] for m in markers]
                if upgrade:
                    assert markers[: len(old_markers)] == old_markers

                app = Database(make_conninfo(dsn, user="pii_app"))
                async with app.transaction() as cx:
                    await add_document(
                        cx,
                        "owner-a",
                        "doc-pricing",
                        [
                            (
                                "Customers churn when the renewal price rises above ten percent.",
                                vector(1.0, 0.0),
                            ),
                            ("The onboarding checklist has seven steps.", vector(0.0, 1.0)),
                        ],
                    )
                    await add_document(
                        cx,
                        "owner-b",
                        "doc-pricing",
                        [("Owner B private renewal price notes.", vector(1.0, 0.0))],
                    )
                    await cx.execute(
                        "INSERT INTO pii.library_collections(tenant_scope,owner_scope,"
                        "collection_id,name) VALUES (%s,'owner-a','c1','Strategy')",
                        (TENANT,),
                    )
                    await cx.execute(
                        "INSERT INTO pii.library_collection_members(tenant_scope,owner_scope,"
                        "collection_id,document_id) VALUES (%s,'owner-a','c1','doc-pricing')",
                        (TENANT,),
                    )
                    await cx.execute(
                        "INSERT INTO pii.library_answers(tenant_scope,owner_scope,answer_id,"
                        "question,outcome,answer_text,prompt_version,retrieval_version) "
                        "VALUES (%s,'owner-a','ans-1','Why do customers churn?','ANSWERED',"
                        "'Price rises above ten percent.','synthetic-v1','synthetic-v1')",
                        (TENANT,),
                    )
                    await cx.execute(
                        "INSERT INTO pii.library_answer_citations VALUES "
                        "(%s,'owner-a','ans-1',1,'doc-pricing',1,0,'renewal price rises')",
                        (TENANT,),
                    )
                    await cx.execute(
                        "INSERT INTO pii.library_answers(tenant_scope,owner_scope,answer_id,"
                        "question,outcome,prompt_version,retrieval_version) VALUES "
                        "(%s,'owner-a','ans-2','Who is the CFO?','NOT_FOUND','v1','v1')",
                        (TENANT,),
                    )

                async with app.transaction() as cx:
                    found = await nearest(cx, "owner-a", vector(0.9, 0.1))
                    assert found[0].startswith("Customers churn")
                    assert not any("Owner B" in body for body in found)
                    assert await keyword(cx, "owner-a", "renewal price") == [
                        "Customers churn when the renewal price rises above ten percent."
                    ]
                    assert await keyword(cx, "owner-a", "CFO") == []

                # Contract limits hold even outside the application validators.
                for statement, params in (
                    (
                        "UPDATE pii.library_document_versions SET byte_size=26214401 "
                        "WHERE owner_scope='owner-a'",
                        (),
                    ),
                    (
                        "UPDATE pii.library_document_versions SET ingestion_status='FAILED' "
                        "WHERE owner_scope='owner-a'",
                        (),
                    ),
                    (
                        "INSERT INTO pii.library_answers(tenant_scope,owner_scope,answer_id,"
                        "question,outcome,prompt_version,retrieval_version) VALUES "
                        "(%s,'owner-a','ans-3','q','ANSWERED','v1','v1')",
                        (TENANT,),
                    ),
                ):
                    async with await psycopg.AsyncConnection.connect(
                        make_conninfo(dsn, user="pii_app")
                    ) as cx:
                        with pytest.raises(psycopg.errors.CheckViolation):
                            async with cx.transaction():
                                await cx.execute(statement, params)

                # Deleting a document removes bytes, passages, vectors, memberships and the
                # citations that quoted it; the other owner's same-named document survives.
                async with app.transaction() as cx:
                    await cx.execute(
                        "DELETE FROM pii.library_documents WHERE tenant_scope=%s "
                        "AND owner_scope='owner-a' AND document_id='doc-pricing'",
                        (TENANT,),
                    )
                async with database.transaction() as cx:
                    for table in (
                        "library_document_versions",
                        "library_document_contents",
                        "library_chunks",
                        "library_embeddings",
                        "library_collection_members",
                        "library_answer_citations",
                    ):
                        rows = await (
                            await cx.execute(
                                SQL("SELECT owner_scope FROM pii.{}").format(Identifier(table))
                            )
                        ).fetchall()
                        assert all(row["owner_scope"] == "owner-b" for row in rows), table
                    remaining = await (
                        await cx.execute(
                            "SELECT count(*) AS n FROM pii.library_chunks "
                            "WHERE owner_scope='owner-b'"
                        )
                    ).fetchone()
                    assert remaining and remaining["n"] == 1
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
