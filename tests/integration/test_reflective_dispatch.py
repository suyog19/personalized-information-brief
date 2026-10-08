"""Real PostgreSQL reflective dispatch/recovery boundaries with fixed ModelPort."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.reflection import PostgresReflection
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.bootstrap.reflection import ReflectionDispatcher
from pib.bootstrap.user_understanding import (
    compose_model_learning_runtime,
    semantic_learning_versions,
)
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits
from tests.runtime.support import TestAuthorization, TestLearningPrivacy, TestRestoreFence
from tests.unit.test_knowledge_learning_agent import FixedModel, output

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Real PostgreSQL required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


async def setup(value):
    db = Database(DSN)
    await db.migrate_all(Path("migrations"))
    p = Principal(user_id="runtime-test:" + uuid4().hex)
    repo = PostgresUserKnowledgeRepository(db)
    await repo.set_controls(p, learning=True, personalization=False)
    model = FixedModel(value)
    runtime = compose_model_learning_runtime(
        database=db,
        model=model,
        provider_name="fixed",
        model_name="fixed",
        privacy=TestLearningPrivacy(),
        authorization=TestAuthorization(),
        telemetry=PostgresTelemetry(DSN),
        restore_fence=TestRestoreFence(),
        input_token_price_usd=0.0000004,
        output_token_price_usd=0.0000016,
    )
    reflection = PostgresReflection(db)
    dispatcher = ReflectionDispatcher(
        reflection,
        runtime.service,
        semantic_learning_versions("fixed", "fixed"),
        TestAuthorization(),
        TestRestoreFence(),
    )
    return db, p, repo, model, runtime, reflection, dispatcher


async def append(db, p, ref):
    await PostgresLearningEvidence(db).append(
        p,
        ref=ref,
        sanitized_excerpt="Synthetic observation",
        source_ref="synthetic:" + ref,
        expected_generation=await PostgresUserKnowledgeRepository(db).generation(p),
        source_occurred_at=datetime.now(UTC) - timedelta(hours=1),
    )


def test_incremental_owner_claim_replay_no_change_and_empty_zero_calls():
    async def exercise():
        value = output()
        value.update(assessment="NO_CHANGE", changes=[])
        db, p, repo, model, runtime, reflection, dispatcher = await setup(value)
        assert await dispatcher.opportunity(p) == "EMPTY"
        assert model.calls == 0
        await append(db, p, "e0")
        await append(db, p, "e1")
        versions = semantic_learning_versions("fixed", "fixed")
        reservations = await asyncio.gather(
            *[reflection.reserve(p, versions, ResourceLimits(), max_evidence=1) for _ in range(6)]
        )
        requests = [r for _, r in reservations]
        assert all(r == requests[0] for r in requests)
        first = requests[0]
        assert first.input["evidence_refs"] == ["e0"]
        assert await dispatcher.opportunity(p) == "DISPATCHED"
        assert await dispatcher.opportunity(p) == "PENDING"
        await runtime.service.advance(first.agent_run_id)
        assert model.calls == 1
        assert await repo.list_active(p) == ()
        assert await dispatcher.opportunity(p) == "NOT_DUE"
        assert await dispatcher.opportunity(p, evidence_triggered=True) == "DISPATCHED"
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT request FROM pii.reflection_dispatches WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchone()
        second = row["request"]
        assert second["input"]["evidence_refs"] == ["e1"]
        await runtime.service.advance(second["agent_run_id"])
        await runtime.service.advance(first.agent_run_id)
        assert model.calls == 2
        assert await dispatcher.opportunity(p, evidence_triggered=True) == "EMPTY"
        assert (
            "source_ref" in model.request.input_json
            and "reflection_as_of" in model.request.input_json
        )
        other = Principal(user_id=p.user_id, tenant_id="other")
        assert (await reflection.reserve(other, versions, ResourceLimits()))[0] == "DISABLED"

    run(exercise())


@pytest.mark.parametrize("fence", ["delete", "disable", "rejected-after-delete"])
def test_reflective_deletion_consent_and_rejected_cursor_fences(fence):
    async def exercise():
        value = output()
        if fence == "rejected-after-delete":
            value["semantic_review"]["outcome"] = "REJECT"
        db, p, repo, model, runtime, reflection, dispatcher = await setup(value)
        await append(db, p, "e")
        original = model.generate

        async def fenced(request, output_type):
            if fence == "disable":
                await repo.set_controls(p, learning=False, personalization=False)
            else:
                await repo.clear_all(p)
            return await original(request, output_type)

        model.generate = fenced
        await dispatcher.opportunity(p)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT request FROM pii.reflection_dispatches WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchone()
        await runtime.service.advance(row["request"]["agent_run_id"])
        assert model.calls == 1 and await repo.list_active(p) == ()
        assert await PostgresLearningEvidence(db).checkpoint(p) is None
        assert await dispatcher.opportunity(p, evidence_triggered=True) in {"DISABLED", "EMPTY"}

    run(exercise())


def test_owner_execution_lock_and_stale_checkpoint_prevent_paid_work():
    async def exercise():
        value = output()
        value.update(assessment="NO_CHANGE", changes=[])
        db, p, repo, model, runtime, reflection, dispatcher = await setup(value)
        await append(db, p, "e")
        _, request = await reflection.reserve(
            p, semantic_learning_versions("fixed", "fixed"), ResourceLimits()
        )
        async with PostgresLearningEvidence(db).reflection_scope(p) as acquired:
            assert acquired
            async with PostgresLearningEvidence(db).reflection_scope(p) as second:
                assert not second
        await runtime.service.start(request)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.reflection_checkpoints VALUES (%s,%s,%s)",
                (owner_scope(p), "reflection-v1:999999", "other-event"),
            )
        await runtime.service.advance(request.agent_run_id)
        assert model.calls == 0

    run(exercise())


def test_bounded_selection_and_unknown_legacy_cursor_fail_without_call():
    async def exercise():
        db, p, repo, model, runtime, reflection, dispatcher = await setup(output())
        await append(db, p, "e")
        versions = semantic_learning_versions("fixed", "fixed")
        assert (await reflection.reserve(p, versions, ResourceLimits(), max_excerpt_bytes=1))[
            0
        ] == "CONTEXT_LIMIT"
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.reflection_checkpoints VALUES (%s,%s,%s)",
                (owner_scope(p), "legacy-opaque", "legacy"),
            )
        with pytest.raises(PortError) as caught:
            await dispatcher.opportunity(p)
        assert caught.value.error.code == "REFLECTION_CURSOR_UNSUPPORTED" and model.calls == 0

    run(exercise())


def test_admission_cursor_does_not_skip_a_late_commit_with_an_older_transaction_time():
    async def exercise():
        value = output()
        value.update(assessment="NO_CHANGE", changes=[])
        db, p, repo, model, runtime, reflection, dispatcher = await setup(value)
        async with db.transaction() as older:
            # Begin the second admission transaction before the first evidence is
            # ingested/considered, then insert after the checkpoint commits.
            await older.execute("SELECT now()")
            await append(db, p, "first")
            _, first = await reflection.reserve(
                p, semantic_learning_versions("fixed", "fixed"), ResourceLimits()
            )
            await runtime.service.start(first)
            await runtime.service.advance(first.agent_run_id)
            await repo._lock_generation(older, repo._scope(p))
            await older.execute(
                "INSERT INTO pii.learning_evidence"
                "(owner_scope,evidence_ref,sanitized_excerpt,source_ref) "
                "VALUES (%s,%s,%s,%s)",
                (owner_scope(p), "late", "Synthetic later admission", "late-source"),
            )
            await older.execute(
                "INSERT INTO pii.learning_evidence_admission VALUES (%s,%s,false)",
                (owner_scope(p), "late"),
            )
        _, second = await reflection.reserve(
            p, semantic_learning_versions("fixed", "fixed"), ResourceLimits(), early=True
        )
        assert second.input["evidence_refs"] == ["late"]
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT evidence_ref,created_at,admission_order FROM pii.learning_evidence "
                    "WHERE owner_scope=%s ORDER BY admission_order",
                    (owner_scope(p),),
                )
            ).fetchall()
        assert rows[1]["created_at"] < rows[0]["created_at"]
        assert rows[1]["admission_order"] > rows[0]["admission_order"]

    run(exercise())
