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

from pib.adapters.postgres.database import Database
from pib.core.errors import PortError
from tests.capability_support import set_capabilities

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
    final_flow = os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1"
    # Shared TEST capability state can outlive the preceding composition journey.
    # Research-only witnesses must not reserve calls for an unintended Composer.
    await set_capabilities(
        app.database,
        enable_brief_composition=final_flow,
        enable_recurring_monitoring=final_flow,
        enable_attention_intelligence=final_flow,
        enable_world_knowledge=False,
    )
    await module.portfolio.base.install(app, program)
    authentication = journey.Authentication()
    product = journey.product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    product.monitoring.research = research
    token = "resmodule-" + uuid4().hex
    principal = journey.Principal(user_id="runtime-test:" + token)
    product.workbench.dev_owners = frozenset({principal})
    api = journey.RuntimeAPI(app, authentication, product=product)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://test"
    ) as client:
        headers = {"Authorization": "Bearer " + token}
        expression = module.NEEDS[case]
        if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
            expression += " Monitor hourly for the next three hours in UTC."
            if case == "cricket":
                expression += " The report says yesterday; clarify the date and cutoff."
        created = await client.post(
            "/api/v1/tracking", headers=headers, json={"message": expression}
        )
        assert created.status_code == 202, created.json()
        path = "/api/v1/tracking/" + created.json()["id"]
        async with asyncio.timeout(60):
            while True:
                await product.service.reconcile_presentations()
                saved = await client.get(path, headers=headers)
                if saved.json()["state"] == "needs_input":
                    assert case == "cricket" and os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1"
                    assert "cutoff" in str(saved.json()["question"])
                    answer = await client.post(
                        path + "/responses",
                        headers=headers,
                        json={
                            "question_id": saved.json()["question"]["id"],
                            "message": "Use the 20 October T20 match and corrected "
                            "official result as of 18:00 UTC.",
                        },
                    )
                    assert answer.status_code == 202, answer.json()
                if saved.json()["state"] in {"saved", "error"}:
                    assert saved.json()["state"] == "saved", saved.json()
                    break
                await asyncio.sleep(0.2)
        if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
            accepted = await product.service.owned(principal, created.json()["id"])
            await product.monitoring.reconcile(accepted)
            schedule = await product.monitoring.repository.current(principal, created.json()["id"])
            assert schedule is not None and schedule.plan_run_ref is not None
            planning_ref = schedule.plan_run_ref
            async with asyncio.timeout(90):
                while True:
                    planning = await research.sessions.runtime_record(principal, planning_ref)
                    if planning.snapshot.status in {"COMPLETED", "FAILED", "CANCELLED"}:
                        assert planning.snapshot.status == "COMPLETED", planning.snapshot.error
                        break
                    await asyncio.sleep(0.2)
            plan_events = await research.sessions.events(principal, planning_ref)
            assert any(e["kind"] == "fulfilment.assessed" for e in plan_events)
            await product.monitoring.control(
                principal, created.json()["id"], accepted.edit_token, "complete"
            )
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
                    if body["status"] != "COMPLETED":
                        diagnostic = await research.read(
                            principal, created.json()["id"], body["run_id"], diagnostics=True
                        )
                        pytest.fail(
                            f"Controlled run {body['run_id']} ended {body['status']}: "
                            f"{diagnostic.get('runtime_error')}; "
                            f"events={[(e['kind'], e['summary']) for e in diagnostic['events']]}"
                        )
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
        if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
            listing = await client.get(path + "/briefs", headers=headers)
            briefs = listing.json()["briefs"]
            assert len(briefs) == 1, body
            detail = (
                await client.get(path + "/briefs/" + briefs[0]["brief_id"], headers=headers)
            ).json()
            assert detail["content"]["summary"]["text"] == body["briefing"]["findings"][0]["text"]
            assert research.attention is not None
            exposures, commitments, _ = await research.attention.repository.history(
                principal, (created.json()["id"],)
            )
            assert exposures
            assert (
                detail["attention"]["personalization_influence"]
                == "No personal narrative was used."
            )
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
        if os.environ.get("PIB_TEST_RES_PLATFORM_POLICY") == "1":
            disabled = os.environ.get("PIB_TEST_RES_SKILLS_DISABLED") == "1"
            assert launch.program.specialization_skill_ids == (
                ("ai-ml-research", "cricket-news") if disabled else ()
            )
            record = await app.runtime.execution_services[
                launch.start.agent_definition
            ].repository.get(principal, launch.start.agent_run_id)
            assert (
                record.snapshot.versions.capability_versions["specialization-consumption"] == "v0.3"
            )
            async with app.database.transaction() as cx:
                rows = await (
                    await cx.execute(
                        "SELECT record->'attribution'->'specialization' AS skill "
                        "FROM pii.operations WHERE run_id=%s "
                        "AND record->'attribution'->'specialization'->>'phase'='application'",
                        (launch.start.agent_run_id,),
                    )
                ).fetchall()
            metadata = [row["skill"] for row in rows]
            if not disabled:
                assert {item["task_scope"] for item in metadata} >= {
                    "investigation",
                    "research-evaluation",
                }
            else:
                assert not metadata
                async with app.database.transaction() as cx:
                    row = await (
                        await cx.execute(
                            "SELECT count(*) AS n FROM pii.operations WHERE run_id=%s "
                            "AND record->'attribution'->'specialization'->>'phase'='selection'",
                            (launch.start.agent_run_id,),
                        )
                    ).fetchone()
                assert row["n"] == 0
            author = {
                ref["skill_id"]
                for item in metadata
                if item["task_scope"] == "investigation"
                for ref in item["selected"]
            }
            critic = {
                ref["skill_id"]
                for item in metadata
                if item["task_scope"] == "research-evaluation"
                for ref in item["selected"]
            }
            assert author == set(module.DOMAINS[case])
            assert not critic if disabled else critic and not author & critic
            if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
                scopes = {item["task_scope"] for item in metadata}
                assert {
                    "brief-composition",
                    "brief-evaluation",
                    "attention",
                    "attention-evaluation",
                } <= scopes
                expected = "10 runs" if case == "cricket" else "adult"
                assert expected in detail["content"]["summary"]["text"]
        return run_ref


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


