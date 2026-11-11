"""Real PostgreSQL/API/Agent #1/Runtime journey, deterministic semantic fixture."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import KnowledgeContextRequest
from pib.application.user_knowledge_learning import NarrativeProposal
from pib.core.errors import ErrorCategory
from pib.runtime.policy import fail
from tests.phase7_support import Fence, Learner, complete, pilot

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


@pytest.fixture(autouse=True)
def direct_runtime_delivery(monkeypatch):
    # These PostgreSQL/API tests advance Runtime explicitly. Dispatching to a
    # live sidecar without a worker can wait for actor activation indefinitely.
    # Real delivery and recovery are covered by test_product_knowledge_workflow.
    async def defer_delivery(self):
        return None

    monkeypatch.setattr(DaprAgentRuntimeAdapter, "_try_reconcile", defer_delivery)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


async def accepted(api, client, headers, *, learn=True):
    response = await client.post(
        "/api/v1/tracking",
        headers=headers,
        json={"message": "direct", "learn_from_conversation": learn},
    )
    assert response.status_code == 202, response.text
    identity = response.json()["id"]
    p = await api.authentication.authenticate(headers["Authorization"][7:])
    record = await api.product.service.owned(p, identity)
    assert await complete(api, record.start.agent_run_id) == "COMPLETED"
    await api.product.service.current(p, identity)
    latest = await api.product.service.owned(p, identity)
    await api.product.service.presentation.ensure(
        p,
        str(latest.start.input["conversation_id"]),
        latest.canonical_ref,
        latest.canonical_version,
    )
    assert (await client.get("/api/v1/tracking/" + identity, headers=headers)).json()[
        "state"
    ] == "saved"
    return await api.product.service.owned(p, identity)


async def controls(client, headers, *, learning, personalization):
    view = (await client.get("/api/v1/knowledge", headers=headers)).json()
    response = await client.post(
        "/api/v1/knowledge/controls",
        headers=headers,
        json={
            "expected_generation": view["generation"],
            "idempotency_key": uuid4().hex,
            "learning_enabled": learning,
            "personalization_enabled": personalization,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


async def dispatch_request(db, p, run_id):
    async with db.transaction() as cx:
        row = await (
            await cx.execute(
                "SELECT request FROM pii.conversation_learning_dispatches "
                "WHERE owner_scope=%s AND source_run_id=%s",
                (owner_scope(p), run_id),
            )
        ).fetchone()
        return row["request"]


def test_complete_owner_journey_recovery_and_independent_controls():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        learner, fence = Learner(), Fence()
        api = pilot(db, PostgresTelemetry(DSN), learner=learner, fence=fence)
        headers = {"Authorization": "Bearer phase7-" + uuid4().hex}
        p = await api.authentication.authenticate(headers["Authorization"][7:])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.product), base_url="http://test"
        ) as client:
            await controls(client, headers, learning=True, personalization=True)
            await controls(client, headers, learning=False, personalization=True)
            unrequested = await accepted(api, client, headers, learn=True)
            assert await api.learning.opportunity(unrequested) == "NOT_REQUESTED"
            await controls(client, headers, learning=True, personalization=True)
            record = await accepted(api, client, headers)
            assert learner.calls == 0  # Primary turn is already accepted without learning.
            # Lose acknowledgement after durable Runtime admission.
            original = api.learning.runtime.start

            async def lost_ack(request):
                await original(request)
                raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "TEST_LOST_ACK")

            api.learning.runtime.start = lost_ack
            assert await api.learning.opportunity(record) == "PENDING"
            api.learning.runtime.start = original
            assert await api.learning.opportunity(record) == "DISPATCHED"
            start = await dispatch_request(db, p, record.start.agent_run_id)
            assert "direct" not in str(start)
            assert await complete(api, start["agent_run_id"]) == "COMPLETED"
            assert await complete(api, start["agent_run_id"]) == "COMPLETED"
            assert await api.learning.opportunity(record) == "DISPATCHED"
            assert learner.calls == 1
            view = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert view["narratives"][0]["prose"] == "Prefers concise explanations."
            assert "evidence_refs" not in str(view)
            outsiders = {"Authorization": "Bearer outsider-" + uuid4().hex}
            assert (await client.get("/api/v1/knowledge", headers=outsiders)).json()[
                "narratives"
            ] == []
            correction = {
                "statement": "I prefer detailed explanations, not concise ones.",
                "expected_generation": view["generation"],
                "idempotency_key": "correct",
            }
            response = await client.post(
                "/api/v1/knowledge/corrections", headers=headers, json=correction
            )
            assert response.status_code == 202, response.text
            correction_id = response.json()["id"]
            assert await complete(api, correction_id) == "COMPLETED"
            assert (
                await client.get("/api/v1/knowledge/corrections/" + correction_id, headers=headers)
            ).json()["outcome"] == "COMMITTED"
            assert (
                await client.get(
                    "/api/v1/knowledge/corrections/" + correction_id, headers=outsiders
                )
            ).status_code == 404
            assert (
                await client.post("/api/v1/knowledge/corrections", headers=headers, json=correction)
            ).status_code == 202
            await complete(api, correction_id)
            assert learner.calls == 2
            cap = api.product.knowledge.capability
            context = await cap.retrieve(p, KnowledgeContextRequest(record.id, "intent_formation"))
            assert context.narratives[0].prose == "Prefers detailed explanations."
            # Knowledge never changes the earlier canonical request.
            canonical = (await client.get("/api/v1/tracking/" + record.id, headers=headers)).json()
            assert canonical["description"] and "detailed" not in canonical["description"].lower()
            off = await controls(client, headers, learning=True, personalization=False)
            assert len(off["narratives"]) == 1
            assert (
                await cap.retrieve(p, KnowledgeContextRequest(record.id, "intent_formation"))
            ).outcome == "DISABLED"
            await controls(client, headers, learning=False, personalization=True)
            assert (
                await cap.retrieve(p, KnowledgeContextRequest(record.id, "intent_formation"))
            ).outcome == "AVAILABLE"
            # Explicit correction is allowed even when automatic learning is off.
            before = await cap.service.repository.generation(p)
            response = await client.post(
                "/api/v1/knowledge/corrections",
                headers=headers,
                json={
                    **correction,
                    "idempotency_key": "off-correction",
                    "expected_generation": before,
                },
            )
            assert await complete(api, response.json()["id"]) == "COMPLETED"
            fence.ready = False
            assert (await client.get("/api/v1/knowledge", headers=headers)).status_code == 503
            assert (
                await client.post(
                    "/api/v1/knowledge/clear",
                    headers=headers,
                    json={"expected_generation": 0, "idempotency_key": "blocked"},
                )
            ).status_code == 503
            fence.ready = True
            view = (await client.get("/api/v1/knowledge", headers=headers)).json()
            deletion = {
                "narrative_id": view["narratives"][0]["id"],
                "expected_generation": view["generation"],
                "idempotency_key": "delete",
            }
            deleted = await client.post("/api/v1/knowledge/delete", headers=headers, json=deletion)
            assert deleted.status_code == 200
            assert deleted.json()["deletion"]["backup_purge"] == "UNVERIFIED"
            assert not deleted.json()["knowledge"]["narratives"]
            assert (
                await client.post("/api/v1/knowledge/delete", headers=headers, json=deletion)
            ).status_code == 200
            view = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert (
                await client.post(
                    "/api/v1/knowledge/clear",
                    headers=headers,
                    json={"expected_generation": view["generation"], "idempotency_key": "clear"},
                )
            ).status_code == 200
            assert (
                await api.learning.opportunity(record) == "DISPATCHED"
            )  # Receipt, never fresh admission.
            assert not await cap.service.repository.list_active(p)

    run(exercise())


def test_explicit_first_knowledge_storage_and_prewrite_privacy_veto():
    class FirstInformation:
        calls = 0

        async def evaluate(self, principal, signal):
            self.calls += 1
            assert signal.mode == "CORRECTION"
            assert not signal.current_narratives
            assert signal.sanitized_excerpts == ("I prefer practical examples.",)
            return (
                NarrativeProposal(
                    "explicit-first",
                    "Prefers practical examples.",
                    None,
                    fidelity_accepted=True,
                    operation="CREATE",
                ),
            )

    class DenyPrivacy:
        async def permit_narrative(self, principal, statement):
            assert statement == "An unchanged declined statement."
            return False

    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        semantics = FirstInformation()
        api = pilot(db, PostgresTelemetry(DSN), learner=semantics)
        headers = {"Authorization": "Bearer explicit-first-" + uuid4().hex}
        principal = await api.authentication.authenticate(headers["Authorization"][7:])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.product), base_url="http://test"
        ) as client:
            before = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert before["status"] == "EMPTY"
            response = await client.post(
                "/api/v1/knowledge/corrections",
                headers=headers,
                json={
                    "statement": "I prefer practical examples.",
                    "expected_generation": before["generation"],
                    "idempotency_key": "first",
                },
            )
            assert response.status_code == 202
            assert await complete(api, response.json()["id"]) == "COMPLETED"
            saved = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert saved["narratives"][0]["prose"] == "Prefers practical examples."
            assert saved["controls"] == before["controls"]
            assert not saved["controls"]["learning_enabled"]
            assert not saved["controls"]["personalization_enabled"]
            api.product.knowledge.runtime.execution.privacy = DenyPrivacy()
            async with db.transaction() as cx:
                count = await (await cx.execute("SELECT count(*) n FROM pii.runs")).fetchone()
            denied = await client.post(
                "/api/v1/knowledge/corrections",
                headers=headers,
                json={
                    "statement": "An unchanged declined statement.",
                    "expected_generation": saved["generation"],
                    "idempotency_key": "denied",
                },
            )
            assert denied.status_code == 422
            assert denied.json()["error"]["code"] == "KNOWLEDGE_PRIVACY_DENIED"
            assert (await client.get("/api/v1/knowledge", headers=headers)).json() == saved
            async with db.transaction() as cx:
                after = await (await cx.execute("SELECT count(*) n FROM pii.runs")).fetchone()
            assert after == count
            assert semantics.calls == 1
            assert (await PostgresUserKnowledgeRepository(db).generation(principal)) == saved[
                "generation"
            ]

    run(exercise())


@pytest.mark.parametrize("race", ["delete", "consent", "failure"])
@pytest.mark.parametrize("mode", ["learning", "correction"])
def test_background_failure_and_revocation_during_learning_cannot_resurrect(race, mode):
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        learner = Learner()
        api = pilot(db, PostgresTelemetry(DSN), learner=learner)
        headers = {"Authorization": "Bearer race-" + uuid4().hex}
        p = await api.authentication.authenticate(headers["Authorization"][7:])
        repo = PostgresUserKnowledgeRepository(db)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.product), base_url="http://test"
        ) as client:
            await controls(client, headers, learning=True, personalization=True)
            record = await accepted(api, client, headers, learn=mode == "learning")
            if mode == "learning":
                assert await api.learning.opportunity(record) == "DISPATCHED"
                start = await dispatch_request(db, p, record.start.agent_run_id)
                run_id = start["agent_run_id"]
            else:
                await repo.commit(
                    p,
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
                        "expected_generation": await repo.generation(p),
                        "idempotency_key": "correct",
                    },
                )
                assert response.status_code == 202
                run_id = response.json()["id"]

            async def revoke(principal):
                if race == "delete":
                    await repo.clear_all(principal)
                elif race == "consent":
                    await repo.set_controls(principal, learning=False, personalization=True)
                else:
                    raise fail(ErrorCategory.MODEL_UNAVAILABLE, "TEST_PERMANENT")

            learner.before_response = revoke
            outcome = await complete(api, run_id)
            assert outcome == ("FAILED" if race == "failure" else "COMPLETED")
            remaining = await repo.list_active(p)
            if mode == "correction" and race != "delete":
                assert remaining[0].prose == "Prefers concise explanations."
            else:
                assert remaining == ()
            assert (await client.get("/api/v1/tracking/" + record.id, headers=headers)).json()[
                "state"
            ] == "saved"
            assert learner.calls == 1

    run(exercise())
