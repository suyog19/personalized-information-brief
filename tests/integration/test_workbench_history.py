"""Actual PostgreSQL transcript ordering, owner scope and retention filtering."""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import Principal
from tests.presentation_support import run

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def test_history_uses_only_retained_original_dialogue_in_order():
    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        owner = Principal(user_id="workbench-test:" + uuid4().hex)
        record = ApplicationOrchestrator(None, deployed_versions("test", "test")).create_record(
            owner, "original"
        )
        conversation, scope = record.start.input["conversation_id"], owner_scope(owner)
        now = datetime.now(UTC)
        async with database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,"
                "record,workflow_id,updated_at) "
                "VALUES(%s,%s,%s,9,'COMPLETED',%s,%s,%s)",
                (
                    record.start.agent_run_id,
                    scope,
                    conversation,
                    Jsonb({"agent_definition": record.start.agent_definition}),
                    uuid4().hex,
                    now,
                ),
            )
            for ref, text, role, time, row_scope in [
                (
                    "original",
                    "Keep my wording.\nSecond line.",
                    "user",
                    now - timedelta(minutes=2),
                    scope,
                ),
                ("response", "India; Europe", "user", now - timedelta(minutes=1), scope),
                ("old", "EXPIRED TEXT", "user", now - timedelta(days=31), scope),
                ("unknown", "UNKNOWN AGE TEXT", "user", None, scope),
                ("future", "LATER VERSION TEXT", "user", now + timedelta(minutes=1), scope),
                ("context", "UNAPPROVED CONTEXT", "context", now - timedelta(minutes=1), scope),
                ("revoked", "REVOKED TEXT", "user", now - timedelta(minutes=1), scope),
                ("foreign", "FOREIGN TEXT", "user", now - timedelta(minutes=1), "other:" + scope),
            ]:
                await cx.execute(
                    "INSERT INTO pii.evidence(owner_scope,evidence_ref,conversation_id,"
                    "body,metadata,created_at) "
                    "VALUES(%s,%s,%s,%s,'{}',%s)",
                    (
                        row_scope,
                        ref,
                        conversation,
                        Jsonb({"role": role, "original_expression": text}),
                        time,
                    ),
                )
            await cx.execute(
                "INSERT INTO pii.evidence_revocations(owner_scope,evidence_ref,kind) "
                "VALUES(%s,'revoked','evidence')",
                (scope,),
            )
            await cx.execute(
                "INSERT INTO pii.interactions VALUES(%s,%s,'ANSWERED',%s)",
                (
                    "question:" + uuid4().hex,
                    record.start.agent_run_id,
                    Jsonb(
                        {
                            "response_evidence_ref": "response",
                            "request": {
                                "payload": {
                                    "question": "Which regions?",
                                    "candidate_refs": ["UNAPPROVED CONTEXT"],
                                    "private_reasoning": "NEVER EXPOSE",
                                }
                            },
                        }
                    ),
                ),
            )
        history = await PostgresConversationHistory(Database(DSN)).read(record)
        assert [turn.text for turn in history.turns] == [
            "Keep my wording.\nSecond line.",
            "Which regions?",
            "India; Europe",
        ]
        assert [turn.role for turn in history.turns] == ["user", "assistant", "user"]
        assert history.turns[1].recorded_at is None
        assert history.status == "PARTIAL"
        assert "NEVER EXPOSE" not in history.model_dump_json()
        foreign = record.model_copy(
            update={
                "start": record.start.model_copy(update={"principal": Principal(user_id="foreign")})
            }
        )
        assert (await PostgresConversationHistory(database).read(foreign)).status == "UNAVAILABLE"

    run(exercise())
