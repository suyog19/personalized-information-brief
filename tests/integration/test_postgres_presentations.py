"""Real PostgreSQL derived-state isolation, leases, persistence and regeneration."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.presentations import PostgresIntentPresentationRepository
from pib.application.presentation.models import PresentationContext
from pib.identity.models import Principal
from tests.presentation_support import OWNER, CanonicalReader, canonical, run, service

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def test_durable_presentations_concurrent_claim_fencing_and_disposable_state():
    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        artifact = canonical().model_copy(update={"canonical_ref": "canonical:" + uuid4().hex})
        reader = CanonicalReader(artifact)
        repository = PostgresIntentPresentationRepository(database)
        presentation, model, _, _ = service(reader=reader, repository=repository)
        key = presentation.key(artifact.canonical_ref, 1, PresentationContext())
        claims = await asyncio.gather(*[repository.claim(OWNER, key) for _ in range(8)])
        assert sum(claim is not None for claim in claims) == 1
        winner = next(claim for claim in claims if claim is not None)
        # Crash after reservation: expired leases are reclaimable, old worker fenced.
        async with database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.intent_presentations SET lease_until=now()-interval '1 second' "
                "WHERE owner_scope=%s AND presentation_key=%s",
                (owner_scope(OWNER), key.fingerprint),
            )
        result = await presentation.ensure(
            OWNER, artifact.conversation_id, artifact.canonical_ref, 1
        )
        assert len(model.calls) == 2
        fresh = PostgresIntentPresentationRepository(Database(DSN))
        stored = await fresh.get(OWNER, key)
        assert stored.representation == result and not stored.fallback_used
        assert not await fresh.put(OWNER, stored, winner)
        assert await fresh.claim(OWNER, key) is None
        assert await fresh.get(Principal(user_id="foreign"), key) is None
        assert await fresh.get(OWNER.model_copy(update={"tenant_id": "other"}), key) is None
        for _ in range(3):
            assert (
                await presentation.read(OWNER, artifact.conversation_id, artifact.canonical_ref, 1)
                == result
            )
            assert (
                await presentation.ensure(
                    OWNER, artifact.conversation_id, artifact.canonical_ref, 1
                )
                == result
            )
        assert len(model.calls) == 2
        # Independent derived deletion leaves the authoritative repository untouched.
        async with database.transaction() as connection:
            await connection.execute(
                "DELETE FROM pii.intent_presentations WHERE owner_scope=%s AND presentation_key=%s",
                (owner_scope(OWNER), key.fingerprint),
            )
        assert reader.values[1] == artifact
        assert await fresh.get(OWNER, key) is None
        await presentation.ensure(OWNER, artifact.conversation_id, artifact.canonical_ref, 1)
        assert len(model.calls) == 4

    run(exercise())
