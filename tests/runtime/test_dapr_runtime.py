"""Actual Dapr Workflow + PostgreSQL tests, with real process termination."""

import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import Principal
from pib.runtime.models import (
    HumanInputResponse,
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    RunStatus,
    StartRequest,
)
from scripts.wait_for_dapr import wait_for_dapr

sys.path.insert(0, str(Path(__file__).parent))
from support import application  # noqa: E402

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="real PostgreSQL and Dapr sidecar must be explicitly enabled",
)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


def wait_worker_ready(process, ready, log_path):
    # Dapr WorkflowRuntime.start() allows 30s for its internal stream-ready wait.
    # Allow another 15s for interpreter/import/composition and marker scheduling;
    # the preserved ordered-run marker took 31.438s from process log creation.
    timeout = 30 + 15
    started = time.monotonic()
    deadline = started + timeout
    while process.poll() is None:
        if ready.exists():
            return
        if time.monotonic() >= deadline:
            break
        time.sleep(0.1)
    exit_code = process.poll()
    reason = "exited before readiness" if exit_code is not None else "readiness timed out"
    # Keep raw worker output private: it may contain connection/request details.
    pytest.fail(
        f"Dapr worker {reason}; elapsed={time.monotonic() - started:.2f}s; "
        f"deadline={timeout}s; exit_code={exit_code}; marker_present={ready.exists()}; "
        f"worker_log={log_path.name}; log_bytes={log_path.stat().st_size}"
    )


@pytest.fixture
def worker(tmp_path):
    processes = []

    def start(crash_event=None, extra_environment=None, *, crash_run_id=None):
        if crash_event and not crash_run_id:
            raise ValueError("Crash worker requires its target run ID")
        ready = tmp_path / (uuid4().hex + ".ready")
        environment = {
            **os.environ,
            "PIB_TEST_WORKER_READY": str(ready),
            "PIB_TEST_CRASH_MARKER": str(tmp_path / "crash.marker"),
        }
        environment.update(extra_environment or {})
        environment.pop("PIB_TEST_CRASH_EVENT", None)
        environment.pop("PIB_TEST_CRASH_RUN_ID", None)
        if crash_event:
            environment["PIB_TEST_CRASH_EVENT"] = crash_event
            environment["PIB_TEST_CRASH_RUN_ID"] = crash_run_id
        log_path = tmp_path / (uuid4().hex + ".log")
        log = log_path.open("w", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, "scripts/runtime_test_worker.py"],
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        processes.append((process, log))
        wait_worker_ready(process, ready, log_path)
        return process

    yield start
    for process, log in processes:
        if process.poll() is None:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    capture_output=True,
                    check=False,
                )
            else:
                process.kill()
            process.wait(timeout=10)
        log.close()


def request(expression="direct"):
    identity = uuid4().hex
    principal = Principal(user_id="runtime-test:" + identity)
    return StartRequest(
        agent_run_id="run:" + identity,
        principal=principal,
        agent_definition=AGENT_VERSION,
        idempotency_key="start:" + identity,
        input={
            "conversation_id": "conversation:" + identity,
            "latest_user_input": {
                "kind": "NATURAL_LANGUAGE",
                "evidence_ref": "turn:" + identity,
                "original_expression": expression,
            },
        },
        versions=deployed_versions("test", "test"),
        limits=ResourceLimits(),
    )


def assert_crash_marker(tmp_path, run_id, event, operation_ref=None, *, event_ref=None):
    marker = json.loads((tmp_path / "crash.marker").read_text(encoding="utf-8"))
    assert marker["agent_run_id"] == run_id
    assert marker["event"] == event
    if event_ref is not None:
        assert marker["event_ref"] == event_ref
        assert marker["operation_ref"] is None
    else:
        assert isinstance(marker["operation_ref"], str) and marker["operation_ref"]
    if operation_ref is not None:
        assert marker["operation_ref"] == operation_ref


