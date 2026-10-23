"""Read-only post-restart witness against persisted cohort state, not reconstructed fixtures."""

import asyncio
import contextlib
import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.identity.models import Principal
from scripts.test_stack_diagnostics import event
from scripts.test_stack_files import atomic_write
from tests.local_cohort.support import PERSONAS

pytestmark = pytest.mark.skipif(not os.environ.get("PII_TEST_RUN"), reason="owned TEST required")


@contextlib.contextmanager
def stage(name: str) -> Iterator[None]:
    """Only caller-owned stage names/categories, never exception text or payloads."""
    event("cohort_restart_stage", stage=name, outcome="started")
    try:
        yield
    except Exception as error:
        category = (
            "connection"
            if isinstance(error, httpx.ConnectError)
            else "timeout"
            if isinstance(error, (TimeoutError, httpx.TimeoutException))
            else "assertion"
            if isinstance(error, AssertionError)
            else "other"
        )
        event("cohort_restart_stage", stage=name, outcome="failed", category=category)
        raise
    else:
        event("cohort_restart_stage", stage=name, outcome="passed")


async def wait_for_runner(client: httpx.AsyncClient, *, timeout_seconds: float = 50):
    """Retry startup transport failures only, within one overall deadline."""
    async with asyncio.timeout(timeout_seconds):
        while True:
            try:
                response = await client.get("/__test/identity")
            except (httpx.ConnectError, httpx.TimeoutException):
                pass
            else:
                if response.status_code == 200:
                    return response
            await asyncio.sleep(0.3)


async def require_owned_runner(client, manifest):
    with stage("readiness"):
        response = await wait_for_runner(client)
    with stage("runner_identity"):
        assert response.json() == {"project": manifest["project"], "app_id": manifest["app_id"]}


async def verify_persisted_owners(client, database, manifest, before):
    repository = PostgresTrackingRepository(database)
    history = PostgresConversationHistory(database)
    outcomes = []
    for p in PERSONAS:
        with stage("journey_evidence"):
            steps = before["users"][p["id"]]["steps"]
            assert len(steps) == 8 and all(s["outcome"] == "PASS" for s in steps)
            expected = steps[-1]
        headers = {"Authorization": "Bearer " + p["token"]}
        path = "/api/v1/tracking/" + expected["tracking_id"]
        with stage("tracking_snapshot"):
            assert (await client.get(path, headers=headers)).json() == expected["tracking"]
        with stage("knowledge_snapshot"):
            assert (await client.get("/api/v1/knowledge", headers=headers)).json() == expected[
                "knowledge"
            ]
        with stage("research_status"):
            research = (
                await client.get(path + "/research/" + expected["research_run"], headers=headers)
            ).json()
            assert research["status"] == expected["research_status"]
        with stage("tracking_record"):
            record = await repository.get(
                Principal(user_id="runtime-test:" + manifest["project"] + ":" + p["token"]),
                expected["tracking_id"],
            )
            assert record is not None
        with stage("dialogue_digest"):
            retained = await history.read(record)
            assert (
                hashlib.sha256(retained.model_dump_json().encode()).hexdigest()
                == expected["dialogue_sha256"]
            )
        other = {"Authorization": "Bearer " + PERSONAS[(PERSONAS.index(p) + 1) % 8]["token"]}
        with stage("foreign_owner"):
            assert (await client.get(path, headers=other)).status_code == 404
        outcomes.append({"persona": p["id"], "result": "PASS"})
    return outcomes


def test_all_owners_after_runner_restart() -> None:
    async def exercise() -> None:
        evidence = Path(os.environ["PII_TEST_EVIDENCE"])
        with stage("load_evidence"):
            before = json.loads((evidence / "cohort.json").read_text())
            manifest = json.loads(Path("/test/manifest.json").read_text())
        with stage("database_client"):
            database = Database(manifest["dsn"])
        try:
            async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=15) as client:
                await require_owned_runner(client, manifest)
                outcomes = await verify_persisted_owners(client, database, manifest, before)
        finally:
            with stage("database_close"):
                await database.close()
        with stage("restart_receipt"):
            atomic_write(evidence / "cohort-restart.json", json.dumps(outcomes, indent=2).encode())

    asyncio.run(exercise())
