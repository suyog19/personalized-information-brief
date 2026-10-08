"""Synthetic controlled-retention tests against real PostgreSQL and Runtime."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION
from pib.application.models import TrackingRecord
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.persistence.models import ConversationEvidence, EvidenceKind, EvidenceMetadata
from pib.runtime.models import ResourceLimits, RunStatus, StartRequest
from tests.runtime.support import application

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


class Allow:
    async def authorize(self, request):
        return AuthorizationDecision(allowed=True, policy_version="test", reason_code="TEST_ONLY")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.mark.parametrize("status", ["CREATED", "RUNNING", "WAITING_FOR_USER", "COMPLETED"])
def test_expired_conversation_cancels_active_work_before_purge_and_preserves_canonical(status):
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        identity = uuid4().hex
        p = Principal(user_id="runtime-test:" + identity)
        conversation, ref = "conversation:" + identity, "evidence:" + identity
        expression = "clarify" if status == "WAITING_FOR_USER" else "direct"
        evidence = ConversationEvidence(
            evidence_ref=ref,
            conversation_id=conversation,
            role="user",
            original_expression=expression,
        )
        metadata = EvidenceMetadata(
            evidence_ref=ref,
            owner_user_id=p.user_id,
            conversation_id=conversation,
            kind=EvidenceKind.USER_EXPRESSION,
            immutable=True,
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO "
                "pii.evidence(owner_scope,evidence_ref,conversation_id,body,"
                "metadata,created_at) VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    owner_scope(p),
                    ref,
                    conversation,
                    Jsonb(evidence.model_dump(mode="json")),
                    Jsonb(metadata.model_dump(mode="json")),
                    datetime.now(UTC) - timedelta(days=31),
                ),
            )
        app = application(DSN)
        start = StartRequest(
            agent_run_id="run:" + identity,
            principal=p,
            agent_definition=AGENT_VERSION,
            idempotency_key="start",
            input={
                "conversation_id": conversation,
                "latest_user_input": {
                    "kind": "NATURAL_LANGUAGE",
                    "evidence_ref": ref,
                    "original_expression": expression,
                },
            },
            versions=deployed_versions("test", "test"),
            limits=ResourceLimits(),
        )
        await app.service.start(start)
        tracking = TrackingRecord(
            id="tracking:" + identity, start=start, created_at=datetime.now(UTC), admitted=True
        )
        await PostgresTrackingRepository(db).create(tracking)
        if status in {"WAITING_FOR_USER", "COMPLETED"}:
            for _ in range(10):
                result = await app.service.advance(start.agent_run_id)
                if result["status"] == status:
                    break
            assert result["status"] == status
        elif status == "RUNNING":
            record = await app.repository.get(p, start.agent_run_id)
            updated = record.model_copy(
                update={
                    "snapshot": record.snapshot.model_copy(
                        update={"status": RunStatus.RUNNING, "revision": 1}
                    )
                }
            )
            await app.repository.checkpoint(updated, 0)
        async with db.transaction() as cx:
            canonical_before = await (
                await cx.execute(
                    "SELECT body FROM pii.canonical_versions WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchall()
        lifecycle = PostgresEvidenceLifecycle(db, app.service, Allow())
        if status != "COMPLETED":
            async with db.transaction() as cx:
                blocked = await (
                    await cx.execute(
                        "SELECT pii.purge_expired_evidence(%s,%s) AS purged",
                        (owner_scope(p), "blocked"),
                    )
                ).fetchone()
                assert blocked["purged"] == 0
                assert await (
                    await cx.execute(
                        "SELECT 1 FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
                        (owner_scope(p), ref),
                    )
                ).fetchone()
        outcome = await lifecycle.expire(p, "expire")
        assert outcome.purged_records >= 1 and outcome.active_runs_remaining == 0
        assert outcome.backup_status == "UNVERIFIED"
        assert (await lifecycle.expire(p, "expire")).purged_records == outcome.purged_records
        record = await app.repository.get(p, start.agent_run_id)
        assert record.snapshot.status in {RunStatus.CANCELLED, RunStatus.COMPLETED}
        assert record.working_state == {}
        scrubbed = await PostgresTrackingRepository(db).get(p, tracking.id)
        assert scrubbed.start.input == {"conversation_id": conversation}
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
                    (owner_scope(p), ref),
                )
            ).fetchone()
            assert (
                canonical_before
                == await (
                    await cx.execute(
                        "SELECT body FROM pii.canonical_versions WHERE owner_scope=%s",
                        (owner_scope(p),),
                    )
                ).fetchall()
            )
        # Re-inserting a revoked evidence identity is blocked even when the raw
        # body remains in a stale caller or an old operation.
        with pytest.raises(PortError):
            await app.service.execution.prepare_start(start)
            from pib.adapters.postgres.evidence import PostgresConversationRepository

            await PostgresConversationRepository(db).append(p, evidence)

    run(exercise())


def test_immutable_guards_unknown_age_context_expiry_and_restore_gate():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        p = Principal(user_id="synthetic:" + uuid4().hex)
        scope = owner_scope(p)
        async with db.transaction() as cx:
            for ref, age in [("legacy", None), ("expired", datetime.now(UTC) - timedelta(days=31))]:
                await cx.execute(
                    "INSERT INTO "
                    "pii.context_evidence(owner_scope,evidence_ref,kind,body,"
                    "metadata,created_at) VALUES "
                    "(%s,%s,'PERSONAL_STATE','{}','{}',%s)",
                    (scope, ref, age),
                )
        for statement in [
            "UPDATE pii.context_evidence SET body='{}' WHERE owner_scope=%s",
            "DELETE FROM pii.context_evidence WHERE owner_scope=%s",
        ]:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(statement, (scope,))
        lifecycle = PostgresEvidenceLifecycle(db, application(DSN).service, Allow())
        report = await lifecycle.expire(p, "expire")
        assert report.purged_records == 1 and report.unknown_age_records == 1
        fence = PostgresRestoreFence(db, "unreconciled-restored-epoch")
        assert not await fence.verify()
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.knowledge_restore_gate VALUES(true,%s) ON "
                "CONFLICT(singleton) DO UPDATE SET epoch=EXCLUDED.epoch",
                ("synthetic-reconciled",),
            )
        assert await PostgresRestoreFence(db, "synthetic-reconciled").verify()
        assert not await fence.verify()
        async with db.transaction() as cx:
            await cx.execute("DELETE FROM pii.knowledge_restore_gate")

    run(exercise())


def test_orphan_admission_expiry_blocks_late_dispatch_and_unprivileged_purge():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        p = Principal(user_id="synthetic:" + uuid4().hex)
        start = StartRequest(
            agent_run_id="orphan:" + uuid4().hex,
            principal=p,
            agent_definition=AGENT_VERSION,
            idempotency_key="start",
            input={"conversation_id": "synthetic", "raw": "Synthetic conversation"},
            versions=deployed_versions("test", "test"),
            limits=ResourceLimits(),
        )
        tracking = TrackingRecord(
            id="tracking:" + uuid4().hex,
            start=start,
            created_at=datetime.now(UTC) - timedelta(days=31),
            admitted=True,
        )
        repository = PostgresTrackingRepository(db)
        await repository.create(tracking)
        app = application(DSN)
        await PostgresEvidenceLifecycle(db, app.service, Allow()).expire(p, "orphan-expiry")
        assert await repository.get(p, tracking.id) is None
        async with db.transaction() as cx:
            stored = await (
                await cx.execute(
                    "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s",
                    (tracking.id, owner_scope(p)),
                )
            ).fetchone()
        scrubbed = TrackingRecord.model_validate(stored["record"])
        assert scrubbed.removed_at is not None and scrubbed.removal_completed
        assert scrubbed.start.input == {"conversation_id": "synthetic"}
        with pytest.raises(PortError) as error:
            await app.repository.create(
                start,
                "synthetic",
                ConversationEvidence(
                    evidence_ref="synthetic",
                    conversation_id="synthetic",
                    role="user",
                    original_expression="Synthetic conversation",
                ),
                {},
            )
        assert error.value.error.code == "RUN_SOURCE_EXPIRED"
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pg_read_all_data")
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s)", (owner_scope(p), "denied")
                )

    run(exercise())
