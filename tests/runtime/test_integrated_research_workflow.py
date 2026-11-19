"""Real Dapr/PostgreSQL/HTTP research journeys; synthetic semantic fixtures only."""

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal

sys.path.insert(0, str(Path(__file__).parent))
from integrated_research_support import application, install  # noqa: E402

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


def stop_process(process):
    if process.poll() is None:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False
            )
        else:
            process.kill()
        process.wait(timeout=10)


@pytest.fixture
def research_worker(tmp_path):
    """Existing worker-fixture mechanics with an isolated test-only composition."""
    processes = []

    def start(mode):
        ready = tmp_path / (uuid4().hex + ".ready")
        log = (tmp_path / (uuid4().hex + ".log")).open("w", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, "tests/runtime/integrated_research_support.py"],
            env={**os.environ, "PIB_TEST_WORKER_READY": str(ready), "PIB_TEST_RESEARCH_CASE": mode},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        processes.append((process, log))
        deadline = time.monotonic() + 30
        while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.1)
        if not ready.exists():
            log.flush()
            pytest.fail("Integrated Dapr worker failed: " + Path(log.name).read_text())
        return process

    yield start
    for process, log in processes:
        stop_process(process)
        log.close()


def test_api_research_supported_replay_restart_owner_version_delete_fences(research_worker):
    mode = "supported"
    worker = research_worker(mode)
    run(exercise(mode, worker=worker, restart=lambda: research_worker(mode), lifecycle=True))


def test_denied_inspection_switches_candidate_through_dapr_and_postgres(research_worker):
    mode = "inspection-denial-guard"
    research_worker(mode)
    run(exercise(mode))


@pytest.mark.parametrize("mode", ["quote-partial", "quote-correction-partial"])
def test_quote_recovery_qualified_result_is_reviewed_and_persisted(research_worker, mode):
    """Real Dapr/Postgres/API with scripted model; not live semantic acceptance."""
    research_worker(mode)
    run(exercise(mode))


@pytest.mark.parametrize(
    "mode", ["isolation-partial", "isolation-disputed", "isolation-all-invalid"]
)
def test_invalid_evidence_isolation_preserves_review_and_fail_closed(research_worker, mode):
    """Scripted provider with real isolated Dapr, PostgreSQL and Product API."""
    research_worker(mode)
    run(exercise_isolation(mode))


def test_failed_research_explicit_rerun_after_capability_upgrade(research_worker):
    """One synthetic request crosses a capability upgrade, with real admission guards."""
    research_worker("isolation-partial")
    run(exercise_failed_research_rerun())


async def exercise_failed_research_rerun():
    from pib.application.research_capabilities import research_capability_snapshot

    app, research, program = application(DSN, "isolation-partial")
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    token = "rerun-" + uuid4().hex
    principal = Principal(user_id="runtime-test:" + token)
    product.workbench.dev_owners = frozenset({principal})
    api = RuntimeAPI(app, authentication, product=product)
    snapshot_args = dict(inspection_feedback=False, html_selection=False, pdf_inspection=False)
    research.research_capabilities = research_capability_snapshot(
        **snapshot_args, quote_source_span=False, evidence_isolation=False
    )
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
                if saved.json()["state"] in {"saved", "error"}:
                    assert saved.json()["state"] == "saved", saved.json()
                    break
                await asyncio.sleep(0.2)
        edit_headers = {**headers, "If-Match": saved.headers["etag"]}
        first = await client.post(path + "/research", headers=edit_headers, json={})
        assert first.status_code == 202, first.json()
        predecessor = first.json()["run_id"]

        async def terminal(run_id):
            async with asyncio.timeout(75):
                while True:
                    response = await client.get(path + "/research/" + run_id, headers=headers)
                    assert response.status_code == 200, response.json()
                    if response.json()["status"] in {"COMPLETED", "FAILED", "CANCELLED", "REVOKED"}:
                        return response.json()
                    await asyncio.sleep(0.2)

        failed = await terminal(predecessor)
        assert failed["status"] == "FAILED", failed
        assert not failed["rerun_eligible"]
        blocked = await client.post(
            path + "/research", headers=edit_headers, json={"rerun_of": predecessor}
        )
        assert blocked.status_code == 409, blocked.json()
        research.research_capabilities = research_capability_snapshot(**snapshot_args)
        eligible = await client.get(path + "/research/" + predecessor, headers=headers)
        assert eligible.json()["rerun_eligible"] is True, eligible.json()
        outsider = await client.post(
            path + "/research",
            headers={"Authorization": "Bearer outsider", "If-Match": saved.headers["etag"]},
            json={"rerun_of": predecessor},
        )
        assert outsider.status_code in {403, 404}, outsider.json()
        successor = await client.post(
            path + "/research", headers=edit_headers, json={"rerun_of": predecessor}
        )
        assert successor.status_code == 202, successor.json()
        successor_id = successor.json()["run_id"]
        assert successor_id != predecessor
        replay = await client.post(
            path + "/research", headers=edit_headers, json={"rerun_of": predecessor}
        )
        assert replay.status_code == 202, replay.json()
        assert replay.json()["run_id"] == successor_id
        completed = await terminal(successor_id)
        assert completed["status"] == "COMPLETED", completed
        assert completed["outcome"]["assessment"] == "PARTIAL"
        assert completed["rerun_of"] == predecessor
        old = await client.get(path + "/research/" + predecessor, headers=headers)
        assert old.json()["status"] == "FAILED"
        old_launch = await research.sessions.launch(principal, predecessor)
        new_launch = await research.sessions.launch(principal, successor_id)
        assert (
            old_launch.start.input["research_capabilities"]
            != (new_launch.start.input["research_capabilities"])
        )