@pytest.mark.parametrize("case", ["ai", "cricket", "unsupported-certainty"])
@pytest.mark.parametrize("previous_composition_enabled", [False, True])
def test_platform_domain_policy_owns_selection_review_and_publication_without_legacy_grants(
    monkeypatch, module_worker, case, previous_composition_enabled
):
    monkeypatch.setenv("PIB_TEST_RES_PLATFORM_POLICY", "1")
    monkeypatch.setenv("PIB_TEST_RES_MODULE_CASE", case)
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "sequential-complement")

    async def preceding_settings():
        database = Database(DSN)
        try:
            await set_capabilities(
                database,
                enable_brief_composition=previous_composition_enabled,
                enable_attention_intelligence=False,
                enable_world_knowledge=False,
            )
        finally:
            await database.close()

    journey.run(preceding_settings())
    module_worker()
    run_ref = journey.run(domain_journey(case))
    assert run_ref.startswith("res_")


def test_platform_disabled_legacy_grants_use_generic_without_selector_or_publication_bypass(
    monkeypatch, module_worker
):
    monkeypatch.setenv("PIB_TEST_RES_PLATFORM_POLICY", "1")
    monkeypatch.setenv("PIB_TEST_RES_LEGACY_GRANTS", "1")
    monkeypatch.setenv("PIB_TEST_RES_SKILLS_DISABLED", "1")
    monkeypatch.setenv("PIB_TEST_RES_MODULE_CASE", "generic")
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "sequential-complement")
    module_worker()
    journey.run(domain_journey("generic"))


@pytest.mark.parametrize("case", ["ai", "cricket"])
def test_platform_same_app_domain_intent_planning_research_attention_and_final_brief(
    monkeypatch, module_worker, case
):
    monkeypatch.setenv("PIB_TEST_RES_PLATFORM_POLICY", "1")
    monkeypatch.setenv("PIB_TEST_RES_FINAL_FLOW", "1")
    monkeypatch.setenv("PIB_TEST_RES_MODULE_CASE", case)
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "sequential-complement")
    module_worker()
    journey.run(domain_journey(case))
