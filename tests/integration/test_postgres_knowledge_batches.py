import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied, Narrative
from tests.knowledge_support import exercise_batches

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


def test_durable_batch_contract():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        await exercise_batches(
            PostgresUserKnowledgeRepository(db), Principal(user_id="synthetic:" + uuid4().hex)
        )

    run(exercise())


def test_authorized_evidence_expiry_revocation_and_concurrent_batch_commits():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        p = Principal(user_id="synthetic:" + uuid4().hex)
        repo = PostgresUserKnowledgeRepository(db)
        evidence = PostgresLearningEvidence(db)
        await repo.set_controls(p, learning=True, personalization=True)
        gen = await repo.generation(p)
        await evidence.append(
            p,
            ref="e",
            sanitized_excerpt="Likes astronomy",
            source_ref="synthetic",
            expected_generation=gen,
        )
        with pytest.raises(KnowledgeDenied):
            await evidence.resolve(Principal(user_id="other"), ("e",))

        async def commit(key):
            try:
                await repo.commit_batch(
                    p,
                    changes=(
                        KnowledgeChange(
                            "CREATE",
                            proposed=(Narrative(key, 1, "Likes astronomy", evidence_refs=("e",)),),
                        ),
                    ),
                    expected_generation=gen,
                    idempotency_key=key,
                )
                return "COMMITTED"
            except KnowledgeConflict:
                return "CONFLICT"

        outcomes = await asyncio.gather(*(commit(str(i)) for i in range(6)))
        assert outcomes.count("COMMITTED") == 1 and outcomes.count("CONFLICT") == 5
        await repo.delete(p, "unrelated")
        with pytest.raises(KnowledgeDenied):
            await evidence.append(
                p,
                ref="new-id-for-old-source",
                sanitized_excerpt="Likes astronomy",
                source_ref="synthetic",
                expected_generation=await repo.generation(p),
            )
        with pytest.raises(KnowledgeDenied):
            await evidence.resolve(p, ("e",))
        with pytest.raises(KnowledgeDenied):
            await repo.commit_batch(
                p,
                changes=(
                    KnowledgeChange(
                        "CREATE", proposed=(Narrative("new", 1, "Relearned", evidence_refs=("e",)),)
                    ),
                ),
                expected_generation=await repo.generation(p),
                idempotency_key="late",
            )

    run(exercise())


def test_source_age_checks_and_atomic_reflection_checkpoint():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        p = Principal(user_id="synthetic:" + uuid4().hex)
        repo, evidence = PostgresUserKnowledgeRepository(db), PostgresLearningEvidence(db)
        await repo.set_controls(p, learning=True, personalization=True)
        gen = await repo.generation(p)
        async with db.transaction() as cx:
            for ref, age in [("legacy", None), ("aged", datetime.now(UTC) - timedelta(days=31))]:
                await cx.execute(
                    "INSERT INTO pii.evidence(owner_scope,evidence_ref,conversation_id,"
                    "body,metadata,created_at) VALUES(%s,%s,'synthetic','{}','{}',%s)",
                    (owner_scope(p), ref, age),
                )
            await cx.execute(
                "INSERT INTO pii.evidence_revocations(owner_scope,evidence_ref,kind) "
                "VALUES(%s,'revoked','evidence')",
                (owner_scope(p),),
            )
        for ref in ["legacy", "aged", "revoked"]:
            with pytest.raises(KnowledgeDenied):
                await evidence.append(
                    p,
                    ref="new:" + ref,
                    sanitized_excerpt="Synthetic preference",
                    source_ref=ref,
                    expected_generation=gen,
                    source_occurred_at=datetime.now(UTC),
                )
        for timestamp in [
            datetime.now(UTC) - timedelta(days=31),
            datetime.now(UTC) + timedelta(days=1),
        ]:
            with pytest.raises(KnowledgeDenied):
                await evidence.append(
                    p,
                    ref="expired-source",
                    sanitized_excerpt="Synthetic preference",
                    source_ref="old",
                    expected_generation=gen,
                    source_occurred_at=timestamp,
                )
        await repo.commit_batch(
            p,
            changes=(),
            expected_generation=gen,
            idempotency_key="first",
            reflection_cursor_ref="cursor:1",
        )
        with pytest.raises(KnowledgeConflict):
            await repo.commit_batch(
                p,
                changes=(
                    KnowledgeChange("CREATE", proposed=(Narrative("never", 1, "Synthetic"),)),
                ),
                expected_generation=await repo.generation(p),
                idempotency_key="stale",
                reflection_cursor_ref="cursor:2",
                reflection_checkpoint_ref="wrong",
            )
        assert not await repo.list_active(p)
        await evidence.finish(p, "first", "digest:1", "NO_CHANGE", "cursor:1")
        await evidence.finish(p, "second", "digest:2", "NO_CHANGE", "cursor:2", "cursor:1")
        await evidence.finish(p, "first", "digest:1", "NO_CHANGE", "cursor:1")
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchone()
            assert row["cursor_ref"] == "cursor:2"

    run(exercise())
