"""Cited answers on PostgreSQL: storage, owner scope, deletion and content-free traces.

Real search, storage and trace store; a deterministic stand-in embedder and a
scripted model (no provider call). This is control-path evidence, not answer quality.
"""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.library_answers import LibraryAnswers
from pib.application.models import ProductError
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal
from pib.model.content_free_trace import ContentFreeTraceSink
from pib.model.execution_trace import ExecutionTraceService, trace
from pib.model.models import ModelResponse, ModelUsage
from tests.integration.test_library_ingestion_postgres import HashEmbedder, Telemetry
from tests.library_fixtures import make_docx

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")
OWNER = Principal(user_id="synthetic-answer-owner", tenant_id="synthetic-tenant", roles=("ADMIN",))
OTHER = Principal(user_id="synthetic-answer-other", tenant_id="synthetic-tenant")
SECRET = "Customers churn when the renewal price rises above ten percent."


class QuotingModel:
    """Writer cites passage 1; checker quotes it verbatim. Emits a request artifact
    exactly as a real adapter does, so the trace path is exercised."""

    def __init__(self):
        self.calls = 0

    async def generate(self, request, output_type):
        self.calls += 1
        await trace("REQUEST", artifact=request.input_json.encode(), provider="openai")
        value = json.loads(request.input_json)
        if "question" in value:
            output = {
                "status": "ANSWERED",
                "sentences": [
                    {"text": "Renewal price rises drive churn.", "citations": [1]},
                    {"text": "Prices always rise.", "citations": [1]},
                ],
            }
        else:
            quote = value["passages"][0]["text"].split(". ")[0][-40:]
            output = {
                "verdicts": [
                    {
                        "sentence": 1,
                        "verdict": "SUPPORTED",
                        "reason": "NONE",
                        "quotes": [{"passage": 1, "quote": quote}],
                    },
                    {"sentence": 2, "verdict": "UNSUPPORTED", "reason": "OVERSTATED", "quotes": []},
                ]
            }
        await trace("RESPONSE", artifact=json.dumps(output).encode())
        return ModelResponse(
            output=output,
            provider="openai",
            model="gpt-6-sol",
            usage=ModelUsage(input_tokens=800, output_tokens=60),
        )


def test_answers_are_stored_owner_scoped_survive_deletion_and_trace_no_text():
    async def scenario():
        assert DSN
        name = "pii_library_answer_tests_" + uuid4().hex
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
                telemetry = Telemetry()
                embedder = HashEmbedder()
                library = LibraryService(
                    repository, embedder=embedder, telemetry=telemetry, min_meaning_similarity=0.3
                )
                sink = PostgresExecutionTrace(owner_db)
                setting = await sink.settings(OWNER)
                if not setting["enabled"]:
                    await sink.settings(
                        OWNER, {"enabled": True, "expected_version": setting["version"]}
                    )
                model = QuotingModel()
                answers = LibraryAnswers(
                    repository,
                    library,
                    model,
                    telemetry,
                    configuration_version="openai:gpt-6-sol",
                    input_token_price_usd=0.000002,
                    output_token_price_usd=0.00001,
                    trace_service=ExecutionTraceService(
                        ContentFreeTraceSink(sink, "LIBRARY_DOCUMENT_TEXT")
                    ),
                )
                document = await library.upload(
                    OWNER,
                    "pricing.docx",
                    make_docx([("Heading1", "Pricing"), (None, SECRET)]),
                )
                await LibraryIngestion(repository, embedder, telemetry).sweep()

                view = await answers.ask(OWNER, {"question": "customers churn renewal price rises"})
                assert view["outcome"] == "ANSWERED", view
                assert view["answer"] == "Renewal price rises drive churn."
                # The removed draft sentence is kept with the answer, with its reason.
                removed = [{"text": "Prices always rise.", "reason": "OVERSTATED"}]
                assert view["removed"] == removed
                assert (await answers.read(OWNER, view["id"]))["removed"] == removed
                (citation,) = view["citations"]
                assert citation["document_id"] == document["id"] and not citation["deleted"]
                assert citation["quote"] in SECRET
                assert view["cost"]["status"] == "KNOWN"
                assert view["cost"]["usd"] == pytest.approx(2 * (800 * 2e-6 + 60 * 1e-5))
                assert model.calls == 2

                # Another owner sees nothing and cannot follow up on it.
                assert (await answers.history(OTHER))["answers"] == []
                with pytest.raises(ProductError, match="NOT_FOUND"):
                    await answers.read(OTHER, view["id"])
                with pytest.raises(ProductError, match="NOT_FOUND"):
                    await answers.ask(OTHER, {"question": "and?", "previous_answer_id": view["id"]})

                # Nothing in the library for this question: honest, free NOT_FOUND.
                empty = await answers.ask(OWNER, {"question": "zebra quantum"})
                assert empty["outcome"] == "NOT_FOUND" and empty["cost"]["status"] == "NONE"
                assert model.calls == 2

                # Traces show both calls with versions and usage, but no document text.
                async with owner_db.transaction() as cx:
                    invocations = await (
                        await cx.execute(
                            "SELECT trace_id, prompt_version, execution_kind FROM "
                            "pii.llm_trace_invocations WHERE runtime_run_ref=%s",
                            ("library-answer:" + view["id"],),
                        )
                    ).fetchall()
                    events = await (
                        await cx.execute(
                            "SELECT e.event FROM pii.llm_trace_events e JOIN "
                            "pii.llm_trace_invocations i USING (trace_id) "
                            "WHERE i.runtime_run_ref=%s",
                            ("library-answer:" + view["id"],),
                        )
                    ).fetchall()
                    payloads = await (
                        await cx.execute(
                            "SELECT count(*) AS n FROM pii.llm_trace_payloads p JOIN "
                            "pii.llm_trace_events e ON e.id=p.event_id JOIN "
                            "pii.llm_trace_invocations i USING (trace_id) "
                            "WHERE i.runtime_run_ref LIKE 'library-answer:%%'"
                        )
                    ).fetchone()
                assert sorted(r["prompt_version"] for r in invocations) == [
                    "library-answer-checker-v0.1",
                    "library-answer-writer-v0.2",
                ]
                assert {r["execution_kind"] for r in invocations} == {"APPLICATION"}
                assert payloads["n"] == 0
                assert len(events) == 4
                assert {e["event"]["capture_status"] for e in events} == {"WITHHELD_BY_POLICY"}
                assert "churn" not in json.dumps([e["event"] for e in events]).lower()

                # Deleting the document removes the quote; the answer says so.
                await library.delete(OWNER, document["id"])
                after = await answers.read(OWNER, view["id"])
                assert after["citations"] == [{"number": 1, "deleted": True}]
                assert after["answer"] == view["answer"]

                # Deleting an answer removes it from history.
                await answers.delete(OWNER, view["id"])
                assert [a["id"] for a in (await answers.history(OWNER))["answers"]] == [empty["id"]]
                # History carries each question's scope for the recent-questions list.
                assert (await answers.history(OWNER))["answers"][0]["scope"] == {}
                recorded = repr([e.model_dump() for e in telemetry.events])
                assert "churn" not in recorded.lower()
            finally:
                await admin.execute(
                    SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(Identifier(name))
                )

    asyncio.run(scenario())