async def exercise_isolation(mode):
    from pib.core.research_isolation import ISOLATION_LIMITATION

    app, research, program = application(DSN, mode)
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    token = "isolated-" + uuid4().hex
    principal = Principal(user_id="runtime-test:" + token)
    product.workbench.dev_owners = frozenset({principal})
    api = RuntimeAPI(app, authentication, product=product)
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
                if saved.json()["state"] in {"saved", "error"}:
                    assert saved.json()["state"] == "saved", saved.json()
                    break
                await asyncio.sleep(0.2)
        edit_headers = {**headers, "If-Match": saved.headers["etag"]}
        launched = await client.post(path + "/research", headers=edit_headers, json={})
        assert launched.status_code == 202, launched.json()
        run_id = launched.json()["run_id"]
        async with asyncio.timeout(75):
            while True:
                terminal = await client.get(path + "/research/" + run_id, headers=headers)
                if terminal.json()["status"] in {"COMPLETED", "FAILED", "CANCELLED", "REVOKED"}:
                    break
                await asyncio.sleep(0.2)
        retained = await research.sessions.launch(principal, run_id)
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT operation_ref FROM pii.operations WHERE run_id=%s "
                    "AND operation_ref LIKE %s",
                    (retained.start.agent_run_id, "%:propose%"),
                )
            ).fetchall()
        assert len(rows) == 2
        assert sum(r["operation_ref"].endswith(":reference-repair:1") for r in rows) == 1
        completed = await research.sessions.completion(principal, run_id)
        if mode != "isolation-partial":
            assert terminal.json()["status"] == "FAILED", terminal.json()
            assert completed is None
            return
        assert terminal.json()["status"] == "COMPLETED", terminal.json()
        assert terminal.json()["outcome"]["assessment"] == "PARTIAL"
        assert ISOLATION_LIMITATION in terminal.json()["outcome"]["limitations"]
        assert [f["claim"] for f in terminal.json()["outcome"]["findings"]] == [
            "Another measurement is 9."
        ]
        assert completed is not None and completed.review.verdict == "QUALIFY"
        assert completed.review.evidence_isolation_fingerprint
        assert len(completed.proposal.assessments) == 1
        assert completed.proposal.assessments[0].supporting_excerpt == "Another measurement is 9."
        detail = await client.get(path + "/workbench", headers=edit_headers)
        assert detail.status_code == 200, detail.json()
        events = detail.json()["research"]["events"]
        assert any(event["kind"] == "evaluation.completed" for event in events)
        assert (await client.get(path + "/research/" + run_id, headers=headers)).json() == (
            terminal.json()
        )


@pytest.mark.parametrize("mode", ["partial", "partial-gap-v2", "inconclusive", "veto"])
def test_api_research_qualified_and_material_review_veto(research_worker, mode):
    research_worker(mode)
    run(exercise(mode))


