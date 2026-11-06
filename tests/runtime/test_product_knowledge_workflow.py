"""One real Dapr worker routes both agents and replays accepted learning/correction."""

import asyncio
import os
from uuid import uuid4

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.runtime.models import RunRequest
from pib.runtime.policy import fingerprint
from tests.phase7_support import pilot
from tests.runtime.test_dapr_runtime import (
    assert_crash_marker,
    worker,  # noqa: F401
)

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="Real PostgreSQL and Dapr required"
)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.mark.parametrize("mode", ["conversation", "correction"])
def test_shared_worker_routes_and_recovers_without_second_learning_call(
    worker,  # noqa: F811
    tmp_path,
    mode,
):
    preparation = worker(extra_environment={"PIB_TEST_PRODUCT_PILOT": "1"})
    db = Database(DSN)
    api = pilot(db, PostgresTelemetry(DSN))
    headers = {"Authorization": "Bearer shared-" + uuid4().hex}
    principal = run(api.authentication.authenticate(headers["Authorization"][7:]))
    repo = PostgresUserKnowledgeRepository(db)
    run(repo.set_controls(principal, learning=True, personalization=True))

    async def wait(run_id, runtime):
        async with asyncio.timeout(45):
            while True:
                await api.application.runtime.reconcile()
                snapshot = await runtime.status(
                    RunRequest(principal=principal, agent_run_id=run_id)
                )
                if snapshot.status in {"COMPLETED", "FAILED"}:
                    assert snapshot.status == "COMPLETED", snapshot.error
                    return snapshot
                await asyncio.sleep(0.1)

    async def admit():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.product), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tracking",
                headers=headers,
                json={"message": "direct", "learn_from_conversation": mode == "conversation"},
            )
            assert response.status_code == 202, response.text
            record = await api.product.service.owned(principal, response.json()["id"])
            await wait(record.start.agent_run_id, api.application.runtime)
            # Admit learning with no worker so its actual run ID can be bound
            # before any learning activity reaches the crash boundary.
            preparation.kill()
            preparation.wait(timeout=10)
            if mode == "conversation":
                assert await api.learning.opportunity(record) == "DISPATCHED"
                async with db.transaction() as cx:
                    row = await (
                        await cx.execute(
                            "SELECT request FROM pii.conversation_learning_dispatches "
                            "WHERE source_run_id=%s",
                            (record.start.agent_run_id,),
                        )
                    ).fetchone()
                return row["request"]["agent_run_id"]
            await repo.commit(
                principal,
                narrative_id="synthetic-style",
                prose="Prefers concise explanations.",
                expected_version=None,
                idempotency_key="seed",
            )
            response = await client.post(
                "/api/v1/knowledge/corrections",
                headers=headers,
                json={
                    "statement": "I prefer detailed explanations.",
                    "expected_generation": await repo.generation(principal),
                    "idempotency_key": "correct",
                },
            )
            assert response.status_code == 202, response.text
            return response.json()["id"]

    run_id = run(admit())
    learning = run(api.learning.runtime.repository.get(principal, run_id))
    event_ref = learning.working_state["event_ref"]
    if mode == "correction":
        event_ref = "management:" + fingerprint(event_ref)
    process = worker(
        "learning.semantic.succeeded",
        extra_environment={"PIB_TEST_PRODUCT_PILOT": "1"},
        crash_run_id=run_id,
    )
    process.wait(timeout=45)
    assert process.returncode == 89
    assert_crash_marker(
        tmp_path, run_id, "learning.semantic.succeeded", event_ref=fingerprint(event_ref)
    )
    worker(extra_environment={"PIB_TEST_PRODUCT_PILOT": "1"})
    snapshot = run(wait(run_id, api.learning.runtime))
    assert snapshot.usage.model_calls == 1
    assert len(run(repo.list_active(principal))) == 1
    assert run(repo.list_active(principal))[0].prose == (
        "Prefers detailed explanations."
        if mode == "correction"
        else "Prefers concise explanations."
    )

    async def verify():
        record = await api.learning.runtime.repository.get(principal, run_id)
        event = record.working_state["event_ref"]
        if mode == "correction":
            event = "management:" + fingerprint(event)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS calls FROM pii.test_phase7_learning_calls "
                    "WHERE event_ref=%s",
                    (event,),
                )
            ).fetchone()
            assert row["calls"] == 1

    run(verify())
