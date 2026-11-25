"""Score Ask My Knowledge retrieval on the synthetic corpus.

Runs PIB's real pipeline (upload, extraction, chunking, embedding, storage, hybrid
search) against a disposable PostgreSQL database and reports how often the passage
that contains each question's evidence reaches the top results. No model or
provider calls are made: only the local embedding model runs.

Usually started through launch.py, which provides the database and the runtime
image with the pinned embedding model. Run directly only inside such a container:

    python evals/library-retrieval/run.py --dsn postgresql://... --label baseline
"""

import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(HERE)]

import psycopg  # noqa: E402
from psycopg.conninfo import make_conninfo  # noqa: E402
from psycopg.sql import SQL, Identifier  # noqa: E402
from render import corpus, render  # noqa: E402

from pib.adapters.embedding.bge_onnx import BgeOnnxEmbedder  # noqa: E402
from pib.adapters.embedding.cross_encoder_onnx import CrossEncoderReranker  # noqa: E402
from pib.adapters.postgres.database import Database  # noqa: E402
from pib.adapters.postgres.library import PostgresLibrary  # noqa: E402
from pib.application.library import LibraryIngestion, LibraryService  # noqa: E402
from pib.bootstrap.local_dev import migrate_database  # noqa: E402
from pib.identity.models import Principal  # noqa: E402
from pib.library.chunking import CHUNKER_VERSION  # noqa: E402
from pib.library.search import (  # noqa: E402
    MAX_RESULTS,
    RERANK_CANDIDATES,
    RERANK_MODE,
    SEARCH_VERSION,
)

OWNER = Principal(user_id="retrieval-eval-owner", tenant_id="retrieval-eval", roles=())
CUTOFFS = (1, 3, 8, 20)
SENT_TO_MODEL = 8  # pib.library.answer.MAX_PASSAGES: what the answer writer sees.
EVAL_VERSION = "library-retrieval-eval-v0.2"


class Telemetry:
    def emit(self, event: Any) -> None:
        pass


