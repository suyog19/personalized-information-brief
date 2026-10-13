"""Product facade -> application -> real Dapr/PostgreSQL/canonical boundary.

Deterministic ModelPort supplies semantic plumbing, not quality evidence.
The separate browser smoke uses DEV IAM and the real configured model.
"""

import asyncio
import os
import sys
from pathlib import Path

import httpx
import pytest

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail

sys.path.insert(0, str(Path(__file__).parent))
from support import application  # noqa: E402
from test_dapr_runtime import worker  # noqa: E402, F401

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="real PostgreSQL/Dapr required"
)


class Authentication:
    async def authenticate(self, token):
        return Principal(user_id="runtime-test:" + token)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.mark.parametrize("message", ["direct", "clarify"])
def test_product_http_real_workflow_canonical_and_resume(worker, message):  # noqa: F811
    worker()
    app = application(DSN)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.workbench.dev_owners = frozenset({Principal(user_id="runtime-test:owner")})
    api = RuntimeAPI(app, authentication, product=product)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            response = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": message}
            )
            assert response.status_code == 202
            identity = response.json()["id"]
            path = "/api/v1/tracking/" + identity
            assert (
                await client.get(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404

            async def wait_for_state(states):
                async with asyncio.timeout(45):
                    while True:
                        await product.service.reconcile_presentations()
                        response = await client.get(path, headers=headers)
                        assert response.status_code == 200, response.json()
                        view = response.json()
                        if view["state"] in states:
                            return view
                        await asyncio.sleep(0.2)

            view = await wait_for_state({"needs_input", "saved", "error"})
            record = await product.service.repository.get(
                Principal(user_id="runtime-test:owner"), identity
            )
            original_run = record.start.agent_run_id
            if message == "clarify":
                assert view["state"] == "needs_input"
                answer = {"question_id": view["question"]["id"], "message": "Pune"}
                response = await client.post(path + "/responses", headers=headers, json=answer)
                assert response.status_code == 202, response.json()
                assert (
                    await client.post(path + "/responses", headers=headers, json=answer)
                ).status_code == 202
                conflict = {**answer, "message": "Mumbai"}
                assert (
                    await client.post(path + "/responses", headers=headers, json=conflict)
                ).status_code == 409
                view = await wait_for_state({"saved", "error"})
            assert view["state"] == "saved", view
            reloaded = await product.service.repository.get(record.start.principal, identity)
            assert reloaded.start.agent_run_id == original_run
            assert reloaded.canonical_version == 1 and reloaded.canonical_ref
            assert view["title"] and view["description"]
            assert "canonical_ref" not in view and "agent_run_id" not in view
            assert "monitoring" not in str(view).lower()

            async def presentation_calls():
                async with app.database.transaction() as connection:
                    cursor = await connection.execute(
                        "SELECT count(*) AS calls FROM pii.test_provider_calls "
                        "WHERE operation_ref LIKE 'presentation:%%'"
                    )
                    return (await cursor.fetchone())["calls"]

            paid_before_reads = await presentation_calls()
            for _ in range(3):
                assert (await client.get(path, headers=headers)).json() == view
                assert (await client.get("/api/v1/tracking", headers=headers)).status_code == 200
            assert await presentation_calls() == paid_before_reads
            listed = await client.get("/api/v1/tracking", headers=headers)
            assert identity in {item["id"] for item in listed.json()["items"]}
            etag = (await client.get(path, headers=headers)).headers["etag"]
            change_headers = {**headers, "If-Match": etag}
            diagnostic = await client.get(path + "/workbench", headers=change_headers)
            assert diagnostic.status_code == 200, diagnostic.json()
            details = diagnostic.json()
            assert details["canonical"]["version"] == 1
            assert details["canonical"]["canonical_ref"] == reloaded.canonical_ref
            assert details["research_status"] == "NOT_RESEARCHED"
            turns = details["conversation"]["turns"]
            assert turns[0]["role"] == "user" and turns[0]["text"] == message
            if message == "clarify":
                assert [turn["role"] for turn in turns] == ["user", "assistant", "user"]
                assert turns[-1]["text"] == "Pune"
                assert turns[1]["recorded_at"] is None
            assert (
                await client.get(
                    path + "/workbench",
                    headers={
                        "Authorization": "Bearer foreign",
                        "If-Match": etag,
                    },
                )
            ).status_code == 404
            assert await presentation_calls() == paid_before_reads
            edit = {"message": "clarify" if message == "clarify" else "direct updated"}
            for foreign_route in ("/changes", "/responses"):
                foreign_body = (
                    edit
                    if foreign_route == "/changes"
                    else {"question_id": "q_" + "a" * 64, "message": "foreign"}
                )
                assert (
                    await client.post(
                        path + foreign_route,
                        headers={"Authorization": "Bearer foreign", "If-Match": etag},
                        json=foreign_body,
                    )
                ).status_code == 404
            original_start = product.service.orchestrator.start

            async def lost_ack(record):
                await original_start(record)
                raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "lost_edit_ack")

            product.service.orchestrator.start = lost_ack
            response = await client.post(path + "/changes", headers=change_headers, json=edit)
            assert response.status_code == 503
            reserved = await product.service.repository.get(record.start.principal, identity)
            assert not reserved.admitted and reserved.start.agent_run_id != original_run
            product.service.orchestrator.start = original_start
            response = await client.post(path + "/changes", headers=change_headers, json=edit)
            assert response.status_code == 202, response.json()
            revised = await wait_for_state({"needs_input", "saved", "error"})
            if message == "clarify":
                assert revised["state"] == "needs_input", revised
                assert (
                    await client.post(path + "/responses", headers=headers, json=answer)
                ).status_code == 409
                revised_answer = {"question_id": revised["question"]["id"], "message": "Mumbai"}
                assert (
                    await client.post(path + "/responses", headers=headers, json=revised_answer)
                ).status_code == 202
                revised = await wait_for_state({"saved", "error"})
            assert revised["state"] == "saved", revised
            assert (
                await client.post(path + "/changes", headers=change_headers, json=edit)
            ).status_code == 202
            assert (
                await client.post(
                    path + "/changes", headers=change_headers, json={"message": "different change"}
                )
            ).status_code == 409
            reloaded = await product.service.repository.get(record.start.principal, identity)
            assert reloaded.id == identity and reloaded.start.agent_run_id != original_run
            assert reloaded.canonical_version == 2
            assert (
                await client.get(path + "/workbench", headers=change_headers)
            ).status_code == 409
            new_etag = (await client.get(path, headers=headers)).headers["etag"]
            diagnostic = await client.get(
                path + "/workbench", headers={**headers, "If-Match": new_etag}
            )
            assert diagnostic.status_code == 200, diagnostic.json()
            assert diagnostic.json()["canonical"]["version"] == 2
            if message == "clarify":
                assert [
                    turn["text"]
                    for turn in diagnostic.json()["conversation"]["turns"]
                    if turn["role"] == "user"
                ] == ["clarify", "Pune", "clarify", "Mumbai"]
            from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
            from pib.adapters.postgres.database import Database

            canonical = PostgresCanonicalIntentRepository(Database(DSN))
            history = await canonical.get_version(
                record.start.principal, record.start.input["conversation_id"], 1
            )
            assert history is not None
            assert (
                await canonical.get_version(
                    record.start.principal, record.start.input["conversation_id"], 2
                )
            ) is not None
            assert (
                await client.delete(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            assert (await client.delete(path, headers=headers)).status_code == 204
            assert (await client.get(path, headers=headers)).status_code == 404
            assert (
                await client.get(path + "/workbench", headers={**headers, "If-Match": new_etag})
            ).status_code == 404
            assert (
                await client.post(path + "/changes", headers=change_headers, json=edit)
            ).status_code == 404
            assert identity not in {
                item["id"]
                for item in (await client.get("/api/v1/tracking", headers=headers)).json()["items"]
            }
            assert (await client.delete(path, headers=headers)).status_code == 404
            for version in (1, 2):
                retained = await canonical.get_version(
                    record.start.principal, record.start.input["conversation_id"], version
                )
                assert retained is not None
                if version == 1:
                    assert retained == history
            assert (await product.service.orchestrator.status(reloaded)).status == "COMPLETED"

    run(exercise())


@pytest.mark.parametrize("lost_ack", [None, "cancel", "completion", "already_cancelled"])
def test_remove_waiting_execution_cancels_and_recovers(worker, lost_ack):  # noqa: F811
    worker()
    app = application(DSN)
    api = product_api(app, Authentication())

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            created = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": "clarify"}
            )
            identity = created.json()["id"]
            path = "/api/v1/tracking/" + identity
            async with asyncio.timeout(45):
                while True:
                    response = await client.get(path, headers=headers)
                    view = response.json()
                    if view.get("state") == "needs_input":
                        break
                    await asyncio.sleep(0.2)
            record = await api.service.owned(Principal(user_id="runtime-test:owner"), identity)
            assert (
                await client.delete(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            assert (await api.service.orchestrator.status(record)).status == "WAITING_FOR_USER"
            if lost_ack == "already_cancelled":
                await api.service.orchestrator.cancel(record)
            if lost_ack in {"cancel", "completion"}:
                if lost_ack == "cancel":
                    target = api.service.orchestrator.runtime
                    original = target.cancel
                else:
                    target = api.service.repository
                    original = target.complete_removal

                async def lost(request):
                    await original(request)
                    raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "lost_remove_ack")

                setattr(target, "cancel" if lost_ack == "cancel" else "complete_removal", lost)
                assert (await client.delete(path, headers=headers)).status_code == 503
                assert (await client.get(path, headers=headers)).status_code == 404
                setattr(target, "cancel" if lost_ack == "cancel" else "complete_removal", original)
                # Fresh application after crash, not an in-memory command retry.
                fresh = product_api(application(DSN), Authentication())
                await fresh.service.reconcile_removals()
                assert (await fresh.service.orchestrator.status(record)).status == "CANCELLED"
                assert (await client.delete(path, headers=headers)).status_code == 404
            else:
                assert (await client.delete(path, headers=headers)).status_code == 204
            assert (
                await client.post(
                    path + "/responses",
                    headers=headers,
                    json={"question_id": view["question"]["id"], "message": "Pune"},
                )
            ).status_code == 404
            assert (await client.get(path, headers=headers)).status_code == 404
            assert (await api.service.orchestrator.status(record)).status == "CANCELLED"
            # The tombstone neither erases runtime evidence nor revives visibility.
            assert await api.service.repository.get(record.start.principal, identity) is None

    run(exercise())


def test_remove_running_model_call_cancels_and_late_completion_cannot_revive(worker):  # noqa: F811
    worker()
    app = application(DSN)
    api = product_api(app, Authentication())

    async def exercise():
        principal = Principal(user_id="runtime-test:owner")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            created = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": "running-removal"}
            )
            identity = created.json()["id"]
            record = await api.service.owned(principal, identity)
            async with asyncio.timeout(45):
                while True:
                    async with app.database.transaction() as connection:
                        cursor = await connection.execute(
                            "SELECT to_regclass('pii.test_provider_calls') AS relation"
                        )
                        if (await cursor.fetchone())["relation"] is None:
                            await asyncio.sleep(0.1)
                            continue
                        cursor = await connection.execute(
                            "SELECT 1 FROM pii.test_provider_calls WHERE operation_ref LIKE %s",
                            (record.start.agent_run_id + ":%",),
                        )
                        if await cursor.fetchone():
                            break
                    await asyncio.sleep(0.1)
            assert (await api.service.orchestrator.status(record)).status == "RUNNING"
            path = "/api/v1/tracking/" + identity
            assert (await client.delete(path, headers=headers)).status_code == 204
            assert (await api.service.orchestrator.status(record)).status == "CANCELLED"
            await asyncio.sleep(5.5)  # allow the already-active provider call to return
            assert (await api.service.orchestrator.status(record)).status == "CANCELLED"
            assert (await client.get(path, headers=headers)).status_code == 404
            assert (await client.delete(path, headers=headers)).status_code == 404
            assert identity not in {
                item["id"]
                for item in (await client.get("/api/v1/tracking", headers=headers)).json()["items"]
            }

    run(exercise())
