"""Unpaid real Dapr/PostgreSQL clarification → repair → commit witness."""

import asyncio
import os

import httpx
import pytest

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.model.capacity import OutputCapacityPolicy
from pib.runtime.models import RunStatus
from tests.runtime.support import application
from tests.runtime.test_dapr_runtime import request, response, run, wait_status, worker  # noqa: F401
from tests.runtime.test_product_workflow import Authentication

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="isolated PostgreSQL/Dapr required"
)


def test_clarification_repair_survives_storage_reload_without_extra_user_question(worker):  # noqa: F811
    worker(extra_environment={"PIB_TEST_INTENT_ATTRIBUTION_DEFECT": "1"})
    app = application(DSN)
    start = request("clarify community garden methods")
    start = start.model_copy(
        update={
            "limits": start.limits.model_copy(
                update={
                    "output_capacity_policy": OutputCapacityPolicy(),
                }
            )
        }
    )
    run(app.runtime.start(start))
    pending = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    answer = response(start, pending)
    run(app.runtime.resume(answer))
    run(app.runtime.resume(answer))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.result_ref and completed.result_ref.endswith("@1")
    retained = run(app.repository.get(start.principal, start.agent_run_id))
    semantic = retained.working_state["semantic_input"]
    assert semantic["repair_round"] == 1
    assert semantic["working_intent"]["goal"]["authority"] == "EARLIER_USER"
    assert retained.working_state["last_step"]["fidelity_review"]["reviewed_revision"] == 3
    assert len(retained.working_state["validation_history"]) == 1
    assert completed.usage.clarifications == 1 and completed.usage.model_calls == 4
    # Fresh repository instance and duplicate activity cannot dispatch or commit again.
    fresh = application(DSN)
    before = run(fresh.repository.get(start.principal, start.agent_run_id))
    run(fresh.service.advance(start.agent_run_id))
    assert run(fresh.repository.get(start.principal, start.agent_run_id)) == before


def test_explicit_error_edit_reauthorizes_retained_input_and_replays_one_new_attempt(worker):  # noqa: F811
    worker()
    app = application(DSN)
    authentication = Authentication()
    product = product_api(app, authentication)
    api = RuntimeAPI(app, authentication, product=product)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner-recovery"}
            created = await client.post(
                "/api/v1/tracking",
                headers=headers,
                json={"message": "semantic-stop garden planning"},
            )
            assert created.status_code == 202
            identity = created.json()["id"]
            path = "/api/v1/tracking/" + identity
            async with asyncio.timeout(45):
                while True:
                    result = await client.get(path, headers=headers)
                    assert result.status_code == 200
                    if result.json()["state"] == "error":
                        break
                    await asyncio.sleep(0.2)
            view = result.json()
            assert view["recovery"]["draft"]["text"] == "semantic-stop garden planning"
            assert "edit_request" in view["recovery"]["actions"]
            principal = await authentication.authenticate("owner-recovery")
            original = await product.service.repository.get(principal, identity)
            change_headers = {**headers, "If-Match": result.headers["etag"]}
            message = {"message": "Compare community garden methods"}
            first = await client.post(path + "/changes", headers=change_headers, json=message)
            assert first.status_code == 202, first.json()
            second = await client.post(path + "/changes", headers=change_headers, json=message)
            assert second.status_code == 202, second.json()
            changed = await product.service.repository.get(principal, identity)
            assert changed.start.agent_run_id != original.start.agent_run_id
            assert changed.previous_run_id == original.start.agent_run_id
            old_input = original.start.input["latest_user_input"]
            assert old_input["evidence_ref"] in changed.start.input["conversation_evidence_refs"]
            historical = await app.repository.get(principal, original.start.agent_run_id)
            assert (
                historical.snapshot.status == "COMPLETED" and historical.snapshot.result_ref is None
            )
            assert (
                await client.get(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            denied = await client.post(
                path + "/changes",
                headers=change_headers,
                json={"message": "A conflicting second edit"},
            )
            assert denied.status_code == 409

    run(exercise())