def wait_status(app, start, status):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        snapshot = run(
            app.runtime.status(
                RunRequest(agent_run_id=start.agent_run_id, principal=start.principal)
            )
        )
        if snapshot.status == status:
            return snapshot
        if snapshot.status == RunStatus.FAILED:
            pytest.fail(str(snapshot.error))
        time.sleep(0.2)
    pytest.fail(f"run did not reach {status}: {snapshot}")


def response(start, snapshot):
    ref = "turn:" + uuid4().hex
    return ResumeRequest(
        agent_run_id=start.agent_run_id,
        principal=start.principal,
        idempotency_key="resume:" + ref,
        expected_revision=snapshot.revision,
        expected_versions=snapshot.versions,
        response=HumanInputResponse(
            interaction_ref=snapshot.pending_input.interaction_ref,
            evidence_ref=ref,
            input_schema_version=snapshot.pending_input.input_schema_version,
            payload={
                "kind": "STRUCTURED_RESPONSE",
                "evidence_ref": ref,
                "original_expression": "A subject",
            },
        ),
    )


def test_dapr_one_shot_reaches_postgres_canonical(worker):
    worker()
    app = application(DSN)
    start = request()
    run(app.runtime.start(start))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.result_ref.startswith("intent:")
    assert completed.usage.model_calls == 2


def test_research_revocation_cancels_real_waiting_workflow_and_blocks_late_sources(worker):
    from dapr.ext.workflow import WorkflowStatus

    from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
    from pib.core.errors import PortError
    from pib.runtime.policy import fingerprint
    from tests.integration.test_research_storage import setup

    worker()
    app = application(DSN)

    async def admit():
        values = await setup(Principal(user_id="runtime-test:" + uuid4().hex))
        _, p, _, _, record, cmd, research, _, _ = values
        await research.admit(p, cmd)
        # The existing deterministic Intent fixture supplies a durable human wait.
        # This tests shared lifecycle control, not a Research Agent implementation.
        payload = dict(record.start.input)
        payload["latest_user_input"] = {
            **payload["latest_user_input"],
            "original_expression": "clarify",
        }
        start = record.start.model_copy(
            update={"agent_run_id": cmd.runtime_run_ref, "input": payload}
        )
        await app.runtime.start(start)
        return values, start

    values, start = run(admit())
    wait_status(app, start, RunStatus.WAITING_FOR_USER)

    async def revoke():
        db, p, tracking, _, record, cmd, research, source, _ = values
        await tracking.remove(p, record.id)
        lifecycle = PostgresResearchLifecycle(db, app.runtime, app.service.authorization)
        await lifecycle.reconcile()
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await research.store_observation(p, cmd.run_ref, source)

    run(revoke())
    wait_status(app, start, RunStatus.CANCELLED)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        state = app.runtime.client.get_workflow_state(
            "pib-" + fingerprint(start.agent_run_id), fetch_payloads=False
        )
        if state.runtime_status == WorkflowStatus.TERMINATED:
            break
        time.sleep(0.1)
    assert state.runtime_status == WorkflowStatus.TERMINATED


@pytest.mark.parametrize(
    "event,status,calls",
    [
        ("tool.requested", RunStatus.COMPLETED, 1),
        ("tool.reserved", RunStatus.FAILED, 0),
        ("tool.received", RunStatus.FAILED, 1),
        ("tool.succeeded", RunStatus.COMPLETED, 1),
    ],
)
def test_real_worker_crash_at_tool_boundary_never_repeats_uncertain_dispatch(
    worker, monkeypatch, tmp_path, event, status, calls
):
    from pib.runtime.tool import tool_operation_ref

    monkeypatch.setenv("PIB_TEST_USE_TOOL_RUNTIME", "1")
    app, start = application(DSN), request()
    first = worker(event, crash_run_id=start.agent_run_id)
    run(app.runtime.start(start))
    deadline = time.monotonic() + 45
    while first.poll() is None and time.monotonic() < deadline:
        time.sleep(0.1)
    assert first.poll() == 89
    assert_crash_marker(
        tmp_path,
        start.agent_run_id,
        event,
        tool_operation_ref(start.agent_run_id + ":synthetic-tool-step", "action:1"),
    )
    worker()
    completed = wait_status(app, start, status)
    assert completed.usage.model_calls == 0
    if status == RunStatus.FAILED:
        assert completed.error.code == "AMBIGUOUS_OPERATION"
        assert completed.usage.reserved_cost_usd == pytest.approx(0.02)
    else:
        assert completed.usage.cost_usd == pytest.approx(0.01)
        assert completed.usage.reserved_cost_usd == 0

    async def provider_calls():
        async with app.database.transaction() as cx:
            await cx.execute(
                "CREATE TABLE IF NOT EXISTS pii.test_tool_calls (operation_ref text NOT NULL)"
            )
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.test_tool_calls WHERE operation_ref=%s",
                    (tool_operation_ref(start.agent_run_id + ":synthetic-tool-step", "action:1"),),
                )
            ).fetchone()
            return row["n"]

    assert run(provider_calls()) == calls


