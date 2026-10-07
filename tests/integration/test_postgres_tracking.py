"""Real PostgreSQL ownership, dispatch ledger and linkage concurrency."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.models import ChangeCommand, ProductError, ResponseCommand, TrackingView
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
        await repository.admitted(principal, record.id, record.start.agent_run_id)
        await repository.project(
            principal,
            record.id,
            TrackingView(id=record.id, state="saved"),
            "canonical:test",
            1,
            9,
            run_id=record.start.agent_run_id,
        )
        fresh = PostgresTrackingRepository(Database(DSN))
        reloaded = await fresh.get(principal, record.id)
        assert reloaded.admitted and reloaded.canonical_ref == "canonical:test"
        assert reloaded.canonical_version == 1 and reloaded.state == "saved"
        assert reloaded.start == record.start
        await fresh.project(
            principal,
            record.id,
            TrackingView(id=record.id, state="working"),
            run_revision=2,
            run_id=record.start.agent_run_id,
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


def test_collection_revision_and_removal_races_preserve_durable_linkage():
    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        repository = PostgresTrackingRepository(database)
        principal = Principal(user_id="lifecycle-test:" + uuid4().hex)
        orchestrator = ApplicationOrchestrator(None, deployed_versions("test", "test"))
        first = orchestrator.create_record(principal, "First")
        second = orchestrator.create_record(principal, "Second")
        await repository.create(first)
        await repository.create(second)
        assert [r.id for r in await repository.list(principal)] == [second.id, first.id]
        assert await repository.list(Principal(user_id="foreign")) == ()
        await repository.project(
            principal,
            first.id,
            TrackingView(id=first.id, state="saved"),
            "canonical:original",
            1,
            4,
            run_id=first.start.agent_run_id,
        )
        base = await repository.get(principal, first.id)
        assert [r.id for r in await repository.list(principal)] == [first.id, second.id]
        # Polling an unchanged accepted resource does not reorder the collection.
        await repository.project(
            principal,
            second.id,
            TrackingView(id=second.id, state="working"),
            run_revision=0,
            run_id=second.start.agent_run_id,
        )
        assert [r.id for r in await repository.list(principal)] == [first.id, second.id]

        def change(message):
            return ChangeCommand(
                tracking_id=first.id,
                expected_token=base.edit_token,
                message_fingerprint=message,
                record=orchestrator.change_record(base, message),
            )

        commands = (change("one"), change("two"))
        results = await asyncio.gather(
            *(repository.change(principal, c) for c in commands), return_exceptions=True
        )
        assert sum(isinstance(r, ProductError) for r in results) == 1
        changed = await repository.get(principal, first.id)
        accepted = commands[0] if results[0] == changed else commands[1]
        assert await repository.change(principal, accepted) == changed
        assert changed.canonical_ref == "canonical:original" and changed.canonical_version == 1
        # An old run can neither acknowledge nor overwrite a newer run's state.
        await repository.admitted(principal, first.id, first.start.agent_run_id)
        await repository.project(
            principal,
            first.id,
            TrackingView(id=first.id, state="saved"),
            "canonical:obsolete",
            99,
            100,
            run_id=first.start.agent_run_id,
        )
        assert await repository.get(principal, first.id) == changed
        await repository.project(
            principal,
            first.id,
            TrackingView(id=first.id, state="saved"),
            "canonical:revised",
            2,
            5,
            run_id=changed.start.agent_run_id,
        )
        current = await repository.get(principal, first.id)
        assert current.canonical_version == 2
        fresh = PostgresTrackingRepository(Database(DSN))
        assert await fresh.get(principal, first.id) == current
        with pytest.raises(ProductError, match="CONFLICT"):
            await fresh.change(principal, commands[1] if accepted == commands[0] else commands[0])
        # Atomic row locking serializes edit/removal; removal always wins visibility.
        next_command = ChangeCommand(
            tracking_id=first.id,
            expected_token=current.edit_token,
            message_fingerprint="next",
            record=orchestrator.change_record(current, "next"),
        )
        await asyncio.gather(
            fresh.change(principal, next_command),
            repository.remove(principal, first.id),
            return_exceptions=True,
        )
        assert await fresh.get(principal, first.id) is None
        assert [r.id for r in await fresh.list(principal)] == [second.id]
        await fresh.project(
            principal,
            first.id,
            TrackingView(id=first.id, state="saved"),
            "canonical:revival",
            3,
            200,
            run_id=changed.start.agent_run_id,
        )
        assert await repository.get(principal, first.id) is None
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await fresh.change(principal, next_command)
        assert await fresh.pending(principal, first.id) == ()
        # Tombstone freezes the winning run as a durable cancellation command.
        command = await fresh.remove(principal, first.id)
        assert command.removed_at is not None and not command.removal_completed
        assert (
            await PostgresTrackingRepository(Database(DSN)).remove(principal, first.id) == command
        )
        assert command in await fresh.pending_removals()
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await fresh.remove(Principal(user_id="foreign"), first.id)
        await fresh.complete_removal(command)
        await fresh.complete_removal(command)  # acknowledgement replay is harmless
        assert command not in await fresh.pending_removals()
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await fresh.remove(principal, first.id)

    run(exercise())