@pytest.mark.parametrize(
    "mode",
    [
        "directory-guided",
        "directory-unavailable",
        "directory-disabled",
    ],
)
def test_directory_guidance_and_fail_open_through_real_dapr_postgres(research_worker, mode):
    research_worker(mode)
    run(exercise(mode))


async def exercise(mode, *, worker=None, restart=None, lifecycle=False):
    app, research, program = application(DSN, mode)
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    identity_token = "integrated-" + uuid4().hex
    principal = Principal(user_id="runtime-test:" + identity_token)
    product.workbench.dev_owners = frozenset({principal})
    api = RuntimeAPI(app, authentication, product=product)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://test"
    ) as client:
        headers = {"Authorization": "Bearer " + identity_token}
        created = await client.post("/api/v1/tracking", headers=headers, json={"message": "direct"})
        assert created.status_code == 202, created.json()
        path = "/api/v1/tracking/" + created.json()["id"]

        async def saved():
            async with asyncio.timeout(60):
                while True:
                    await product.service.reconcile_presentations()
                    response = await client.get(path, headers=headers)
                    assert response.status_code == 200, response.json()
                    if response.json()["state"] in {"saved", "error"}:
                        assert response.json()["state"] == "saved", response.json()
                        return response
                    await asyncio.sleep(0.2)

        initial = await saved()
        etag = initial.headers["etag"]
        edit_headers = {**headers, "If-Match": etag}
        before = await client.get(path + "/workbench", headers=edit_headers)
        assert before.status_code == 200, before.json()
        assert before.json()["conversation"]["turns"][0]["text"] == "direct"
        assert before.json()["research_status"] == "NOT_RESEARCHED"
        canonical = before.json()["canonical"]
        assert (await client.post(path + "/research", headers=headers, json={})).status_code == 400
        launched = await client.post(path + "/research", headers=edit_headers, json={})
        assert launched.status_code == 202, launched.json()
        run_id = launched.json()["run_id"]
        route = path + "/research/" + run_id
        duplicate = await client.post(path + "/research", headers=edit_headers, json={})
        assert duplicate.status_code == 202 and duplicate.json()["run_id"] == run_id

        async def completed():
            async with asyncio.timeout(75):
                while True:
                    response = await client.get(route, headers=headers)
                    assert response.status_code == 200, response.json()
                    if response.json()["status"] in {"COMPLETED", "FAILED", "CANCELLED", "REVOKED"}:
                        assert response.json()["status"] == "COMPLETED", response.json()
                        return response.json()
                    await asyncio.sleep(0.2)

        ordinary = await completed()
        if mode == "partial-gap-v2":
            from pib.application.research_capabilities import component_versions

            retained = await research.sessions.launch(principal, run_id)
            assert (
                retained.start.versions.capability_versions["research-evidence-gap-recovery"]
                == "v0.1"
            )
            assert component_versions(retained.start)["research-evidence-gap-recovery"] == "v0.2"
            async with app.database.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT count(*) AS n FROM pii.operations WHERE run_id=%s "
                        "AND record->'attribution'->>'schema_version'='research-decision-gap-v0.8'",
                        (retained.start.agent_run_id,),
                    )
                ).fetchone()
            assert row["n"] == 1
        diagnostic = await client.get(path + "/workbench", headers=edit_headers)
        assert diagnostic.status_code == 200, diagnostic.json()
        details = diagnostic.json()
        assert details["canonical"] == canonical
        assert details["conversation"] == before.json()["conversation"]
        assert details["research_status"] == "AVAILABLE"
        research_view = details["research"]
        selected = await client.get(path + "/workbench?run_id=" + run_id, headers=edit_headers)
        assert selected.status_code == 200, selected.json()
        assert selected.json()["research"] == research_view
        assert selected.json()["canonical"] == canonical
        assert selected.json()["research_available"] is False
        assert research_view["canonical_ref"] == canonical["canonical_ref"]
        assert research_view["canonical_version"] == canonical["version"]
        assert research_view["evaluation"]["input_fingerprint"]
        assert research_view["events"]
        assert [event["sequence"] for event in research_view["events"]] == sorted(
            event["sequence"] for event in research_view["events"]
        )
        assert ordinary["evaluation"] is None and ordinary["events"] == []
        assert all("excerpt" not in source for source in ordinary["observations"])
        if mode == "inspection-denial-guard":
            events = research_view["events"]
            declines = [e for e in events if e["kind"] == "research.inspection.declined"]
            assert len(declines) == 1 and declines[0]["data"]["same_request"] is False
            assert [e["data"]["status"] for e in events if e["kind"] == "research.inspect"] == [
                "DENIED",
                "OK",
            ]
            retained = await research.sessions.launch(principal, run_id)
            async with app.database.transaction() as cx:
                rows = await (
                    await cx.execute(
                        "SELECT record->>'status' AS operation, "
                        "record#>>'{result,content,status}' AS acquisition "
                        "FROM pii.operations WHERE run_id=%s "
                        "AND record->'attribution'->>'tool'='research.inspect'",
                        (retained.start.agent_run_id,),
                    )
                ).fetchall()
            assert sorted((r["operation"], r["acquisition"]) for r in rows) == [
                ("SUCCEEDED", "DENIED"),
                ("SUCCEEDED", "OK"),
            ]
        if mode == "veto":
            assert ordinary["briefing"] is None and ordinary["outcome"] is None
            assert ordinary["publication"]["disposition"] == "WITHHELD"
            assert research_view["evaluation"]["issues"][0]["severity"] == "MATERIAL"
            assert research_view["evaluation"]["verdict"] == "REJECT"
            reviews = [
                event
                for event in research_view["events"]
                if event["kind"] == "evaluation.completed"
            ]
            assert len(reviews) == 1
            assert reviews[0]["data"]["issues"][0]["category"] == "authorization"
            admissions = [
                event
                for event in research_view["events"]
                if event["kind"] == "research.correction.admission"
            ]
            assert len(admissions) == 1
            assert admissions[0]["data"]["reason"] == "ISSUE_CLASS_OR_CONTINUITY"
        else:
            expected = {
                "supported": "SUFFICIENT",
                "partial": "PARTIAL",
                "partial-gap-v2": "PARTIAL",
                "quote-partial": "PARTIAL",
                "quote-correction-partial": "PARTIAL",
                "inconclusive": "INCONCLUSIVE",
            }.get(mode, "SUFFICIENT")
            assert ordinary["outcome"]["assessment"] == expected
            assert ordinary["publication"]["eligible"]
            if mode != "inconclusive":
                assert ordinary["briefing"]["findings"][0]["citation_observation_refs"] == [
                    ordinary["observations"][0]["observation_ref"]
                ]
                assert research_view["observations"][0]["excerpt"] == (
                    "Measured\n \nresult 42."
                    if mode in {"quote-partial", "quote-correction-partial"}
                    else "Measured result 42."
                )
                if mode in {"quote-partial", "quote-correction-partial"}:
                    assert ordinary["outcome"]["limitations"]
                    assert research_view["evaluation"]["verdict"] == "QUALIFY"
                    assert any(e["kind"] == "evaluation.completed" for e in research_view["events"])
                    completed = await research.sessions.completion(principal, run_id)
                    assert completed.proposal.assessments[0].supporting_excerpt == (
                        "Measured\n \nresult 42."
                    )
                    retained = await research.sessions.launch(principal, run_id)
                    quote_events = [
                        event
                        for event in research_view["events"]
                        if event["kind"] == "research.quote-reconciliation"
                    ]
                    if mode == "quote-partial":
                        assert len(quote_events) == 1
                        assert quote_events[0]["data"]["fingerprint"] == (
                            completed.review.quote_reconciliation_fingerprint
                        )
                        from pib.core.errors import PortError
                        from pib.core.research_review import review_fingerprint

                        intent = await research.canonical.get_version(
                            principal,
                            retained.start.input["conversation_id"],
                            retained.admission.intent.canonical_version,
                        )
                        sources = await research.sessions.observations(principal, run_id)
                        forged_fingerprint = review_fingerprint(
                            intent,
                            completed.proposal,
                            sources,
                            historical_context_fingerprint=(
                                completed.review.historical_context_fingerprint
                            ),
                            personalization_context_fingerprint=(
                                completed.review.personalization_context_fingerprint
                            ),
                            investigation_fingerprint=completed.review.investigation_fingerprint,
                        )
                        forged_review = completed.review.model_copy(
                            update={
                                "assessment_ref": completed.review.assessment_ref + ":forged",
                                "quote_reconciliation_fingerprint": None,
                                "input_fingerprint": forged_fingerprint,
                            }
                        )
                        forged_completion = completed.model_copy(update={"review": forged_review})
                        with pytest.raises(PortError, match="RESEARCH_QUOTE_REVIEW_MISMATCH"):
                            await research.sessions.finish(
                                principal, run_id, intent, forged_completion
                            )
                    else:
                        assert quote_events == []
                        assert completed.review.quote_reconciliation_fingerprint is None
                    async with app.database.transaction() as cx:
                        rows = await (
                            await cx.execute(
                                "SELECT operation_ref FROM pii.operations WHERE run_id=%s "
                                "AND operation_ref LIKE %s",
                                (retained.start.agent_run_id, "%:propose%"),
                            )
                        ).fetchall()
                    expected_calls = 1 if mode == "quote-partial" else 2
                    assert len(rows) == expected_calls
                    assert (
                        sum(r["operation_ref"].endswith(":reference-repair:1") for r in rows)
                        == expected_calls - 1
                    )
            else:
                assert ordinary["outcome"]["findings"] == []
                assert ordinary["outcome"]["unmet_requirements"]
        if mode.startswith("directory-"):
            events = research_view["events"]
            lookups = [e for e in events if e["kind"] == "curated-directory.lookup"]
            expected_lookup = {
                "directory-guided": "AVAILABLE",
                "directory-unavailable": "FAILED",
                "directory-disabled": "DISABLED",
            }[mode]
            assert lookups and all(e["data"]["status"] == expected_lookup for e in lookups)
            guidance = [e for e in events if e["kind"] == "curated-directory.guidance"]
            if mode == "directory-guided":
                assert guidance and all(e["data"]["selected_count"] == 1 for e in guidance)
                assert all(not e["data"]["evidence_acquired"] for e in guidance)
                searches = [e for e in events if e["kind"] == "research.search"]
                assert len(searches) == 1
                assert searches[0]["data"]["directory_gap_target"] == "Measured result"
                assert not searches[0]["data"]["evidence_acquired"]
                inspection = next(e for e in events if e["kind"] == "research.inspect")
                assert inspection["data"]["evidence_acquired"]
                assert inspection["data"]["suggestion_selected"]
                assert (
                    inspection["data"]["curated_source_attribution"]["source_id"]
                    == "synthetic-measurement"
                )
            else:
                assert guidance == []
            assert research_view["evaluation"]["verdict"] == "ACCEPT"
        assert (
            await client.get(route, headers={"Authorization": "Bearer foreign"})
        ).status_code == 404
        assert (
            await client.get(
                path + "/workbench", headers={"Authorization": "Bearer foreign", "If-Match": etag}
            )
        ).status_code == 404

        async def calls():
            async with app.database.transaction() as cx:
                return await (
                    await cx.execute(
                        "SELECT count(*) AS n FROM pii.test_integrated_research_calls c "
                        "WHERE c.run_ref=%s OR EXISTS(SELECT 1 FROM pii.operations o "
                        "JOIN pii.research_runs r ON r.runtime_run_ref=o.run_id "
                        "WHERE r.run_ref=%s AND o.operation_ref=c.operation_ref)",
                        (run_id, run_id),
                    )
                ).fetchone()

        count_before = await calls()
        for _ in range(3):
            replay = await client.post(path + "/research", headers=edit_headers, json={})
            assert replay.status_code == 202 and replay.json()["run_id"] == run_id
            assert (await client.get(route, headers=headers)).json() == ordinary
        assert await calls() == count_before
        if lifecycle:
            stop_process(worker)
            restart()
            assert (await client.get(route, headers=headers)).json() == ordinary
            assert await calls() == count_before
            changed = await client.post(
                path + "/changes", headers=edit_headers, json={"message": "direct updated"}
            )
            assert changed.status_code == 202, changed.json()
            assert (await client.get(route, headers=headers)).json()["status"] == "SUPERSEDED"
            revised = await saved()
            assert (await client.get(path + "/workbench", headers=edit_headers)).status_code == 409
            deleted = await client.delete(
                path, headers={**headers, "If-Match": revised.headers["etag"]}
            )
            assert deleted.status_code == 204, deleted.text
            assert (await client.get(route, headers=headers)).status_code == 404