def test_authenticated_http_to_real_workflow_canonical_completion(worker):
    import httpx

    from pib.bootstrap.runtime_server import RuntimeAPI
    from pib.core.errors import ErrorCategory
    from pib.runtime.policy import fail

    worker()
    app = application(DSN)
    start = request()

    class Session:
        async def authenticate(self, token):
            if token != "test-session-secret":
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "DENIED")
            return start.principal

    async def submit():
        api = RuntimeAPI(app, Session())
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            result = await client.post(
                "/v0.1/runs",
                headers={"Authorization": "Bearer test-session-secret"},
                json=start.model_dump(mode="json", exclude={"principal"}),
            )
            assert result.status_code == 202
            assert result.json()["agent_run_id"] == start.agent_run_id

    run(submit())
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.result_ref.startswith("intent:")
    record = run(app.repository.get(start.principal, start.agent_run_id))
    assert "test-session-secret" not in record.model_dump_json()


def test_optional_skip_survives_durable_wait(worker):
    worker()
    app = application(DSN)
    start = request("optional clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    resume = response(start, waiting)
    resume = resume.model_validate(
        {
            **resume.model_dump(),
            "response": {
                **resume.response.model_dump(),
                "payload": {
                    **resume.response.payload,
                    "skipped": True,
                    "original_expression": "Skip optional question",
                },
            },
        }
    )
    run(app.runtime.resume(resume))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.usage.clarifications == 1
    record = run(app.repository.get(start.principal, start.agent_run_id))
    assert record.working_state["semantic_input"]["latest_user_input"]["skipped"] is True


def test_semantic_inability_is_terminal_without_canonical_claim(worker):
    worker()
    app = application(DSN)
    start = request("semantic-stop")
    run(app.runtime.start(start))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.result_ref is None
    record = run(app.repository.get(start.principal, start.agent_run_id))
    assert record.working_state["semantic_outcome"]["outcome"] == "CANNOT_FAITHFULLY_RESOLVE"


def test_A3_actual_process_kill_while_waiting_same_run_resumes(worker):
    process = worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    process.kill()
    process.wait(timeout=10)
    worker()
    fresh = application(DSN)
    assert (
        run(
            fresh.runtime.status(
                RunRequest(agent_run_id=start.agent_run_id, principal=start.principal)
            )
        )
        == waiting
    )
    resume = response(start, waiting)
    resumed = run(fresh.runtime.resume(resume))
    assert run(fresh.runtime.resume(resume)) == resumed
    completed = wait_status(fresh, start, RunStatus.COMPLETED)
    assert completed.agent_run_id == start.agent_run_id
    assert completed.usage.clarifications == 1


@pytest.mark.parametrize("crash_event", ["model.succeeded", "intent.canonicalization.committed"])
def test_A1_A5_actual_crash_after_durable_operation(worker, tmp_path, crash_event):
    app = application(DSN)
    start = request()
    process = worker(crash_event, crash_run_id=start.agent_run_id)
    run(app.runtime.start(start))
    process.wait(timeout=45)
    assert process.returncode == 89
    if crash_event == "intent.canonicalization.committed":
        from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository

        committed = run(
            PostgresCanonicalIntentRepository(Database(DSN)).current(
                start.principal, str(start.input["conversation_id"])
            )
        )
        assert committed is not None and committed.version == 1
        assert_crash_marker(
            tmp_path, committed.operation_ref, crash_event, operation_ref=committed.operation_ref
        )
    else:
        assert_crash_marker(tmp_path, start.agent_run_id, crash_event)
    worker()
    completed = wait_status(application(DSN), start, RunStatus.COMPLETED)
    assert completed.usage.model_calls == 2
    assert completed.result_ref.endswith("@1")

    async def verify():
        async with Database(DSN).transaction() as connection:
            row = await (
                await connection.execute(
                    "SELECT count(*) AS calls FROM pii.test_provider_calls "
                    "WHERE operation_ref LIKE %s",
                    (start.agent_run_id + ":%",),
                )
            ).fetchone()
            assert row["calls"] == 2

    run(verify())


def test_A2_capability_acknowledgement_lost_replays_recorded_context(worker, tmp_path):
    from pib.adapters.postgres.evidence import PostgresConversationRepository
    from pib.persistence.models import ConversationEvidence

    app = application(DSN)
    start = request()
    process = worker("capability.succeeded", crash_run_id=start.agent_run_id)
    ref = "turn:" + uuid4().hex
    run(
        PostgresConversationRepository(Database(DSN)).append(
            start.principal,
            ConversationEvidence(
                evidence_ref=ref,
                conversation_id=start.input["conversation_id"],
                role="user",
                original_expression="Earlier explicit input",
            ),
        )
    )
    start = start.model_copy(update={"input": {**start.input, "conversation_evidence_refs": [ref]}})
    run(app.runtime.start(start))
    process.wait(timeout=45)
    assert process.returncode == 89
    assert_crash_marker(tmp_path, start.agent_run_id, "capability.succeeded")
    worker()
    completed = wait_status(application(DSN), start, RunStatus.COMPLETED)
    assert completed.usage.context_calls == 1


def test_A4_duplicate_response_one_logical_effect(worker):
    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    resume = response(start, waiting)
    first = run(app.runtime.resume(resume))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert run(app.runtime.resume(resume)) == first
    assert completed.usage.model_calls == 3
    assert completed.usage.clarifications == 1


def test_duplicate_dapr_external_events_have_one_logical_effect(worker):
    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    run(app.service.resume(response(start, waiting)))
    payload = {"interaction_ref": waiting.pending_input.interaction_ref}
    run(app.runtime._deliver(start.agent_run_id, "RESUME", payload))
    run(app.runtime._deliver(start.agent_run_id, "RESUME", payload))
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.usage.model_calls == 3
    assert completed.usage.clarifications == 1


def test_A6_simultaneous_resumes_one_transition(worker):
    from concurrent.futures import ThreadPoolExecutor

    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    resume = response(start, waiting)

    def submit(_):
        return run(application(DSN).runtime.resume(resume))

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(submit, range(6)))
    assert all(value == outcomes[0] for value in outcomes)
    completed = wait_status(app, start, RunStatus.COMPLETED)
    assert completed.usage.model_calls == 3


