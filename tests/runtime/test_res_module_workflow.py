"""RES module acceptance: actual Dapr/PostgreSQL, scripted semantics only."""

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from pib.core.errors import PortError

sys.path.insert(0, str(Path(__file__).parent))
import res_module_support as module  # noqa: E402
import test_integrated_research_workflow as journey  # noqa: E402
import test_portfolio_research_workflow as portfolio_journey  # noqa: E402

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="real PostgreSQL/Dapr required"
)


@pytest.fixture
def module_worker(tmp_path):
    processes = []

    def start():
        ready = tmp_path / (uuid4().hex + ".ready")
        log = (tmp_path / (uuid4().hex + ".log")).open("w", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, "tests/runtime/res_module_support.py"],
            env={**os.environ, "PIB_TEST_WORKER_READY": str(ready)},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        processes.append((process, log))
        deadline = time.monotonic() + 30
        while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.1)
        if not ready.exists():
            log.flush()
            pytest.fail("RES module TEST worker failed: " + Path(log.name).read_text())

    yield start
    for process, log in processes:
        journey.stop_process(process)
        log.close()


async def attribution(case):
    from pib.adapters.postgres.database import Database

    database = Database(DSN)
    async with database.transaction() as cx:
        rows = await (
            await cx.execute(
                "SELECT DISTINCT e.body FROM pii.research_events e "
                "JOIN pii.test_integrated_research_calls c ON c.run_ref=e.run_ref "
                "WHERE c.kind=%s AND e.body->>'kind'='research.decision'",
                ("module:" + case,),
            )
        ).fetchall()
    await database.close()
    return [row["body"] for row in rows]


async def domain_journey(case):
    app, research, program = module.application(DSN)
    await module.portfolio.base.install(app, program)
    authentication = journey.Authentication()
    product = journey.product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    token = "resmodule-" + uuid4().hex
    principal = journey.Principal(user_id="runtime-test:" + token)
    product.workbench.dev_owners = frozenset({principal})
    api = journey.RuntimeAPI(app, authentication, product=product)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://test"
    ) as client:
        headers = {"Authorization": "Bearer " + token}
        created = await client.post(
            "/api/v1/tracking", headers=headers, json={"message": module.NEEDS[case]}
        )
        assert created.status_code == 202, created.json()
        path = "/api/v1/tracking/" + created.json()["id"]
        async with asyncio.timeout(60):
            while True:
                await product.service.reconcile_presentations()
                saved = await client.get(path, headers=headers)
                if saved.json()["state"] in {"saved", "error"}:
                    assert saved.json()["state"] == "saved", saved.json()
                    break
                await asyncio.sleep(0.2)
        launched = await client.post(
            path + "/research", headers={**headers, "If-Match": saved.headers["etag"]}, json={}
        )
        assert launched.status_code == 202, launched.json()
        route = path + "/research/" + launched.json()["run_id"]
        async with asyncio.timeout(75):
            while True:
                result = await client.get(route, headers=headers)
                body = result.json()
                if body["status"] in {"COMPLETED", "FAILED", "CANCELLED", "REVOKED"}:
                    assert body["status"] == "COMPLETED", body
                    break
                await asyncio.sleep(0.2)
        if case == "unsupported-certainty":
            assert body["publication"]["disposition"] == "WITHHELD"
            assert body["outcome"] is None and body["briefing"] is None
        else:
            assert body["publication"]["eligible"]
            assert body["outcome"]["assessment"] == (
                "PARTIAL" if case == "cross-domain" else "SUFFICIENT"
            )
            assert len(body["observations"]) == len(module.PASSAGES[case])
            assert len(body["briefing"]["findings"][0]["citation_observation_refs"]) == len(
                module.PASSAGES[case]
            )
        assert (
            await client.get(route, headers={"Authorization": "Bearer foreign"})
        ).status_code == 404
        assert (await client.get(route, headers=headers)).json() == body
        # Rebinding a valid independent review to an invented assessment identity
        # cannot reuse the actual Runtime's exact skill-context receipt.
        run_ref = launched.json()["run_id"]
        launch = await research.sessions.launch(principal, run_ref)
        completion = await research.sessions.completion(principal, run_ref)
        assert completion is not None and launch is not None
        canonical = await research.canonical.get_version(
            principal,
            str(launch.start.input["conversation_id"]),
            launch.admission.intent.canonical_version,
        )
        forged = completion.model_copy(
            update={
                "review": completion.review.model_copy(
                    update={"assessment_ref": completion.review.assessment_ref + ":rebound"}
                )
            }
        )
        with pytest.raises(PortError, match="RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH"):
            await research.sessions.finish(principal, run_ref, canonical, forged)
        assert await research.sessions.completion(principal, run_ref) == completion


@pytest.mark.parametrize(
    "case", ["ai", "cricket", "generic", "cross-domain", "unsupported-certainty"]
)
def test_skill_and_complementary_provider_selection_survive_durable_review(
    monkeypatch, module_worker, case
):
    monkeypatch.setenv("PIB_TEST_RES_MODULE_CASE", case)
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "sequential-complement")
    monkeypatch.setattr(journey, "application", module.application)
    before = journey.run(portfolio_journey.counts())
    module_worker()
    # The shared journey verifies original inspection, independent publication,
    # canonical stability, foreign-owner denial and idempotent launch/replay.
    journey.run(domain_journey(case))
    after = journey.run(portfolio_journey.counts())
    assert {k: n - before.get(k, 0) for k, n in after.items() if n != before.get(k, 0)} == {
        "portfolio:research.search.tavily": 1,
        "portfolio:research.search.parallel": 1,
        "portfolio:inspect": len(module.PASSAGES[case]),
    }
    events = journey.run(attribution(case))
    assert events
    for event in events:
        selected = event["data"].get("specializations", [])
        assert {ref["skill_id"] for ref in selected} == set(module.DOMAINS[case])
        assert all(ref["version"] and len(ref["digest"]) == 64 for ref in selected)
