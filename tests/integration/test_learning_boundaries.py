"""Deterministic learning through real application/Runtime/persistence boundaries."""

import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION
from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    KnowledgeContextRequest,
    TrackingTaskScope,
)
from pib.application.models import TrackingRecord
from pib.application.user_knowledge_learning import NarrativeProposal
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.user_understanding import compose_learning_runtime, learning_versions
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.models import ResourceLimits, StartRequest
from tests.runtime.support import TestAuthorization, TestLearningPrivacy, TestRestoreFence

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


class Fixed:
    def __init__(self, outputs=()):
        self.outputs = outputs
        self.calls = 0

    async def evaluate(self, principal, signal):
        self.calls += 1
        return self.outputs


class DenyPrivacy:
    async def permit_narrative(self, principal, prose):
        return False


@pytest.mark.parametrize(
    "outcome", ["NO_CHANGE", "FIDELITY_REJECTED", "FIDELITY_REVISION_REQUIRED", "PRIVACY_DENIED"]
)
def test_review_nochange_and_privacy_never_publish_unapproved_content(outcome):
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        identity = uuid4().hex
        p = Principal(user_id="runtime-test:" + identity)
        repo = PostgresUserKnowledgeRepository(db)
        await repo.set_controls(p, learning=True, personalization=True)
        gen = await repo.generation(p)
        await PostgresLearningEvidence(db).append(
            p,
            ref="e",
            sanitized_excerpt="Synthetic permitted observation",
            source_ref="synthetic",
            expected_generation=gen,
        )
        outputs = (
            ()
            if outcome == "NO_CHANGE"
            else (
                NarrativeProposal(
                    "n",
                    "Synthetic private narrative",
                    None,
                    fidelity_accepted=outcome != "FIDELITY_REJECTED",
                    review_outcome="REVISE" if outcome == "FIDELITY_REVISION_REQUIRED" else "PASS",
                ),
            )
        )
        semantics = Fixed(outputs)
        runtime = compose_learning_runtime(
            database=db,
            semantics=semantics,
            privacy=DenyPrivacy() if outcome == "PRIVACY_DENIED" else TestLearningPrivacy(),
            restore_fence=TestRestoreFence(),
            authorization=TestAuthorization(),
            telemetry=PostgresTelemetry(DSN),
            versions=learning_versions(),
        )
        start = StartRequest(
            agent_run_id="run:" + identity,
            principal=p,
            agent_definition="knowledge-learning-v0.1",
            idempotency_key="start",
            input={
                "event_ref": "event:" + identity,
                "evidence_refs": ["e"],
                "mode": "REFLECTIVE",
                "expected_generation": gen,
                "cursor_ref": "cursor",
            },
            versions=learning_versions(),
            limits=ResourceLimits(),
        )
        await runtime.service.start(start)
        result = await runtime.service.advance(start.agent_run_id)
        assert result["status"] == ("FAILED" if outcome == "PRIVACY_DENIED" else "COMPLETED")
        assert await repo.list_active(p) == ()
        assert semantics.calls == 1
        await runtime.service.advance(start.agent_run_id)
        assert semantics.calls == 1
        async with db.transaction() as cx:
            if outcome == "PRIVACY_DENIED":
                row = await (
                    await cx.execute(
                        "SELECT record->'result' AS result FROM pii.operations WHERE run_id=%s",
                        (start.agent_run_id,),
                    )
                ).fetchone()
                assert row["result"] is None
            checkpoint = await (
                await cx.execute(
                    "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchone()
            if outcome in {"NO_CHANGE", "FIDELITY_REJECTED"}:
                assert checkpoint["cursor_ref"] == "cursor"
            else:
                assert checkpoint is None

    run(exercise())


def test_management_and_task_scoped_retrieval_use_postgres_application_boundary():
    class Allow:
        async def authorize(self, request):
            return AuthorizationDecision(allowed=True, policy_version="mock", reason_code="MOCK")

    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        p = Principal(user_id="synthetic:" + uuid4().hex)
        repo, tracking = PostgresUserKnowledgeRepository(db), PostgresTrackingRepository(db)
        semantics = Fixed(
            (NarrativeProposal("n", "Prefers primary sources", None, fidelity_accepted=True),)
        )
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo, TestLearningPrivacy()),
            Allow(),
            TestRestoreFence(),
            TrackingTaskScope(tracking),
            semantics,
        )
        assert not (await repo.controls(p)).learning_enabled
        result = await capability.correct(
            p,
            statement="Please remember my source preference",
            expected_generation=0,
            idempotency_key="explicit",
        )
        assert (
            await capability.correct(
                p,
                statement="Please remember my source preference",
                expected_generation=0,
                idempotency_key="explicit",
            )
            == result
        )
        assert semantics.calls == 1
        start = StartRequest(
            agent_run_id="run:" + uuid4().hex,
            principal=p,
            agent_definition=AGENT_VERSION,
            idempotency_key="start",
            input={},
            versions=learning_versions(),
            limits=ResourceLimits(),
        )
        task = TrackingRecord(id="task:" + uuid4().hex, start=start, created_at=datetime.now(UTC))
        await tracking.create(task)
        await capability.set_controls(p, learning=False, personalization=True)
        request = KnowledgeContextRequest(task.id, "intent_formation", ("n",))
        context = await capability.retrieve(p, request)
        assert context.outcome == "AVAILABLE" and context.narratives == result
        discovered = await capability.retrieve(
            p, KnowledgeContextRequest(task.id, "intent_formation")
        )
        assert discovered.narratives == result
        assert (
            await capability.retrieve(Principal(user_id="other"), request)
        ).outcome == "UNAVAILABLE"
        assert await capability.revalidate(p, task.id, context.generation, context.snapshot_ref)
        deletion = await capability.delete(p, "n")
        assert deletion.logically_revoked and deletion.backup_purge == "UNVERIFIED"
        assert not await capability.revalidate(p, task.id, context.generation, context.snapshot_ref)
        assert (await capability.retrieve(p, request)).outcome == "EMPTY"

    run(exercise())
