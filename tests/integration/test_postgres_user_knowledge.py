"""PostgreSQL integration for owner-scoped user understanding; no model calls."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def test_knowledge_persists_and_isolation_deletion_fence():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        repo = PostgresUserKnowledgeRepository(db)
        p = Principal(user_id="uup-" + uuid4().hex, tenant_id="tenant-a")
        outsider = Principal(user_id=p.user_id, tenant_id="tenant-b")
        assert not (await repo.controls(p)).learning_enabled
        with pytest.raises(KnowledgeDenied):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Interest in astronomy",
                expected_version=None,
                idempotency_key="evt",
            )
        await repo.set_controls(p, learning=True, personalization=True)
        gen = await repo.generation(p)
        saved = await repo.commit(
            p,
            narrative_id="n",
            prose="Interest in astronomy",
            expected_version=None,
            idempotency_key="evt",
            expected_generation=gen,
        )
        assert saved.version == 1
        assert (await repo.list_active(p))[0] == saved
        assert await repo.list_active(outsider) == ()
        assert not await repo.delete(outsider, "n")
        assert (await repo.list_active(p))[0] == saved
        assert (
            await repo.commit(
                p,
                narrative_id="n",
                prose="Interest in astronomy",
                expected_version=None,
                idempotency_key="evt",
                expected_generation=gen,
            )
            == saved
        )
        assert await repo.delete(p, "n")
        assert await repo.list_active(p) == ()
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Interest in astronomy",
                expected_version=None,
                idempotency_key="late",
                expected_generation=gen,
            )
        await repo.clear_all(p)
        assert await repo.list_active(p) == ()

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())


def test_concurrent_creation_one_winner():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        repo = PostgresUserKnowledgeRepository(db)
        p = Principal(user_id="uup-" + uuid4().hex)
        await repo.set_controls(p, learning=True, personalization=True)
        gen = await repo.generation(p)

        async def attempt(key):
            try:
                await repo.commit(
                    p,
                    narrative_id="n",
                    prose="Interest in astronomy",
                    expected_version=None,
                    idempotency_key=key,
                    expected_generation=gen,
                )
                return "COMMITTED"
            except KnowledgeConflict:
                return "CONFLICT"

        outcomes = await asyncio.gather(*(attempt(f"ev{i}") for i in range(5)))
        assert outcomes.count("COMMITTED") == 1
        assert outcomes.count("CONFLICT") == 4

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())