@pytest.mark.parametrize(
    "expression,expected,calls",
    [
        ("temporary-failure", RunStatus.COMPLETED, 4),
        ("permanent-failure", RunStatus.FAILED, 3),
    ],
)
def test_A7_bounded_retry_and_exhaustion(worker, expression, expected, calls):
    worker()
    app = application(DSN)
    start = request(expression)
    run(app.runtime.start(start))
    snapshot = wait_status(app, start, expected)
    assert snapshot.usage.model_calls == calls
    assert snapshot.usage.retries == 2
    if expected == RunStatus.FAILED:
        assert snapshot.error.code == "RETRY_EXHAUSTED"


def test_A8_protected_context_denied_before_agent_data_exposure(worker):
    from pib.adapters.postgres.evidence import PostgresConversationRepository
    from pib.persistence.models import ConversationEvidence

    worker(extra_environment={"PIB_TEST_DENY_CONTEXT": "1"})
    app = application(DSN)
    start = request()
    ref = "turn:" + uuid4().hex
    run(
        PostgresConversationRepository(Database(DSN)).append(
            start.principal,
            ConversationEvidence(
                evidence_ref=ref,
                conversation_id=start.input["conversation_id"],
                role="user",
                original_expression="Protected body must not reach Agent",
            ),
        )
    )
    start = start.model_copy(update={"input": {**start.input, "conversation_evidence_refs": [ref]}})
    run(app.runtime.start(start))
    failed = wait_status(app, start, RunStatus.FAILED)
    assert failed.error.category == "AUTHORIZATION_DENIED"
    assert failed.usage.model_calls == 0
    assert failed.usage.context_calls == 0