def normal(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"')
    return re.sub(r"\s+", " ", text.replace("”", '"')).strip().lower()


def load_cases(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


async def index(
    service: LibraryService, ingestion: LibraryIngestion, files: list[tuple[str, str, bytes]]
) -> dict[str, str]:
    ids = {}
    for name, filename, body in files:
        document = await service.upload(OWNER, filename, body, title=name)
        ids[document["id"]] = name
    while await ingestion.sweep(limit=10):
        pass
    overview = await service.overview(OWNER)
    failed = [d["title"] for d in overview["documents"] if d["latest"]["status"] != "READY"]
    if failed:
        raise SystemExit(f"Documents did not index: {failed}")
    return ids


async def passages(db: Database) -> dict[str, list[str]]:
    by_document: dict[str, list[str]] = {}
    async with db.transaction() as cx:
        rows = await (
            await cx.execute(
                "SELECT d.title, c.body FROM pii.library_chunks c JOIN pii.library_documents d "
                "USING (tenant_scope, owner_scope, document_id) "
                "WHERE c.version=d.current_version ORDER BY d.title, c.chunk_no"
            )
        ).fetchall()
    for row in rows:
        by_document.setdefault(row["title"], []).append(normal(row["body"]))
    return by_document


def score(case: dict[str, Any], results: list[dict[str, Any]], names: dict[str, str]) -> int | None:
    evidence = [normal(e) for e in case["evidence"]]
    for rank, hit in enumerate(results, 1):
        if names.get(hit["document_id"]) == case["document"] and any(
            e in normal(hit["text"]) for e in evidence
        ):
            return rank
    return None


async def diagnose(
    repository: PostgresLibrary, embedder: Any, case: dict[str, Any], names: dict[str, str]
) -> dict[str, Any]:
    """For a miss: the evidence passage's rank in each half of the search, of 200."""
    query = case["question"]
    found = await repository.search(
        OWNER,
        text=query,
        vector=embedder.embed_query(query),
        model=embedder.model,
        model_revision=embedder.model_revision,
        collection_id=None,
        document_ids=None,
        candidates=200,
    )
    evidence = [normal(e) for e in case["evidence"]]

    def rank(rows: list[dict[str, Any]]) -> int | None:
        for number, row in enumerate(rows, 1):
            if names.get(row["document_id"]) == case["document"] and any(
                e in normal(row["body"]) for e in evidence
            ):
                return number
        return None

    return {"keyword_rank": rank(found["keyword"]), "meaning_rank": rank(found["meaning"])}


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"cases": 0}
    ranks = [r["rank"] for r in rows]
    out: dict[str, Any] = {"cases": len(rows)}
    for k in CUTOFFS:
        out[f"hit@{k}"] = round(sum(1 for r in ranks if r is not None and r <= k) / len(rows), 3)
    out["mrr@20"] = round(sum(1 / r for r in ranks if r is not None) / len(rows), 3)
    out["in_writer_context"] = round(sum(1 for r in rows if r["in_writer_context"]) / len(rows), 3)
    out["writer_context_characters"] = round(
        sum(r["writer_context_characters"] for r in rows) / len(rows)
    )
    return out


async def evaluate(
    dsn: str, partition: str, label: str, out_dir: Path, local: Path | None
) -> dict[str, Any]:
    entries, digest = corpus()
    files = [(e["name"], *render(e)) for e in entries]
    formats = {e["name"]: e["format"] for e in entries}
    cases = load_cases(HERE / "cases" / f"{partition}.jsonl")
    if local is not None:
        # Optional private documents (never committed): local/<files> plus local/cases.jsonl.
        for path in sorted(local.iterdir()):
            if path.is_file() and path.suffix.lower() in (".pdf", ".docx", ".pptx", ".md", ".txt"):
                files.append((path.stem, path.name, path.read_bytes()))
                formats[path.stem] = "local-" + path.suffix.lower().lstrip(".")
        if (local / "cases.jsonl").exists():
            cases += load_cases(local / "cases.jsonl")
    name = "pii_retrieval_eval_" + uuid4().hex
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as admin:
        await admin.execute(SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name)))
        try:
            db = Database(make_conninfo(dsn, dbname=name))
            await migrate_database(db, migrations_directory=ROOT / "migrations")
            embedder = BgeOnnxEmbedder.configured()
            repository = PostgresLibrary(db)
            reranker = (
                None
                if os.environ.get("PIB_LIBRARY_RERANKER") == "off"
                else (CrossEncoderReranker.configured())
            )
            service = LibraryService(
                repository, embedder=embedder, telemetry=Telemetry(), reranker=reranker
            )
            ingestion = LibraryIngestion(repository, embedder, Telemetry())
            started = time.monotonic()
            names = await index(service, ingestion, files)
            index_seconds = round(time.monotonic() - started, 1)
            chunks = await passages(db)
            rows, absent, invalid = [], [], []
            for case in cases:
                found = await service.search(
                    OWNER, {"query": case["question"], "limit": MAX_RESULTS}
                )
                results = found["results"]
                if case["kind"] == "absent":
                    absent.append({"id": case["id"], "returned_top8": len(results[:SENT_TO_MODEL])})
                    continue
                document = chunks.get(case["document"], [])
                evidence = [normal(e) for e in case["evidence"]]
                if not any(e in " ".join(document) for e in evidence):
                    invalid.append(case["id"])  # Evidence must exist in the extracted text.
                    continue
                rank = score(case, results, names)
                # What the answer writer actually receives: found passages and neighbours.
                context = await service.context(OWNER, results, SENT_TO_MODEL)
                in_context = any(
                    names.get(c["document_id"]) == case["document"]
                    and any(e in normal(c["text"]) for e in evidence)
                    for c in context
                )
                context_characters = sum(len(c["text"]) for c in context)
                rows.append(
                    {
                        "id": case["id"],
                        "document": case["document"],
                        "format": formats.get(case["document"], "?"),
                        "kind": case["kind"],
                        "rank": rank,
                        "in_writer_context": in_context,
                        "writer_context_characters": context_characters,
                        # Evidence cut across passages cannot be found whole by any ranking.
                        "split": not any(e in c for c in document for e in evidence),
                        "top_document": names.get(results[0]["document_id"]) if results else None,
                        "diagnosis": None
                        if rank is not None and rank <= SENT_TO_MODEL
                        else await diagnose(repository, embedder, case, names),
                    }
                )
        finally:
            await admin.execute(
                SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
            )
    report = {
        "eval_version": EVAL_VERSION,
        "label": label,
        "partition": partition,
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "versions": {
            "chunker": CHUNKER_VERSION,
            "search": SEARCH_VERSION,
            "embedding_model": embedder.model,
            "embedding_revision": embedder.model_revision,
            "reranker": reranker.model if reranker else None,
            "reranker_revision": reranker.model_revision if reranker else None,
            "rerank": f"{RERANK_MODE}@{RERANK_CANDIDATES}" if reranker else None,
        },
        "corpus_digest": digest,
        "cases_digest": hashlib.sha256(
            (HERE / "cases" / f"{partition}.jsonl").read_bytes()
        ).hexdigest(),
        "local_documents_included": local is not None,
        "index_seconds": index_seconds,
        "passages": {k: len(v) for k, v in sorted(chunks.items())},
        "overall": summarise(rows),
        "by_kind": {
            k: summarise([r for r in rows if r["kind"] == k])
            for k in sorted({r["kind"] for r in rows})
        },
        "by_format": {
            f: summarise([r for r in rows if r["format"] == f])
            for f in sorted({r["format"] for r in rows})
        },
        "evidence_split_across_passages": sorted(r["id"] for r in rows if r["split"]),
        "missed_top8": sorted(
            r["id"] for r in rows if r["rank"] is None or r["rank"] > SENT_TO_MODEL
        ),
        "missed_writer_context": sorted(r["id"] for r in rows if not r["in_writer_context"]),
        "invalid_cases": invalid,
        "absent_questions": absent,
        "cases": rows,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "-local" if local is not None else ""
    (out_dir / f"{label}-{partition}{suffix}.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def print_report(report: dict[str, Any]) -> None:
    def line(name: str, s: dict[str, Any]) -> str:
        if not s.get("cases"):
            return f"  {name:<28} -"
        return (
            f"  {name:<28} n={s['cases']:<3} hit@1 {s['hit@1']:.2f}  hit@3 {s['hit@3']:.2f}  "
            f"hit@8 {s['hit@8']:.2f}  hit@20 {s['hit@20']:.2f}  mrr {s['mrr@20']:.2f}  "
            f"writer {s['in_writer_context']:.2f} ({s['writer_context_characters']} chars)"
        )

    print(f"\n{report['label']} / {report['partition']}  {report['versions']}")
    print(
        f"indexed {sum(report['passages'].values())} passages in "
        f"{report['index_seconds']} s: {report['passages']}"
    )
    print(line("overall", report["overall"]))
    for group in ("by_kind", "by_format"):
        for name, s in report[group].items():
            print(line(name, s))
    print("missed top 8:", ", ".join(report["missed_top8"]) or "none")
    print("not in writer context:", ", ".join(report["missed_writer_context"]) or "none")
    for row in report["cases"]:
        if row["diagnosis"]:
            print(f"  {row['id']}: rank {row['rank']}, ranks of 200 by half {row['diagnosis']}")
    print(
        "evidence split across passages:",
        ", ".join(report["evidence_split_across_passages"]) or "none",
    )
    if report["invalid_cases"]:
        print("INVALID cases (evidence not in extracted text):", ", ".join(report["invalid_cases"]))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--dsn", required=True, help="Disposable PostgreSQL server (superuser)")
    parser.add_argument("--label", required=True, help="Name for this measurement, e.g. baseline")
    parser.add_argument("--partition", choices=("development", "holdout"), default="development")
    parser.add_argument(
        "--confirm-holdout", action="store_true", help="Required for the held-back set"
    )
    parser.add_argument(
        "--local", type=Path, help="Optional folder of private documents and cases.jsonl"
    )
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    if args.partition == "holdout" and not args.confirm_holdout:
        raise SystemExit(
            "The held-back set is for checkpoint measurements only; pass --confirm-holdout."
        )
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", args.label):
        raise SystemExit("Label: lowercase letters, digits and hyphens.")
    report = asyncio.run(evaluate(args.dsn, args.partition, args.label, args.out, args.local))
    print_report(report)


if __name__ == "__main__":
    main()
