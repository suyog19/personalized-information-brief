"""Read-only post-restart witness against persisted cohort state, not reconstructed fixtures."""

import asyncio
import hashlib
import json
import os
from pathlib import Path

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.identity.models import Principal
from scripts.test_stack_files import atomic_write
from tests.local_cohort.support import PERSONAS

pytestmark = pytest.mark.skipif(not os.environ.get("PII_TEST_RUN"), reason="owned TEST required")


def test_all_owners_after_runner_restart() -> None:
    async def exercise() -> None:
        evidence = Path(os.environ["PII_TEST_EVIDENCE"])
        before = json.loads((evidence / "cohort.json").read_text())
        manifest = json.loads(Path("/test/manifest.json").read_text())
        database = Database(manifest["dsn"])
        repository = PostgresTrackingRepository(database)
        history = PostgresConversationHistory(database)
        outcomes = []
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=15) as client:
            async with asyncio.timeout(50):
                while (await client.get("/healthz")).status_code != 200:
                    await asyncio.sleep(0.3)
            for p in PERSONAS:
                steps = before["users"][p["id"]]["steps"]
                assert len(steps) == 8 and all(s["outcome"] == "PASS" for s in steps)
                expected = steps[-1]
                headers = {"Authorization": "Bearer " + p["token"]}
                path = "/api/v1/tracking/" + expected["tracking_id"]
                assert (await client.get(path, headers=headers)).json() == expected["tracking"]
                assert (await client.get("/api/v1/knowledge", headers=headers)).json() == expected[
                    "knowledge"
                ]
                research = (
                    await client.get(
                        path + "/research/" + expected["research_run"], headers=headers
                    )
                ).json()
                assert research["status"] == expected["research_status"]
                record = await repository.get(
                    Principal(user_id="runtime-test:" + manifest["project"] + ":" + p["token"]),
                    expected["tracking_id"],
                )
                assert record is not None
                retained = await history.read(record)
                assert (
                    hashlib.sha256(retained.model_dump_json().encode()).hexdigest()
                    == expected["dialogue_sha256"]
                )
                other = {
                    "Authorization": "Bearer " + PERSONAS[(PERSONAS.index(p) + 1) % 8]["token"]
                }
                assert (await client.get(path, headers=other)).status_code == 404
                outcomes.append({"persona": p["id"], "result": "PASS"})
        await database.close()
        atomic_write(evidence / "cohort-restart.json", json.dumps(outcomes, indent=2).encode())

    asyncio.run(exercise())
