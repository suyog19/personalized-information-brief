"""Real PostgreSQL ownership, dispatch ledger and linkage concurrency."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.models import ProductError, ResponseCommand, TrackingView
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import Principal
from pib.runtime.models import HumanInputResponse, ResumeRequest

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


def test_product_linkage_isolation_durable_commands_and_concurrent_answers():
    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        repository = PostgresTrackingRepository(database)
        principal = Principal(user_id="product-test:" + uuid4().hex)
        versions = deployed_versions("test", "test")
        record = ApplicationOrchestrator(None, versions).create_record(
            principal, "Original expression"
        )
        await repository.create(record)
        assert await repository.get(principal, record.id) == record
        assert await repository.get(Principal(user_id="other"), record.id) is None
        assert (
            await repository.get(principal.model_copy(update={"tenant_id": "other"}), record.id)
            is None
        )
        await repository.admitted(principal, record.id)
        await repository.project(
            principal, record.id, TrackingView(id=record.id, state="saved"), "canonical:test", 1, 9
        )
        fresh = PostgresTrackingRepository(Database(DSN))
        reloaded = await fresh.get(principal, record.id)
        assert reloaded.admitted and reloaded.canonical_ref == "canonical:test"
        assert reloaded.canonical_version == 1 and reloaded.state == "saved"
        assert reloaded.start == record.start
        await fresh.project(
            principal, record.id, TrackingView(id=record.id, state="working"), run_revision=2
        )
        assert (await fresh.get(principal, record.id)).state == "saved"
        request = ResumeRequest(
            agent_run_id=record.start.agent_run_id,
            principal=principal,
            expected_revision=2,
            expected_versions=versions,
            idempotency_key="answer:one",
            response=HumanInputResponse(
                interaction_ref="interaction:one",
                evidence_ref="response:one",
                input_schema_version="intent-response-v0.1",
                payload={},
            ),
        )
        first = ResponseCommand(
            tracking_id=record.id, question_id="q_one", answer_fingerprint="first", request=request
        )
        second = first.model_copy(update={"answer_fingerprint": "second"})
        results = await asyncio.gather(
            repository.reserve_response(first),
            repository.reserve_response(second),
            return_exceptions=True,
        )
        assert sum(isinstance(result, ResponseCommand) for result in results) == 1
        assert sum(isinstance(result, ProductError) for result in results) == 1
        accepted = await fresh.response(principal, record.id, "q_one")
        assert await fresh.pending(principal, record.id) == (accepted,)
        assert await fresh.response(Principal(user_id="other"), record.id, "q_one") is None
        assert await fresh.pending(Principal(user_id="other"), record.id) == ()
        assert await fresh.reserve_response(accepted) == accepted
        await fresh.dispatched(accepted)
        assert await fresh.pending(principal, record.id) == ()
        assert (await fresh.response(principal, record.id, "q_one")).dispatched

    run(exercise())
