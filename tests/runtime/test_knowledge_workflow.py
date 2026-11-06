"""Real Dapr worker crash/replay with an injected learner and synthetic evidence."""

import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.bootstrap.user_understanding import learning_versions, semantic_learning_versions
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits, RunRequest, RunStatus, StartRequest
from pib.runtime.policy import fingerprint
from tests.runtime import test_dapr_runtime as runtime_tests
from tests.runtime.support import application
from tests.runtime.test_dapr_runtime import run, wait_status

worker = runtime_tests.worker

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="Real PostgreSQL and Dapr required"
)


def request():
    identity = uuid4().hex
    p = Principal(user_id="runtime-test:" + identity)
    repo = PostgresUserKnowledgeRepository(Database(DSN))
    run(repo.set_controls(p, learning=True, personalization=True))
    gen = run(repo.generation(p))
    run(
        PostgresLearningEvidence(Database(DSN)).append(
            p,
            ref="evidence:" + identity,
            sanitized_excerpt="Likes astronomy",
            source_ref="synthetic:" + identity,
            expected_generation=gen,
        )
    )
    model_learning = os.environ.get("PIB_TEST_MODEL_LEARNING") == "1"
    versions = semantic_learning_versions("test", "test") if model_learning else learning_versions()
    return StartRequest(
        agent_run_id="learning-run:" + identity,
        principal=p,
        agent_definition="knowledge-learning-v0.1",
        idempotency_key="start",
        input={
            "event_ref": "event:" + identity,
            "evidence_refs": ["evidence:" + identity],
            "mode": "IMMEDIATE"
            if model_learning and os.environ.get("PIB_TEST_REFLECTIVE_MODEL") != "1"
            else "REFLECTIVE",
            "expected_generation": gen,
            "cursor_ref": "cursor:" + identity,
        },
        versions=versions,
        limits=ResourceLimits(),
    )


@pytest.mark.parametrize("crash_event", ["learning.semantic.succeeded", "learning.finished"])
@pytest.mark.parametrize(
    "model_learning,model_reflection", [(False, False), (True, False), (True, True)]
)
def test_learning_worker_restart_replays_without_duplicate_semantic_work(
    worker, monkeypatch, tmp_path, crash_event, model_learning, model_reflection
):
    monkeypatch.setenv("PIB_TEST_USE_LEARNING", "1")
    if model_learning:
        monkeypatch.setenv("PIB_TEST_MODEL_LEARNING", "1")
    if model_reflection:
        monkeypatch.setenv("PIB_TEST_REFLECTIVE_MODEL", "1")
    app, start = application(DSN), request()
    process = worker(crash_event, crash_run_id=start.agent_run_id)
    run(app.runtime.start(start))
    process.wait(timeout=45)
    assert process.returncode == 89
    runtime_tests.assert_crash_marker(
        tmp_path, start.agent_run_id, crash_event, event_ref=fingerprint(start.input["event_ref"])
    )
    worker()
    completed = wait_status(application(DSN), start, RunStatus.COMPLETED)
    assert completed.usage.model_calls == 1
    if model_learning:
        assert completed.usage.input_tokens == 100 and completed.usage.output_tokens == 50
        assert completed.usage.cost_usd == pytest.approx(0.00012)
        assert completed.usage.reserved_cost_usd == 0
    repo = PostgresUserKnowledgeRepository(Database(DSN))
    assert len(run(repo.list_active(start.principal))) == 1

    async def verify():
        async with Database(DSN).transaction() as cx:
            if model_learning:
                row = await (
                    await cx.execute(
                        "SELECT count(*) AS total FROM pii.test_learning_model_calls "
                        "WHERE operation_ref=%s",
                        ("learning:" + start.input["event_ref"],),
                    )
                ).fetchone()
                assert row["total"] == 1
                if model_reflection:
                    checkpoint = await (
                        await cx.execute(
                            "SELECT cursor_ref FROM pii.reflection_checkpoints "
                            "WHERE owner_scope=%s",
                            (owner_scope(start.principal),),
                        )
                    ).fetchone()
                    assert checkpoint["cursor_ref"] == start.input["cursor_ref"]
                return
            row = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.test_learning_calls WHERE owner_scope=%s",
                    (owner_scope(start.principal),),
                )
            ).fetchone()
            assert row["total"] == 1
            checkpoint = await (
                await cx.execute(
                    "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                    (owner_scope(start.principal),),
                )
            ).fetchone()
            assert checkpoint["cursor_ref"] == start.input["cursor_ref"]

    run(verify())
    run(app.runtime.start(start))
    assert (
        run(
            app.runtime.status(
                RunRequest(principal=start.principal, agent_run_id=start.agent_run_id)
            )
        ).status
        == RunStatus.COMPLETED
    )


def test_explicit_deletion_between_semantic_result_and_commit_fences_recovery(
    worker, monkeypatch, tmp_path
):
    monkeypatch.setenv("PIB_TEST_USE_LEARNING", "1")
    app, start = application(DSN), request()
    process = worker("learning.semantic.succeeded", crash_run_id=start.agent_run_id)
    run(app.runtime.start(start))
    process.wait(timeout=45)
    assert process.returncode == 89
    runtime_tests.assert_crash_marker(
        tmp_path,
        start.agent_run_id,
        "learning.semantic.succeeded",
        event_ref=fingerprint(start.input["event_ref"]),
    )
    repo = PostgresUserKnowledgeRepository(Database(DSN))
    run(repo.clear_all(start.principal))
    worker()
    wait_status(application(DSN), start, RunStatus.COMPLETED)
    assert run(repo.list_active(start.principal)) == ()
    record = run(app.repository.get(start.principal, start.agent_run_id))
    assert record.working_state["outcome"] == "STALE"


def test_learning_transient_failure_uses_runtime_retry_budget(worker, monkeypatch):
    monkeypatch.setenv("PIB_TEST_USE_LEARNING", "1")
    worker(extra_environment={"PIB_TEST_LEARNING_FAIL_ONCE": "1"})
    app, start = application(DSN), request()
    run(app.runtime.start(start))
    snapshot = wait_status(app, start, RunStatus.COMPLETED)
    assert snapshot.usage.model_calls == 2 and snapshot.usage.retries == 1
    assert (
        len(run(PostgresUserKnowledgeRepository(Database(DSN)).list_active(start.principal))) == 1
    )