def test_A9_cancel_waiting_prevents_stale_response(worker):
    from pib.core.errors import PortError
    from pib.runtime.models import CancelRequest

    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    resume = response(start, waiting)
    cancelled = run(
        app.runtime.cancel(
            CancelRequest(
                agent_run_id=start.agent_run_id,
                principal=start.principal,
                expected_revision=waiting.revision,
                idempotency_key="cancel:1",
            )
        )
    )
    assert cancelled.status == RunStatus.CANCELLED
    with pytest.raises(PortError, match="RUN_NOT_WAITING"):
        run(app.runtime.resume(resume))
    assert wait_status(app, start, RunStatus.CANCELLED).usage.model_calls == 1


def test_A10_incompatible_deployment_no_silent_resume(worker):
    from pib.core.errors import PortError

    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    incompatible = application(
        DSN, versions=deployed_versions("test", "test", configuration="incompatible")
    )
    with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
        run(incompatible.runtime.resume(response(start, waiting)))
    assert wait_status(app, start, RunStatus.WAITING_FOR_USER) == waiting


def test_A11_restart_does_not_reset_model_budget(worker, tmp_path):
    app = application(DSN)
    start = request().model_copy(update={"limits": ResourceLimits(max_model_calls=1)})
    process = worker("model.succeeded", crash_run_id=start.agent_run_id)
    run(app.runtime.start(start))
    process.wait(timeout=45)
    assert process.returncode == 89
    assert_crash_marker(tmp_path, start.agent_run_id, "model.succeeded")
    worker()
    failed = wait_status(application(DSN), start, RunStatus.FAILED)
    assert failed.error.code == "MODEL_CALL_LIMIT"
    assert failed.usage.model_calls == 1


@pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_CONTAINER"),
    reason="explicit disposable PostgreSQL container required",
)
def test_A12_database_stopped_inside_resume_transaction_no_partial_state(worker):
    from concurrent.futures import ThreadPoolExecutor

    from psycopg import sql

    from pib.adapters.postgres.evidence import PostgresConversationRepository
    from pib.core.errors import PortError

    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    resume = response(start, waiting)

    async def install_pause():
        async with Database(DSN).transaction() as connection:
            await connection.execute(
                "CREATE OR REPLACE FUNCTION pii.test_pause_transition() RETURNS trigger "
                "LANGUAGE plpgsql AS $$ BEGIN PERFORM pg_sleep(25); RETURN NEW; END $$"
            )
            await connection.execute(
                sql.SQL(
                    "CREATE TRIGGER test_pause_transition BEFORE UPDATE ON pii.runs "
                    "FOR EACH ROW WHEN (OLD.run_id={} AND OLD.status='WAITING_FOR_USER' "
                    "AND NEW.status='RUNNING') EXECUTE FUNCTION pii.test_pause_transition()"
                ).format(sql.Literal(start.agent_run_id))
            )

    run(install_pause())
    container = os.environ["PIB_TEST_POSTGRES_CONTAINER"]
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(run, app.runtime.resume(resume))

            async def sleeping():
                async with Database(DSN).transaction() as connection:
                    row = await (
                        await connection.execute(
                            "SELECT count(*) AS total FROM pg_stat_activity "
                            "WHERE wait_event='PgSleep' AND query LIKE 'UPDATE pii.runs%'"
                        )
                    ).fetchone()
                    return row["total"] > 0

            deadline = time.monotonic() + 10
            while not run(sleeping()) and time.monotonic() < deadline:
                time.sleep(0.1)
            assert run(sleeping()), "failure did not target the staged resume transaction"
            subprocess.run(
                ["docker", "stop", "-t", "0", container], check=True, capture_output=True
            )
            with pytest.raises(PortError, match="postgres_unavailable"):
                future.result(timeout=15)
    finally:
        subprocess.run(["docker", "start", container], check=True, capture_output=True)
        deadline = time.monotonic() + 20

        async def cleanup():
            async with Database(DSN).transaction() as connection:
                await connection.execute("DROP TRIGGER IF EXISTS test_pause_transition ON pii.runs")
                await connection.execute("DROP FUNCTION IF EXISTS pii.test_pause_transition()")

        while True:
            try:
                run(cleanup())
                break
            except PortError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)
    assert wait_status(app, start, RunStatus.WAITING_FOR_USER) == waiting
    assert (
        run(
            PostgresConversationRepository(Database(DSN)).get(
                start.principal, resume.response.evidence_ref
            )
        )
        is None
    )
    run(app.runtime.resume(resume))
    wait_status(app, start, RunStatus.COMPLETED)


