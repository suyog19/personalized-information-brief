"""Real restore epoch and owned copies; deterministic gates, no provider calls."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    KnowledgeContextRequest,
)
from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from tests.phase7_support import Authority, Privacy

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Real disposable PostgreSQL required")


def test_external_epoch_mismatch_denies_management_and_context():
    class Scope:
        async def permitted(self, principal, task_ref):
            return True

    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        # Do not rotate a shared global gate behind other tests. A deliberately
        # different external epoch proves fail-closed against actual DB state.
        fence = PostgresRestoreFence(db, "not-installed:" + uuid4().hex)
        assert not await fence.verify()
        p = Principal(user_id="runtime-test:" + uuid4().hex)
        repo = PostgresUserKnowledgeRepository(db)
        await repo.set_controls(p, learning=True, personalization=True)
        await repo.commit(
            p,
            narrative_id="n",
            prose="Enjoys restoring radios.",
            expected_version=None,
            idempotency_key="seed",
        )
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo, Privacy()),
            Authority(),
            fence,
            Scope(),
        )
        with pytest.raises(KnowledgeDenied, match="Restore"):
            await capability.list_active(p)
        result = await capability.retrieve(p, KnowledgeContextRequest("task", "intent_formation"))
        assert result.outcome == "UNAVAILABLE" and result.narratives == ()
        assert len(await repo.list_active(p)) == 1

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())
