"""Real PostgreSQL consumption, canonical boundary and durable operation replay."""

import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.models import TrackingRecord
from pib.application.personalization import AuthorizedPersonalization
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fail
from tests.runtime.support import TestLearningPrivacy, TestRestoreFence
from tests.runtime.support import TestModel as PlumbingModel

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


@pytest.mark.parametrize("revoke", [False, True, "retry", "crash"])
def test_task_bound_agent_consumption_and_revocation(revoke):
    class Authority:
        async def authorize(self, request):
            return AuthorizationDecision(
                allowed=request.principal.user_id.startswith("runtime-test:"),
                policy_version="synthetic",
                reason_code="FIXTURE",
            )

    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        identity = uuid4().hex
        p = Principal(user_id="runtime-test:" + identity)
        repo, tracking = PostgresUserKnowledgeRepository(db), PostgresTrackingRepository(db)
        await repo.set_controls(p, learning=True, personalization=True)
        await repo.commit(
            p,
            narrative_id="style",
            prose="May prefer short summaries; uncertain.",
            basis="INFERRED",
            expected_version=None,
            idempotency_key="seed",
        )
        versions = deployed_versions("test", "test")
        start = StartRequest(
            agent_run_id="run:" + identity,
            principal=p,
            agent_definition=versions.agent_definition,
            idempotency_key="start",
            versions=versions,
            limits=ResourceLimits(),
            input={
                "conversation_id": "conversation:" + identity,
                "latest_user_input": {
                    "kind": "NATURAL_LANGUAGE",
                    "evidence_ref": "turn:current",
                    "original_expression": "Explain once how rainbows form.",
                },
            },
        )
        task = TrackingRecord(id="task:" + identity, start=start, created_at=datetime.now(UTC))
        await tracking.create(task)
        assert await tracking.task_for_run(p, start.agent_run_id) == task.id
        assert await tracking.task_for_run(Principal(user_id="other"), start.agent_run_id) is None
        authority = Authority()
        port = AuthorizedPersonalization(
            AuthorizedKnowledgeCapability(
                UserUnderstandingService(repo, TestLearningPrivacy()),
                authority,
                TestRestoreFence(),
                TrackingTaskScope(tracking),
            )
        )

        class Provider(PlumbingModel):
            calls = 0

            async def generate(self, request, output_type):
                self.calls += 1
                payload = json.loads(request.input_json)
                assert payload["advisory_personalization"]["narratives"][0]["basis"] == "INFERRED"
                assert payload["evidence"] == []
                result = await super().generate(request, output_type)
                if revoke in (True, "retry"):
                    await repo.delete(p, "style")
                    if revoke == "retry":
                        raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
                return result

        provider = Provider(db)
        app = compose_durable(
            database=db,
            model=provider,
            authorization=authority,
            versions=versions,
            personalization=port,
            personalization_task=tracking.task_for_run,
        )
        await app.service.start(start)
        if revoke == "crash":
            original_step = app.service.execution.step

            async def crash_after_step(record):
                await original_step(record)
                raise RuntimeError("simulated lost step checkpoint")

            app.service.execution.step = crash_after_step
            with pytest.raises(RuntimeError, match="lost step checkpoint"):
                await app.service.advance(start.agent_run_id)
            app.service.execution.step = original_step
        denied = revoke in (True, "retry")
        result = await app.service.advance(start.agent_run_id)
        if not denied:
            # The reviewed proposal is durable before a separate canonical commit.
            # Replay after the lost checkpoint must reuse the two model receipts.
            assert result["status"] == "RUNNING"
            assert provider.calls == 2
            async with db.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT count(*) AS count FROM pii.canonical_versions "
                        "WHERE conversation_id=%s",
                        (start.input["conversation_id"],),
                    )
                ).fetchone()
                assert row["count"] == 0
            result = await app.service.advance(start.agent_run_id)
        assert result["status"] == ("FAILED" if denied else "COMPLETED")
        assert provider.calls == (1 if denied else 2)
        await app.service.advance(start.agent_run_id)
        assert provider.calls == (1 if denied else 2)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS count FROM pii.canonical_versions WHERE conversation_id=%s",
                    (start.input["conversation_id"],),
                )
            ).fetchone()
            assert row["count"] == (0 if denied else 1)
            operations = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s",
                    (start.agent_run_id,),
                )
            ).fetchall()
            for operation in operations:
                serialized = json.dumps(operation["record"])
                # Model requests are fingerprinted, not retained with private prose.
                assert "May prefer short summaries" not in serialized
                assert "ADVISORY_ONLY" not in serialized

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())