@pytest.mark.skipif(
    not os.environ.get("PIB_TEST_DAPRD_PID") or not os.environ.get("PIB_TEST_DAPRD"),
    reason="explicit owned sidecar process required",
)
def test_A13_kill_restart_actual_sidecar_persistent_workflow_state(worker, tmp_path):
    import signal

    worker()
    app = application(DSN)
    start = request("clarify")
    run(app.runtime.start(start))
    waiting = wait_status(app, start, RunStatus.WAITING_FOR_USER)
    os.kill(int(os.environ["PIB_TEST_DAPRD_PID"]), signal.SIGTERM)
    time.sleep(0.5)
    log = (tmp_path / "sidecar.log").open("w", encoding="utf-8")
    arguments = [
        os.environ["PIB_TEST_DAPRD"],
        "--app-id",
        "pii-runtime",
        "--dapr-http-port",
        "3500",
        "--dapr-grpc-port",
        "50001",
        "--placement-host-address",
        "127.0.0.1:50006",
        "--scheduler-host-address",
        "127.0.0.1:50007",
        "--resources-path",
        str(Path("infra/dapr/components").resolve()),
        "--metrics-port",
        "59090",
        "--log-level",
        "warn",
    ]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    sidecar = subprocess.Popen(
        arguments, env=os.environ, stdout=log, stderr=subprocess.STDOUT, creationflags=flags
    )
    os.environ["PIB_TEST_DAPRD_PID"] = str(sidecar.pid)
    Path(os.environ.get("PIB_TEST_DAPRD_PID_FILE", str(tmp_path / "sidecar.pid"))).write_text(
        str(sidecar.pid), encoding="utf-8"
    )
    wait_for_dapr(process=sidecar)
    fresh = application(DSN)
    assert wait_status(fresh, start, RunStatus.WAITING_FOR_USER) == waiting
    run(fresh.runtime.resume(response(start, waiting)))
    completed = wait_status(fresh, start, RunStatus.COMPLETED)
    assert completed.usage.model_calls == 3
    log.close()


def test_A14_stale_proposal_cannot_overwrite_newer_canonical_version(worker):
    from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository

    worker()
    app = application(DSN)
    first = request("clarify")
    run(app.runtime.start(first))
    waiting = wait_status(app, first, RunStatus.WAITING_FOR_USER)
    newer = request().model_copy(update={"principal": first.principal})
    newer = newer.model_copy(
        update={
            "input": {
                **newer.input,
                "conversation_id": first.input["conversation_id"],
            }
        }
    )
    run(app.runtime.start(newer))
    newest = wait_status(app, newer, RunStatus.COMPLETED)
    run(app.runtime.resume(response(first, waiting)))
    stale = wait_status(app, first, RunStatus.FAILED)
    assert stale.error.code == "STALE_CANONICAL_VERSION"
    current = run(
        PostgresCanonicalIntentRepository(Database(DSN)).current(
            first.principal,
            first.input["conversation_id"],
        )
    )
    assert current.version == 1
    assert newest.result_ref == f"{current.canonical_ref}@1"
