"""Real PostgreSQL derived-state isolation, leases, persistence and regeneration."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.presentations import PostgresIntentPresentationRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.models import ResponseCommand, TrackingView
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.presentation.models import PresentationContext
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import Principal
from pib.runtime.models import HumanInputResponse, ResumeRequest
from tests.presentation_support import OWNER, CanonicalReader, canonical, run, service

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def test_durable_presentations_concurrent_claim_fencing_and_disposable_state():
    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        tracking = PostgresTrackingRepository(database)
        record = ApplicationOrchestrator(None, deployed_versions("test", "test")).create_record(
            OWNER,
            "Historical private expression",
        )
        artifact = canonical().model_copy(
            update={
                "canonical_ref": "canonical:" + uuid4().hex,
                "conversation_id": record.start.input["conversation_id"],
            }
        )
        reader = CanonicalReader(artifact)
        repository = PostgresIntentPresentationRepository(database)
        presentation, model, _, _ = service(reader=reader, repository=repository)
        key = presentation.key(artifact.canonical_ref, 1, PresentationContext())
        await tracking.create(record)
        await tracking.project(
            OWNER,
            record.id,
            TrackingView(id=record.id, state="saved"),
            artifact.canonical_ref,
            1,
            1,
            run_id=record.start.agent_run_id,
        )
        assert record.id not in {r.id for r in await tracking.presentation_records(None)}
        # A read queues durable demand without a model call or an active lease.
        await presentation.read(OWNER, artifact.conversation_id, artifact.canonical_ref, 1)
        assert not model.calls
        assert record.id in {r.id for r in await tracking.presentation_records(None)}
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
        assert record.id not in {r.id for r in await tracking.presentation_records(None)}
        await fresh.request(OWNER, key)
        assert await fresh.get(OWNER, key) == stored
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

        # Idle human waits do not create background polling/cost. Only a response
        # that has not yet been projected makes that execution eligible again.
        waiting = ApplicationOrchestrator(None, deployed_versions("test", "test")).create_record(
            OWNER,
            "Waiting expression",
        )
        await tracking.create(waiting)
        await tracking.project(
            OWNER,
            waiting.id,
            TrackingView(id=waiting.id, state="needs_input"),
            run_revision=2,
            run_id=waiting.start.agent_run_id,
        )
        assert waiting.id not in {r.id for r in await tracking.presentation_records(None)}
        await tracking.reserve_response(
            ResponseCommand(
                tracking_id=waiting.id,
                question_id="question:one",
                answer_fingerprint="answer:one",
                request=ResumeRequest(
                    principal=OWNER,
                    agent_run_id=waiting.start.agent_run_id,
                    expected_revision=2,
                    expected_versions=waiting.start.versions,
                    idempotency_key="answer:one",
                    response=HumanInputResponse(
                        interaction_ref="interaction:one",
                        evidence_ref="evidence:answer",
                        input_schema_version="test",
                        payload={},
                    ),
                ),
            )
        )
        assert waiting.id in {r.id for r in await tracking.presentation_records(None)}
        await tracking.project(
            OWNER,
            waiting.id,
            TrackingView(id=waiting.id, state="needs_input"),
            run_revision=4,
            run_id=waiting.start.agent_run_id,
        )
        assert waiting.id not in {r.id for r in await tracking.presentation_records(None)}

    run(exercise())
