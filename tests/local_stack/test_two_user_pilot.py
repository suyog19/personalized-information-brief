"""Three chronological product interactions per synthetic owner; no semantic claim."""

import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.identity.models import Principal

PERSONAS = json.loads(Path(__file__).with_name("personas-v1.json").read_text())
pytestmark = pytest.mark.skipif(
    not os.environ.get("PII_TEST_RUN"), reason="owned local TEST stack required"
)


@pytest.mark.parametrize("persona", PERSONAS, ids=[p["id"] for p in PERSONAS])
def test_three_interactions(persona):
    async def exercise():
        manifest = json.loads(Path("/test/manifest.json").read_text())
        database = Database(manifest["dsn"])
        principal = Principal(
            user_id="runtime-test:" + manifest["project"] + ":" + persona["token"]
        )
        repository = PostgresTrackingRepository(database)
        history = PostgresConversationHistory(database)
        headers = {"Authorization": "Bearer " + persona["token"]}
        other = {
            "Authorization": "Bearer " + ("foreign" if persona["token"] == "owner" else "owner")
        }
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=10) as client:
            # Desired owner controls are NOT applied by this disconnected composition.
            controls = await client.post(
                "/api/v1/knowledge/controls",
                headers=headers,
                json={
                    **persona["consent"],
                    "expected_generation": 0,
                    "idempotency_key": persona["id"],
                },
            )
            assert controls.status_code == 503
            assert (await client.get("/api/v1/knowledge", headers=headers)).json() == {
                "status": "UNAVAILABLE"
            }
            created = await client.post(
                "/api/v1/tracking",
                headers=headers,
                json={
                    "message": persona["initial"],
                    "learn_from_conversation": True,
                },
            )
            assert created.status_code == 202
            identity = created.json()["id"]
            path = "/api/v1/tracking/" + identity

            async def settled(expected):
                async with asyncio.timeout(55):
                    while True:
                        response = await client.get(path, headers=headers)
                        assert response.status_code == 200
                        state = response.json()["state"]
                        assert state != "error"
                        if state == expected:
                            return response
                        await asyncio.sleep(0.2)

            first = await settled("needs_input")
            record = await repository.get(principal, identity)
            assert record is not None and record.learning_generation is None
            run_id = record.start.agent_run_id
            before = await history.read(record)
            assert persona["initial"] in [t.text for t in before.turns]
            # Bidirectional read, list, response, change and removal isolation.
            assert (await client.get(path, headers=other)).status_code == 404
            assert identity not in {
                i["id"]
                for i in (await client.get("/api/v1/tracking", headers=other)).json()["items"]
            }
            answer = {"question_id": first.json()["question"]["id"], "message": persona["answer"]}
            assert (
                await client.post(path + "/responses", headers=other, json=answer)
            ).status_code == 404
            assert (await client.delete(path, headers=other)).status_code == 404
            # Interaction 2 resumes the same durable operation, with idempotent replay.
            assert (
                await client.post(path + "/responses", headers=headers, json=answer)
            ).status_code == 202
            assert (
                await client.post(path + "/responses", headers=headers, json=answer)
            ).status_code == 202
            saved = await settled("saved")
            record = await repository.get(principal, identity)
            assert record is not None and record.start.agent_run_id == run_id
            assert record.canonical_version == 1
            retained = await history.read(record)
            texts = [t.text for t in retained.turns]
            assert texts.count(persona["initial"]) == texts.count(persona["answer"]) == 1
            assert set(t.evidence_ref for t in before.turns) <= set(
                t.evidence_ref for t in retained.turns
            )
            # New HTTP session confirms durable state independent of client memory.
            async with httpx.AsyncClient(base_url=client.base_url, timeout=10) as fresh:
                assert (await fresh.get(path, headers=headers)).json() == saved.json()
            etag = saved.headers["etag"]
            change = {"message": persona["change"]}
            assert (
                await client.post(
                    path + "/changes", headers={**other, "If-Match": etag}, json=change
                )
            ).status_code == 404
            # Interaction 3 requests an explicit preference override; only storage is asserted.
            assert (
                await client.post(
                    path + "/changes", headers={**headers, "If-Match": etag}, json=change
                )
            ).status_code == 202
            latest = await settled("saved")
            assert latest.headers["etag"] != etag
            assert (
                await client.post(
                    path + "/changes",
                    headers={**headers, "If-Match": etag},
                    json={"message": "stale overwrite"},
                )
            ).status_code == 409
            updated = await repository.get(principal, identity)
            assert updated is not None and updated.canonical_version == 2
            after = await history.read(updated)
            assert all(
                text in [t.text for t in after.turns] for text in texts + [persona["change"]]
            )
            assert all(t in after.turns for t in retained.turns)
            assert not any(
                k in latest.json() for k in ("canonical_ref", "agent_run_id", "owner_scope")
            )
            assert (await client.get(path + "/research", headers=headers)).json() == {
                "available": False,
                "run": None,
            }
        await database.close()

    asyncio.run(exercise())
