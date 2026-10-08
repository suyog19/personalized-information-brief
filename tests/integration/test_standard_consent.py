"""Normal local composition with real PostgreSQL and unpaid semantic fixtures."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.application.knowledge_capability import KnowledgeContextRequest
from pib.bootstrap.local_runtime import compose_local_runtime
from tests.integration.test_product_knowledge_journey import (
    accepted,
    controls,
    direct_runtime_delivery,  # noqa: F401
    dispatch_request,
)
from tests.phase7_support import Authority, Fence, Learner, Privacy, complete, pilot
from tests.runtime.support import TestModel as FixedModel

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.mark.parametrize("learning", [False, True])
@pytest.mark.parametrize("personalization", [False, True])
def test_persisted_consent_controls_admission_without_turn_flag(learning, personalization):
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        api = pilot(db, PostgresTelemetry(DSN))
        headers = {"Authorization": "Bearer consent-" + uuid4().hex}
        p = await api.authentication.authenticate(headers["Authorization"][7:])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            first = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert first["controls"] == {
                "learning_enabled": False,
                "personalization_enabled": False,
                "revision": 0,
            }
            # Atomic accept/decline uses the existing owner mutation receipt.
            chosen = await controls(
                client, headers, learning=learning, personalization=personalization
            )
            fresh = pilot(db, PostgresTelemetry(DSN))
            assert await fresh.product.knowledge.view(p) == chosen
            record = await accepted(api, client, headers, learn=False)
            assert (record.learning_generation is not None) == learning
            outcome = await api.learning.opportunity(record)
            assert outcome == ("DISPATCHED" if learning else "NOT_REQUESTED")
            if learning:
                request = await dispatch_request(db, p, record.start.agent_run_id)
                assert await complete(api, request["agent_run_id"]) == "COMPLETED"
            context = await api.product.knowledge.capability.retrieve(
                p, KnowledgeContextRequest(record.id, "intent_formation")
            )
            assert context.outcome == (
                "DISABLED" if not personalization else "AVAILABLE" if learning else "EMPTY"
            )
            # Parallel user choice cannot be overwritten by stale onboarding.
            stale = await client.post(
                "/api/v1/knowledge/controls",
                headers=headers,
                json={
                    "learning_enabled": True,
                    "personalization_enabled": True,
                    "expected_generation": 0,
                    "idempotency_key": "stale-onboarding",
                },
            )
            assert stale.status_code == 409
            assert (await fresh.product.knowledge.view(p))["controls"] == chosen["controls"]

    run(exercise())


def test_task_only_no_change_edits_responses_and_duplicate_dispatch():
    class NoChange(Learner):
        async def evaluate(self, principal, signal):
            self.calls += 1
            assert set(signal.sanitized_excerpts).issubset({"direct", "clarify", "response"})
            return ()  # Fixed task-only model output; no semantic-quality claim.

    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        learner = NoChange()
        api = pilot(db, PostgresTelemetry(DSN), learner=learner)
        headers = {"Authorization": "Bearer turns-" + uuid4().hex}
        p = await api.authentication.authenticate(headers["Authorization"][7:])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            await controls(client, headers, learning=True, personalization=True)
            record = await accepted(api, client, headers, learn=False)
            await api.learning.opportunity(record)
            request = await dispatch_request(db, p, record.start.agent_run_id)
            await complete(api, request["agent_run_id"])
            assert await api.product.knowledge.capability.service.repository.list_active(p) == ()
            assert learner.calls == 1
            await api.learning.opportunity(record)
            await complete(api, request["agent_run_id"])
            assert learner.calls == 1
            # A new edit has its own immutable admission and explicit responses.
            view = await client.get("/api/v1/tracking/" + record.id, headers=headers)
            changed = await client.post(
                "/api/v1/tracking/" + record.id + "/changes",
                headers={**headers, "If-Match": view.headers["etag"]},
                json={"message": "clarify"},
            )
            assert changed.status_code == 202, changed.text
            edited = await api.product.service.owned(p, record.id)
            assert edited.learning_generation is not None
            assert edited.start.agent_run_id != record.start.agent_run_id
            assert await complete(api, edited.start.agent_run_id) == "WAITING_FOR_USER"
            question = (await client.get("/api/v1/tracking/" + record.id, headers=headers)).json()[
                "question"
            ]
            answer = {"question_id": question["id"], "message": "response"}
            assert (
                await client.post(
                    "/api/v1/tracking/" + record.id + "/responses", headers=headers, json=answer
                )
            ).status_code == 202
            assert await complete(api, edited.start.agent_run_id) == "COMPLETED"
            await api.learning.opportunity(edited)
            request = await dispatch_request(db, p, edited.start.agent_run_id)
            await complete(api, request["agent_run_id"])
            assert learner.calls == 2
            assert await api.product.knowledge.capability.service.repository.list_active(p) == ()

    run(exercise())


@pytest.mark.parametrize("missing", ["privacy", "sanitizer", "restore_fence"])
def test_normal_local_missing_required_policy_is_unavailable_and_primary_task_survives(missing):
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        policies = {"privacy": Privacy(), "sanitizer": Privacy(), "restore_fence": Fence()}
        policies[missing] = None
        api = compose_local_runtime(
            database=db,
            model=FixedModel(db),
            authentication=Authority(),
            authorization=Authority(),
            telemetry=PostgresTelemetry(DSN),
            provider_name="test",
            model_name="test",
            input_token_price_usd=0.0000004,
            output_token_price_usd=0.0000016,
            semantics=Learner(),
            **policies,
        )
        assert api.learning is not None
        headers = {"Authorization": "Bearer missing-" + uuid4().hex}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            assert (await client.get("/api/v1/knowledge", headers=headers)).status_code == 503
            record = await accepted(api, client, headers, learn=True)
            assert record.learning_generation is None

    run(exercise())


def test_concurrent_settings_and_learning_admission_budget_recovery():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        api = pilot(db, PostgresTelemetry(DSN))
        headers = {"Authorization": "Bearer limits-" + uuid4().hex}
        p = await api.authentication.authenticate(headers["Authorization"][7:])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            results = await asyncio.gather(
                *(
                    client.post(
                        "/api/v1/knowledge/controls",
                        headers=headers,
                        json={
                            "learning_enabled": True,
                            "personalization_enabled": choice,
                            "expected_generation": 0,
                            "idempotency_key": str(choice),
                        },
                    )
                    for choice in (True, False)
                )
            )
            assert sorted(r.status_code for r in results) == [200, 409]
            api.learning.owner_daily_limit = 1
            first = await accepted(api, client, headers)
            assert await api.learning.opportunity(first) == "DISPATCHED"
            second = await accepted(api, client, headers)
            assert await api.learning.opportunity(second) == "RATE_LIMITED"
            assert await api.learning.opportunity(first) == "DISPATCHED"
            # Capacity recovery replays the durable reservation, never new evidence.
            api.learning.owner_daily_limit = 2
            api.learning.global_daily_limit = 1
            assert await api.learning.opportunity(second) == "RATE_LIMITED"
            api.learning.global_daily_limit = 100000
            assert await api.learning.opportunity(second) == "DISPATCHED"
            request = await dispatch_request(db, p, second.start.agent_run_id)
            assert await complete(api, request["agent_run_id"]) == "COMPLETED"

    run(exercise())


def test_sanitizer_denial_makes_no_learning_call_and_revoked_turn_cannot_be_readmitted():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        learner = Learner()
        api = pilot(db, PostgresTelemetry(DSN), learner=learner)
        headers = {"Authorization": "Bearer cheap-" + uuid4().hex}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            await controls(client, headers, learning=True, personalization=True)
            record = await accepted(api, client, headers)

            class Deny:
                async def sanitize(self, principal, evidence):
                    return None

            api.learning.sanitizer = Deny()
            assert await api.learning.opportunity(record) == "NO_CHANGE"
            assert learner.calls == 0
            pending = await accepted(api, client, headers)
            await controls(client, headers, learning=False, personalization=True)
            await controls(client, headers, learning=True, personalization=True)
            assert await api.learning.opportunity(pending) == "STALE"
            assert learner.calls == 0

    run(exercise())
