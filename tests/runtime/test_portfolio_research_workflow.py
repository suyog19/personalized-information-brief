"""Actual Dapr/PostgreSQL portfolio coordination with wholly scripted semantics."""

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import portfolio_research_support as portfolio  # noqa: E402
import test_integrated_research_workflow as journey  # noqa: E402

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="real PostgreSQL/Dapr required"
)


@pytest.fixture
def portfolio_worker(tmp_path):
    processes = []

    def start():
        ready = tmp_path / (uuid4().hex + ".ready")
        log = (tmp_path / (uuid4().hex + ".log")).open("w", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, "tests/runtime/portfolio_research_support.py"],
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
            pytest.fail("Portfolio TEST Dapr worker failed: " + Path(log.name).read_text())
        return process

    yield start
    for process, log in processes:
        journey.stop_process(process)
        log.close()


async def counts():
    from pib.adapters.postgres.database import Database

    database = Database(DSN)
    async with database.transaction() as cx:
        await cx.execute(
            "CREATE TABLE IF NOT EXISTS pii.test_integrated_research_calls "
            "(kind text, operation_ref text, run_ref text)"
        )
        rows = await (
            await cx.execute(
                "SELECT kind,count(*) AS n FROM pii.test_integrated_research_calls "
                "WHERE kind LIKE 'portfolio:%' GROUP BY kind"
            )
        ).fetchall()
    await database.close()
    return {row["kind"]: row["n"] for row in rows}


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("contract-news", {"portfolio:research.search.tavily": 1, "portfolio:inspect": 1}),
        (
            "sequential-complement",
            {
                "portfolio:research.search.tavily": 1,
                "portfolio:research.search.parallel": 1,
                "portfolio:inspect": 1,
            },
        ),
        (
            "bounded-parallel",
            {
                "portfolio:research.search.tavily": 1,
                "portfolio:research.search.brave.news": 1,
                "portfolio:inspect": 1,
            },
        ),
        (
            "settled-fallback",
            {
                "portfolio:research.search.tavily": 1,
                "portfolio:research.search.parallel": 1,
                "portfolio:inspect": 1,
            },
        ),
        ("no-results", {"portfolio:research.search.tavily": 1}),
    ],
)
def test_portfolio_durable_research_original_inspection_and_unchanged_review(
    monkeypatch, portfolio_worker, case, expected
):
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", case)
    monkeypatch.setattr(journey, "application", portfolio.application)
    before = journey.run(counts())
    portfolio_worker()
    # Existing journey asserts current inspected observation, independent review,
    # eligible publication, foreign-owner denial, duplicate launch and replay.
    journey.run(journey.exercise("inconclusive" if case == "no-results" else "supported"))
    after = journey.run(counts())
    delta = {kind: n - before.get(kind, 0) for kind, n in after.items() if n != before.get(kind, 0)}
    assert delta == expected


async def ambiguous_journey():
    app, research, program = portfolio.application(DSN)
    await portfolio.base.install(app, program)
    authentication = journey.Authentication()
    product = journey.product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    token = "portfolio-ambiguous-" + uuid4().hex
    principal = journey.Principal(user_id="runtime-test:" + token)
    product.workbench.dev_owners = frozenset({principal})
    api = journey.RuntimeAPI(app, authentication, product=product)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://test"
    ) as client:
        headers = {"Authorization": "Bearer " + token}
        created = await client.post("/api/v1/tracking", headers=headers, json={"message": "direct"})
        assert created.status_code == 202, created.json()
        path = "/api/v1/tracking/" + created.json()["id"]
        async with asyncio.timeout(60):
            while True:
                await product.service.reconcile_presentations()
                saved = await client.get(path, headers=headers)
                assert saved.status_code == 200, saved.json()
                if saved.json()["state"] in {"saved", "error"}:
                    assert saved.json()["state"] == "saved", saved.json()
                    break
                await asyncio.sleep(0.2)
        launched = await client.post(
            path + "/research", headers={**headers, "If-Match": saved.headers["etag"]}, json={}
        )
        assert launched.status_code == 202, launched.json()
        run_ref = launched.json()["run_id"]
        route = path + "/research/" + run_ref
        async with asyncio.timeout(75):
            while True:
                result = await client.get(route, headers=headers)
                assert result.status_code == 200, result.json()
                if result.json()["status"] in {"COMPLETED", "FAILED", "CANCELLED", "REVOKED"}:
                    break
                await asyncio.sleep(0.2)
        body = result.json()
        assert body["status"] == "FAILED", body
        assert body["outcome"] is None and body["briefing"] is None
        assert body["observations"] == []
        assert body["rerun_eligible"] is False
        financial = await research.sessions.financial_status(principal, run_ref)
        assert financial.unsettled_operation_count == 1
        assert financial.unresolved_cost_usd > 0
        assert financial.exact_settlement_complete is False
        async with app.database.transaction() as cx:
            reviews = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.test_integrated_research_calls "
                    "WHERE run_ref=%s AND kind LIKE '%%ResearchReview%%'",
                    (run_ref,),
                )
            ).fetchone()
        assert reviews["n"] == 0
        assert (
            await client.get(route, headers={"Authorization": "Bearer foreign"})
        ).status_code == 404
        for _ in range(2):
            assert (await client.get(route, headers=headers)).json() == body


def test_ambiguous_portfolio_operation_stops_before_fallback_inspection_and_review(
    monkeypatch, portfolio_worker
):
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "ambiguous-stop")
    before = journey.run(counts())
    portfolio_worker()
    journey.run(ambiguous_journey())
    after = journey.run(counts())
    delta = {kind: n - before.get(kind, 0) for kind, n in after.items() if n != before.get(kind, 0)}
    assert delta == {"portfolio:research.search.tavily": 1}
