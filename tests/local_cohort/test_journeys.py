"""Eight owner journeys, eight declared interaction sessions each; fixture semantics only."""

import asyncio
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import Principal
from scripts.test_stack_files import atomic_write
from tests.local_cohort.support import PERSONAS, WORLD, Authorization, retrieval
from tests.phase7_support import Fence, Privacy

pytestmark = pytest.mark.skipif(not os.environ.get("PII_TEST_RUN"), reason="owned TEST required")


def progress(persona: str, number: int, action: str, outcome: str, **values: Any) -> None:
    path = Path(os.environ["PII_TEST_EVIDENCE"]) / "cohort.json"
    data = (
        json.loads(path.read_text())
        if path.exists()
        else {"version": "cohort-execution-v1", "users": {}}
    )
    user = data["users"].setdefault(persona, {"steps": []})
    row = {"interaction": number, "action": action, "outcome": outcome, **values}
    if user["steps"] and user["steps"][-1]["interaction"] == number:
        user["steps"][-1] = row
    else:
        user["steps"].append(row)
    atomic_write(path, json.dumps(data, indent=2).encode())


@pytest.mark.parametrize("persona", PERSONAS, ids=[p["id"] for p in PERSONAS])
def test_eight_interactions(persona: dict[str, Any]) -> None:
    async def exercise() -> None:
        manifest = json.loads(Path("/test/manifest.json").read_text())
        assert manifest["profile"] == "cohort-v1"
        database = Database(manifest["dsn"])
        principal = Principal(
            user_id="runtime-test:" + manifest["project"] + ":" + persona["token"]
        )
        repository = PostgresTrackingRepository(database)
        knowledge = PostgresUserKnowledgeRepository(database)
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(knowledge, Privacy()),
            Authorization(manifest["project"]),
            Fence(),
            TrackingTaskScope(repository),
        )
        history = PostgresConversationHistory(database)
        own = {"Authorization": "Bearer " + persona["token"]}
        other = {"Authorization": "Bearer " + PERSONAS[(PERSONAS.index(persona) + 1) % 8]["token"]}
        index = PERSONAS.index(persona)
        edited = index % 2 == 0
        initial = (
            "clarify: fixture="
            + persona["id"]
            + ";epoch=1. "
            + persona["topic"]
            + ". Sources: "
            + persona["sources"]
            + ". Recurrence: "
            + persona["recurrence"]
            + ". "
            + persona["communication"]
        )
        answer = "Only the stated scope; retain uncertainty and original source attribution."
        change = (
            "fixture=" + persona["id"] + ";epoch=2. For this task use detailed evidence "
            "regardless of my usual communication preference."
        )
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=15) as client:

            async def view() -> dict[str, Any]:
                response = await client.get("/api/v1/knowledge", headers=own)
                assert response.status_code == 200
                return response.json()

            progress(persona["id"], 1, "onboard-controls", "RUNNING")
            before = await view()
            assert before["status"] == "EMPTY" and before["narratives"] == []
            configured = await client.post(
                "/api/v1/knowledge/controls",
                headers=own,
                json={
                    **persona["controls"],
                    "expected_generation": before["generation"],
                    "idempotency_key": "initial-controls",
                },
            )
            assert configured.status_code == 200
            controls = configured.json()
            assert all(controls["controls"][k] == v for k, v in persona["controls"].items())
            assert await view() == controls
            progress(persona["id"], 1, "onboard-controls", "PASS", effective=controls["controls"])

            progress(persona["id"], 2, "explicit-profile-management", "RUNNING")
            correction = await client.post(
                "/api/v1/knowledge/corrections",
                headers=own,
                json={
                    "statement": persona["knowledge"],
                    "expected_generation": controls["generation"],
                    "idempotency_key": "profile",
                },
            )
            assert correction.status_code == 202
            correction_path = "/api/v1/knowledge/corrections/" + correction.json()["id"]
            async with asyncio.timeout(50):
                while True:
                    done = await client.get(correction_path, headers=own)
                    assert done.status_code == 200
                    if done.json()["status"] in {"COMPLETED", "FAILED"}:
                        break
                    await asyncio.sleep(0.2)
            assert done.json()["status"] == "COMPLETED"
            assert (await client.get(correction_path, headers=other)).status_code == 404
            seeded = await view()
            assert [n["prose"] for n in seeded["narratives"]] == [persona["knowledge"]]
            assert all(seeded["controls"][k] == v for k, v in persona["controls"].items())
            progress(
                persona["id"],
                2,
                "explicit-profile-management",
                "PASS",
                generation=seeded["generation"],
            )

            progress(persona["id"], 3, "create-and-clarify", "RUNNING")
            created = await client.post(
                "/api/v1/tracking",
                headers=own,
                json={
                    "message": initial,
                    "learn_from_conversation": not persona["controls"]["learning_enabled"],
                },
            )
            assert created.status_code == 202
            identity = created.json()["id"]
            path = "/api/v1/tracking/" + identity

            async def settled(expected: str) -> httpx.Response:
                async with asyncio.timeout(55):
                    while True:
                        response = await client.get(path, headers=own)
                        assert response.status_code == 200
                        assert response.json()["state"] != "error"
                        if response.json()["state"] == expected:
                            return response
                        await asyncio.sleep(0.2)

            first = await settled("needs_input")
            record = await repository.get(principal, identity)
            assert record is not None
            run_id = record.start.agent_run_id
            assert (record.learning_generation is not None) == persona["controls"][
                "learning_enabled"
            ]
            context = await retrieval(capability, principal, identity)
            assert [n.prose for n in context.narratives] == (
                [persona["knowledge"]] if persona["controls"]["personalization_enabled"] else []
            )
            fixture_log = Path(os.environ["PII_TEST_EVIDENCE"]) / "cohort-fixtures.jsonl"
            observed = [json.loads(line) for line in fixture_log.read_text().splitlines()]
            advisory = [
                row
                for row in observed
                if row["kind"] == "advisory" and row["operation"].startswith(run_id)
            ]
            assert advisory
            expected_ids = (
                ["profile-" + persona["id"]]
                if persona["controls"]["personalization_enabled"]
                else []
            )
            assert all(row["narrative_ids"] == expected_ids for row in advisory)
            assert (
                await retrieval(
                    capability,
                    Principal(
                        user_id="runtime-test:"
                        + manifest["project"]
                        + ":"
                        + PERSONAS[(index + 1) % 8]["token"]
                    ),
                    identity,
                )
            ).outcome == "UNAVAILABLE"
            assert (await client.get(path, headers=other)).status_code == 404
            assert identity not in {
                i["id"]
                for i in (await client.get("/api/v1/tracking", headers=other)).json()["items"]
            }
            assert (await client.delete(path, headers=other)).status_code == 404
            progress(
                persona["id"],
                3,
                "create-and-clarify",
                "PASS",
                tracking_id=identity,
                learning_generation=record.learning_generation,
                retrieval=context.outcome,
                narrative_ids=[n.id for n in context.narratives],
            )

            progress(persona["id"], 4, "answer-and-resume", "RUNNING")
            body = {"question_id": first.json()["question"]["id"], "message": answer}
            assert (
                await client.post(path + "/responses", headers=other, json=body)
            ).status_code == 404
            assert (
                await client.post(path + "/responses", headers=own, json=body)
            ).status_code == 202
            assert (
                await client.post(path + "/responses", headers=own, json=body)
            ).status_code == 202
            assert (
                await client.post(
                    path + "/responses", headers=own, json={**body, "message": "conflicting answer"}
                )
            ).status_code == 409
            saved = await settled("saved")
            if persona["controls"]["learning_enabled"]:
                async with asyncio.timeout(20):
                    while not any(
                        row["kind"] == "learning"
                        and row["persona"] == persona["id"]
                        and row["mode"] == "IMMEDIATE"
                        for row in [
                            json.loads(line) for line in fixture_log.read_text().splitlines()
                        ]
                    ):
                        await asyncio.sleep(0.2)
            else:
                assert not any(
                    row["kind"] == "learning"
                    and row["persona"] == persona["id"]
                    and row["mode"] != "CORRECTION"
                    for row in [json.loads(line) for line in fixture_log.read_text().splitlines()]
                )
            record = await repository.get(principal, identity)
            assert (
                record is not None
                and record.start.agent_run_id == run_id
                and record.canonical_version == 1
            )
            retained = await history.read(record)
            assert [t.text for t in retained.turns].count(initial) == 1
            assert [t.text for t in retained.turns].count(answer) == 1
            async with httpx.AsyncClient(base_url=client.base_url, timeout=15) as fresh:
                assert (await fresh.get(path, headers=own)).json() == saved.json()
            progress(persona["id"], 4, "answer-and-resume", "PASS", canonical_version=1)

            async def investigate(
                number: int, epoch: int, rerun: str | None = None
            ) -> dict[str, Any]:
                progress(persona["id"], number, "research-epoch-" + str(epoch), "RUNNING")
                response = await client.get(path, headers=own)
                h = {**own, "If-Match": response.headers["etag"]}
                body = {"rerun_of": rerun} if rerun else {}
                assert (
                    await client.post(
                        path + "/research",
                        headers={**other, "If-Match": response.headers["etag"]},
                        json=body,
                    )
                ).status_code == 404
                started = await client.post(path + "/research", headers=h, json=body)
                assert started.status_code == 202
                ref = started.json()["run_id"]
                # Identical submission replays the admitted operation.
                replay = await client.post(path + "/research", headers=h, json=body)
                assert replay.status_code == 202 and replay.json()["run_id"] == ref
                async with asyncio.timeout(65):
                    while True:
                        current = await client.get(path + "/research/" + ref, headers=own)
                        assert current.status_code == 200
                        result = current.json()
                        if result["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                            break
                        await asyncio.sleep(0.2)
                snapshot = WORLD["timelines"][persona["id"]][epoch - 1]
                assert result["status"] == "COMPLETED"
                assert result["publication"]["eligible"] == (snapshot["mode"] != "veto")
                assert len(result["observations"]) == int(snapshot["source_exists"])
                if result["outcome"] is not None:
                    assert result["outcome"]["assessment"] == (
                        "INCONCLUSIVE"
                        if snapshot["mode"] == "inconclusive"
                        else "PARTIAL"
                        if snapshot["mode"] == "partial"
                        else "SUFFICIENT"
                    )
                    if snapshot["source_exists"]:
                        assert result["outcome"]["findings"][0]["claim"] == snapshot["claim"]
                assert (
                    await client.get(path + "/research/" + ref, headers=other)
                ).status_code == 404
                assert result["usage"].get("programme_unresolved_cost_usd", 0) == 0
                progress(
                    persona["id"],
                    number,
                    "research-epoch-" + str(epoch),
                    "PASS",
                    run_id=ref,
                    publication=result["publication"],
                    assessment=result["outcome"]["assessment"] if result["outcome"] else None,
                    observation_count=len(result["observations"]),
                    source_epoch=epoch,
                )
                return result

            first_research = await investigate(5, 1)
            progress(persona["id"], 6, "edit-or-revisit", "RUNNING")
            etag = (await client.get(path, headers=own)).headers["etag"]
            assert (
                await client.post(
                    path + "/changes", headers={**other, "If-Match": etag}, json={"message": change}
                )
            ).status_code == 404
            if edited:
                assert (
                    await client.post(
                        path + "/changes",
                        headers={**own, "If-Match": etag},
                        json={"message": change},
                    )
                ).status_code == 202
                saved = await settled("saved")
                assert saved.headers["etag"] != etag
                assert (
                    await client.post(
                        path + "/changes",
                        headers={**own, "If-Match": etag},
                        json={"message": "stale edit"},
                    )
                ).status_code == 409
                old = (
                    await client.get(path + "/research/" + first_research["run_id"], headers=own)
                ).json()
                assert old["status"] == "SUPERSEDED" and old["publication"]["eligible"] is False
            else:
                # Follow-up reuses exactly the current intent, not a silent edit.
                saved = await client.get(path, headers=own)
                assert (
                    await client.post(
                        path + "/changes",
                        headers={**own, "If-Match": '"' + "0" * 32 + '"'},
                        json={"message": "stale edit"},
                    )
                ).status_code == 409
            record = await repository.get(principal, identity)
            assert record is not None and record.canonical_version == (2 if edited else 1)
            later_history = await history.read(record)
            assert all(t in later_history.turns for t in retained.turns)
            if edited:
                assert change in [t.text for t in later_history.turns]
            progress(
                persona["id"],
                6,
                "edit-or-revisit",
                "PASS",
                edited=edited,
                canonical_version=record.canonical_version,
            )
            second = await investigate(7, 2, None if edited else first_research["run_id"])
            if not edited:
                old = (
                    await client.get(path + "/research/" + first_research["run_id"], headers=own)
                ).json()
                assert old["outcome"] == first_research["outcome"]
                assert old["observations"] == first_research["observations"]
            # Unsupported composition features are observed explicitly, not accepted.
            monitor = await client.get(path + "/monitoring", headers=own)
            assert monitor.json()["status"] == "NOT_MONITORED"
            assert (
                await client.post(
                    path + "/briefs/brf_" + "0" * 32 + "/feedback", headers=other, json={}
                )
            ).status_code == 404

            progress(persona["id"], 8, "independent-controls-and-revocation", "RUNNING")
            stable_others = {}
            for p in PERSONAS:
                if p["id"] != persona["id"]:
                    stable_others[p["id"]] = (
                        await client.get(
                            "/api/v1/knowledge", headers={"Authorization": "Bearer " + p["token"]}
                        )
                    ).json()
            current = await view()
            old_controls = current["controls"]
            toggle = {
                "learning_enabled": not old_controls["learning_enabled"],
                "personalization_enabled": old_controls["personalization_enabled"],
                "expected_generation": current["generation"],
                "idempotency_key": "toggle-learning",
            }
            response = await client.post("/api/v1/knowledge/controls", headers=own, json=toggle)
            assert response.status_code == 200
            current = response.json()
            assert current["controls"]["learning_enabled"] != old_controls["learning_enabled"]
            assert (
                current["controls"]["personalization_enabled"]
                == old_controls["personalization_enabled"]
            )
            assert (
                await client.post(
                    "/api/v1/knowledge/controls",
                    headers=own,
                    json={**toggle, "idempotency_key": "stale-toggle"},
                )
            ).status_code == 409
            response = await client.post(
                "/api/v1/knowledge/controls",
                headers=own,
                json={
                    "learning_enabled": current["controls"]["learning_enabled"],
                    "personalization_enabled": not old_controls["personalization_enabled"],
                    "expected_generation": current["generation"],
                    "idempotency_key": "toggle-personalization",
                },
            )
            assert response.status_code == 200
            current = response.json()
            context = await retrieval(capability, principal, identity)
            assert bool(context.narratives) == current["controls"]["personalization_enabled"]
            if index % 2 == 1:
                response = await client.post(
                    "/api/v1/knowledge/clear",
                    headers=own,
                    json={
                        "expected_generation": current["generation"],
                        "idempotency_key": "clear-profile",
                    },
                )
                assert response.status_code == 200
                assert response.json()["deletion"]["logically_revoked"]
                current = await view()
                assert current["narratives"] == []
                assert (await retrieval(capability, principal, identity)).narratives == ()
            for p in PERSONAS:
                if p["id"] in stable_others:
                    assert (
                        await client.get(
                            "/api/v1/knowledge", headers={"Authorization": "Bearer " + p["token"]}
                        )
                    ).json() == stable_others[p["id"]]
            assert await view() == current
            progress(
                persona["id"],
                8,
                "independent-controls-and-revocation",
                "PASS",
                effective=current["controls"],
                generation=current["generation"],
                tracking_id=identity,
                tracking=(await client.get(path, headers=own)).json(),
                knowledge=current,
                research_run=second["run_id"],
                research_status=second["status"],
                edited=edited,
                dialogue_sha256=hashlib.sha256(
                    later_history.model_dump_json().encode()
                ).hexdigest(),
                recurrence="BLOCKED: monitoring not composed",
                feedback="BLOCKED: briefs not composed",
            )
        await database.close()

    asyncio.run(exercise())
