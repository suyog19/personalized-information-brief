"""Actual PostgreSQL/process fencing; only uniquely named disposable TEST resources.

The loopback database and synthetic provider marker below never contact AWS/IAM or
a model provider. These are operational failure tests, not semantic acceptance.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "infra/cloud/pib-dev/populated_handoff.py"
pytestmark = pytest.mark.skipif(
    not (os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DOCKER_HANDOFF")),
    reason="explicit disposable PostgreSQL/Docker TEST run required",
)


def handoff():
    spec = importlib.util.spec_from_file_location("populated_handoff_process_test", MODULE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(MODULE.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def docker(*args, input=None, check=True):
    result = subprocess.run(
        ["docker", *args], input=input, capture_output=True, text=True, check=False, timeout=30
    )
    if check and result.returncode:
        raise AssertionError(result.stderr[-2000:])
    return result


@pytest.fixture(scope="module")
def cluster():
    name = "pib-handoff-isolated-" + uuid4().hex[:12]
    docker(
        "run",
        "--rm",
        "--detach",
        "--name",
        name,
        "--label",
        "pib.test=populated-handoff",
        "--env",
        "POSTGRES_PASSWORD=synthetic-handoff-only",
        "--env",
        "POSTGRES_DB=pii_dev",
        "--publish",
        "127.0.0.1::5432",
        "postgres:16-alpine",
    )
    try:
        deadline = time.monotonic() + 30
        while True:
            result = docker(
                "exec",
                name,
                "pg_isready",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
                "-d",
                "pii_dev",
                check=False,
            )
            if result.returncode == 0:
                break
            if time.monotonic() > deadline:
                raise AssertionError("disposable PostgreSQL did not become ready")
            time.sleep(0.1)
        port = docker("port", name, "5432/tcp").stdout.strip().rsplit(":", 1)[1]
        command = [
            "docker",
            "exec",
            "-i",
            name,
            "psql",
            "-X",
            "-q",
            "-A",
            "-t",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            "pii_dev",
        ]
        docker(
            "exec",
            name,
            "psql",
            "-X",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            "pii_dev",
            "-c",
            "CREATE ROLE pii_app LOGIN PASSWORD 'synthetic-test-only' "
            "NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS",
        )
        yield {
            "name": name,
            "command": command,
            "dsn": f"postgresql://pii_app:synthetic-test-only@127.0.0.1:{port}/pii_dev",
        }
    finally:
        # Only the exact, uniquely named TEST container created above is stopped.
        docker("stop", "--time", "5", name, check=False)


@pytest.fixture
def state(cluster):
    docker(
        "exec",
        cluster["name"],
        "psql",
        "-X",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        "pii_dev",
        "-c",
        """
        ALTER ROLE pii_app IN DATABASE pii_dev RESET default_transaction_read_only;
        DROP SCHEMA IF EXISTS pii CASCADE;
        CREATE SCHEMA pii;
        GRANT USAGE ON SCHEMA pii TO pii_app;
        CREATE TABLE pii.runs(
            run_id text PRIMARY KEY,status text NOT NULL,record jsonb NOT NULL,
            owner_scope text DEFAULT 'synthetic-owner');
        CREATE TABLE pii.operations(run_id text,operation_ref text,record jsonb,
            fingerprint text DEFAULT repeat('b',64));
        CREATE TABLE pii.research_budget_operations(
            operation_ref text,reserved_usd numeric,actual_usd numeric,
            owner_scope text DEFAULT 'synthetic-owner',run_ref text DEFAULT 'research-run',
            fingerprint text DEFAULT repeat('b',64));
        CREATE TABLE pii.research_runs(owner_scope text,run_ref text,runtime_run_ref text);
        CREATE TABLE pii.claims(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, producer text);
        CREATE TABLE pii.outbox(delivered boolean);
        CREATE TABLE pii.interactions(status text);
        CREATE TABLE pii.intent_presentations(body jsonb);
        CREATE TABLE pii.fulfilment_schedules(body jsonb);
        CREATE TABLE pii.fulfilment_occurrences(status text);
        CREATE TABLE pii.conversation_executions(state text);
        CREATE TABLE pii.conversation_learning_dispatches(outcome text);
        CREATE TABLE pii.feedback_dispatches(owner_scope text,request jsonb);
        CREATE TABLE pii.feedback_effect_dispatches(owner_scope text,request jsonb);
        INSERT INTO pii.runs(run_id,status,record) VALUES ('retained-run','FAILED',
            '{"snapshot":{"agent_run_id":"retained-run","status":"FAILED",
              "usage":{"reserved_cost_usd":0.255726,"reserved_tokens":111479}}}');
        INSERT INTO pii.operations VALUES ('retained-run','retained-op',
            jsonb_build_object('agent_run_id','retained-run','operation_ref','retained-op',
              'status','FAILED','kind','MODEL',
              'request_fingerprint',repeat('b',64),'attribution',jsonb_build_object(
                'financial_outcome','UNRESOLVED','cost_reservation',0.255726,
                'token_reservation',111479),'error',jsonb_build_object(
                  'model_execution',jsonb_build_object('phase','DISPATCH',
                    'operation_ref','retained-op'))));
        INSERT INTO pii.research_runs VALUES ('synthetic-owner','research-run','retained-run');
        INSERT INTO pii.research_budget_operations VALUES ('retained-op',0.255726,NULL);
        GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA pii TO pii_app;
        GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA pii TO pii_app;
        """,
    )
    return cluster


def fresh_app_sql(state, sql):
    return docker(
        "exec",
        "--env",
        "PGPASSWORD=synthetic-test-only",
        state["name"],
        "psql",
        "-X",
        "-q",
        "-A",
        "-t",
        "-v",
        "ON_ERROR_STOP=1",
        "-h",
        "127.0.0.1",
        "-U",
        "pii_app",
        "-d",
        "pii_dev",
        "-c",
        sql,
        check=False,
    )


def test_persistent_fence_survives_controller_loss_and_rejects_new_admissions(state):
    module = handoff()
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        original = fence.role_setting()
        assert original is None
        fence.freeze()
        before = fence.snapshot()
        fence.install()
        # This is a real psql/DB lock-holder exit. Transaction locks disappear,
        # but the committed role fence must survive the controller process loss.
        holder.close()
        result = fresh_app_sql(state, "INSERT INTO pii.claims(producer) VALUES ('public-api')")
        assert result.returncode != 0
        assert "read-only" in result.stderr
        result = fresh_app_sql(state, "UPDATE pii.research_budget_operations SET actual_usd=0")
        assert result.returncode != 0
        assert "read-only" in result.stderr
    with (
        module.SqlSession(state["command"]) as reader,
        module.SqlSession(state["command"]) as control,
    ):
        recovered = module.DatabaseFence(reader, control)
        assert recovered.role_setting() == "on"
        assert recovered.snapshot() == before
        recovered.restore(original)
    assert (
        fresh_app_sql(state, "INSERT INTO pii.claims(producer) VALUES ('accepted-api')").returncode
        == 0
    )


@pytest.mark.parametrize("setting", [None, "off", "on"])
def test_role_default_restores_exact_prior_database_specific_setting(state, setting):
    module = handoff()
    if setting is not None:
        docker(
            "exec",
            state["name"],
            "psql",
            "-X",
            "-U",
            "postgres",
            "-d",
            "pii_dev",
            "-c",
            f"ALTER ROLE pii_app IN DATABASE pii_dev SET default_transaction_read_only={setting}",
        )
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        assert fence.role_setting() == setting
        fence.freeze()
        before = fence.snapshot()
        fence.install()
        fence.release()
        assert fence.role_setting() == "on"
        assert fence.snapshot() == before
        fence.restore(setting)
        assert fence.role_setting() == setting


PRODUCER = """
import os
from pathlib import Path
import psycopg
try:
    with psycopg.connect(os.environ['HANDOFF_TEST_DSN']) as connection:
        connection.execute(
            'INSERT INTO pii.claims(producer) VALUES (%s)', (os.environ['HANDOFF_TEST_KIND'],)
        )
    # Synthetic provider is observable outside DB transaction. It can only be
    # reached after durable dispatch admission, matching the real capability order.
    Path(os.environ['HANDOFF_TEST_MARKER']).write_text('provider dispatched')
except psycopg.errors.ReadOnlySqlTransaction:
    raise SystemExit(23)
"""


@pytest.mark.parametrize(
    "producer", ["public-api", "private-api", "background", "recurrence", "retry", "outbox"]
)
def test_fresh_process_producers_cannot_dispatch_while_fenced(state, tmp_path, producer):
    module = handoff()
    marker = tmp_path / "synthetic-provider-call"
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        before = fence.snapshot()
        fence.install()
        fence.release()
        result = subprocess.run(
            [sys.executable, "-c", PRODUCER],
            env={
                **os.environ,
                "HANDOFF_TEST_DSN": state["dsn"],
                "HANDOFF_TEST_KIND": producer,
                "HANDOFF_TEST_MARKER": str(marker),
            },
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 23, result.stderr
        assert not marker.exists()
        assert fence.snapshot() == before
        fence.restore(None)
    # The same actual process succeeds only after explicit fence restoration.
    result = subprocess.run(
        [sys.executable, "-c", PRODUCER],
        env={
            **os.environ,
            "HANDOFF_TEST_DSN": state["dsn"],
            "HANDOFF_TEST_KIND": producer,
            "HANDOFF_TEST_MARKER": str(marker),
        },
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert marker.read_text() == "provider dispatched"


def test_database_fence_preserves_terminal_obligation(state):
    module = handoff()
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        before = fence.snapshot()
        fence.install()
        fence.release()
        assert (
            fresh_app_sql(
                state, "SELECT reserved_usd::text FROM pii.research_budget_operations"
            ).stdout.strip()
            == "0.255726"
        )
        assert fresh_app_sql(state, "SELECT status FROM pii.runs").stdout.strip() == "FAILED"
        assert fence.snapshot() == before
        fence.restore(None)


def test_existing_writable_application_session_cannot_survive_fence_installation(state):
    module = handoff()
    app_command = [
        "docker",
        "exec",
        "-i",
        "--env",
        "PGPASSWORD=synthetic-test-only",
        state["name"],
        "psql",
        "-X",
        "-q",
        "-A",
        "-t",
        "-v",
        "ON_ERROR_STOP=1",
        "-h",
        "127.0.0.1",
        "-U",
        "pii_app",
        "-d",
        "pii_dev",
    ]
    with module.SqlSession(app_command) as old_app:
        assert old_app.query("SELECT to_json(current_setting('transaction_read_only'))") == "off"
        with (
            module.SqlSession(state["command"]) as holder,
            module.SqlSession(state["command"]) as control,
        ):
            fence = module.DatabaseFence(holder, control)
            fence.freeze()
            fence.install()
            with pytest.raises((ValueError, RuntimeError, OSError)):
                old_app.query("SELECT to_json(1)")
            fence.release()
            assert (
                fresh_app_sql(
                    state, "INSERT INTO pii.claims(producer) VALUES ('reconnect')"
                ).returncode
                != 0
            )
            fence.restore(None)


def test_old_transaction_finishes_before_freeze_witness_is_taken(state):
    module = handoff()
    with (
        module.SqlSession(state["command"]) as old_writer,
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        old_writer.query(
            "BEGIN; INSERT INTO pii.claims(producer) VALUES ('already-admitted'); SELECT to_json(1)"
        )
        finished = threading.Event()

        def finish_admitted():
            time.sleep(0.2)
            old_writer.query("COMMIT; SELECT to_json(1)")
            finished.set()

        thread = threading.Thread(target=finish_admitted)
        thread.start()
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        assert finished.wait(2)
        thread.join(timeout=2)
        assert not thread.is_alive()
        before = fence.snapshot()
        fence.install()
        fence.release()
        assert fresh_app_sql(state, "SELECT count(*) FROM pii.claims").stdout.strip() == "1"
        assert fence.snapshot() == before
        fence.restore(None)


def test_unfinished_old_transaction_times_out_freeze_without_installing_fence(state):
    module = handoff()
    with (
        module.SqlSession(state["command"]) as old_writer,
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        old_writer.query(
            "BEGIN; INSERT INTO pii.claims(producer) VALUES ('not-finished'); SELECT to_json(1)"
        )
        fence = module.DatabaseFence(holder, control)
        with pytest.raises(ValueError):
            fence.freeze()
        assert fence.role_setting() is None
        # The operator has not killed the writer or discarded its transaction.
        old_writer.query("COMMIT; SELECT to_json(1)")
        assert fresh_app_sql(state, "SELECT count(*) FROM pii.claims").stdout.strip() == "1"
        assert (
            fresh_app_sql(
                state, "SELECT reserved_usd::text FROM pii.research_budget_operations"
            ).stdout.strip()
            == "0.255726"
        )


def test_unknown_or_nonzero_work_count_never_passes_quiescence_check():
    module = handoff()
    # The count shape is supplied by actual work_counts; omission/unknown must not
    # become an implicit zero. This complements DB/provider process tests above.
    zero = dict.fromkeys(
        (
            "runs",
            "operations",
            "outbox",
            "interactions",
            "presentations",
            "schedules",
            "occurrences",
            "conversations",
            "learning",
            "feedback",
            "advisory",
            "prepared",
        ),
        0,
    )
    module.check_quiescent(zero)
    for value in (1, -1, None, False, "0"):
        with pytest.raises(ValueError):
            module.check_quiescent({**zero, "operations": value})


@pytest.mark.parametrize(
    "pending_sql,blocked_count",
    [
        ("INSERT INTO pii.runs(run_id,status,record) VALUES ('active','RUNNING','{}')", "runs"),
        (
            "INSERT INTO pii.operations VALUES "
            "('retained-run','active','{\"status\":\"STARTED\"}')",
            "operations",
        ),
        (
            "INSERT INTO pii.operations VALUES "
            "('retained-run','queued','{\"status\":\"DEFERRED\"}')",
            "operations",
        ),
        ("INSERT INTO pii.outbox VALUES (false)", "outbox"),
        ("INSERT INTO pii.interactions VALUES ('OPEN')", "interactions"),
        ("INSERT INTO pii.intent_presentations VALUES (NULL)", "presentations"),
        ('INSERT INTO pii.fulfilment_schedules VALUES (\'{"status":"ACTIVE"}\')', "schedules"),
        ("INSERT INTO pii.fulfilment_occurrences VALUES ('QUEUED')", "occurrences"),
        ("INSERT INTO pii.fulfilment_occurrences VALUES ('DISPATCHING')", "occurrences"),
        ("INSERT INTO pii.conversation_executions VALUES ('ADMITTED')", "conversations"),
        ("INSERT INTO pii.conversation_learning_dispatches VALUES ('RESERVED')", "learning"),
        (
            "INSERT INTO pii.feedback_dispatches VALUES "
            "('synthetic-owner','{\"agent_run_id\":\"missing-run\"}')",
            "feedback",
        ),
    ],
)
def test_real_pending_work_blocks_handoff_without_changing_retained_state(
    state, pending_sql, blocked_count
):
    module = handoff()
    docker(
        "exec",
        state["name"],
        "psql",
        "-X",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        "pii_dev",
        "-c",
        pending_sql,
    )
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        before = fence.snapshot()
        counts = fence.work_counts()
        assert counts[blocked_count] == 1
        with pytest.raises(ValueError, match="Active/pending"):
            module.check_quiescent(counts)
        assert fence.snapshot() == before
        assert fence.role_setting() is None  # No persistent fence or financial mutation.
        fence.release()


def test_terminal_failed_obligation_is_quiescent_but_worker_lock_is_not(state):
    module = handoff()
    with (
        module.SqlSession(state["command"]) as worker,
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        module.check_quiescent(fence.work_counts())
        module.terminal_obligations(holder)
        worker.query("SELECT to_json(pg_advisory_lock(581117))")
        counts = fence.work_counts()
        assert counts["advisory"] == 1
        with pytest.raises(ValueError):
            module.check_quiescent(counts)
        worker.query("SELECT to_json(pg_advisory_unlock(581117))")
        module.check_quiescent(fence.work_counts())
        fence.release()


@pytest.mark.parametrize(
    "corruption_sql",
    [
        "UPDATE pii.operations SET record=jsonb_set(record,'{attribution,cost_reservation}',"
        "'\"NaN\"'::jsonb)",
        "UPDATE pii.operations SET record=jsonb_set(record,'{attribution,cost_reservation}',"
        "'\"Infinity\"'::jsonb)",
        "UPDATE pii.operations SET record=jsonb_set(record,'{attribution,token_reservation}',"
        "'1.5'::jsonb)",
        "UPDATE pii.runs SET record=jsonb_set(record,'{snapshot,status}','\"RUNNING\"'::jsonb)",
        "UPDATE pii.runs SET record=jsonb_set(record,'{snapshot,usage,reserved_cost_usd}',"
        "'0.01'::jsonb)",
        "UPDATE pii.research_budget_operations SET owner_scope='other-owner'",
        "UPDATE pii.research_budget_operations SET fingerprint=repeat('c',64)",
        "UPDATE pii.research_budget_operations SET actual_usd=0",
        "UPDATE pii.research_budget_operations SET reserved_usd='NaN'::numeric",
        "UPDATE pii.operations SET record=record-'error'",
        "UPDATE pii.operations SET record=jsonb_set(record,'{error,model_execution,operation_ref}',"
        "'\"other-operation\"'::jsonb)",
        "UPDATE pii.operations SET fingerprint=repeat('c',64)",
        "DELETE FROM pii.research_budget_operations",
    ],
)
def test_actual_sql_rejects_nonfinite_or_unmatched_financial_obligation(state, corruption_sql):
    module = handoff()
    docker(
        "exec",
        state["name"],
        "psql",
        "-X",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        "pii_dev",
        "-c",
        corruption_sql,
    )
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        before = fence.snapshot()
        with pytest.raises(ValueError, match="terminal financial obligation"):
            module.terminal_obligations(holder)
        assert fence.snapshot() == before
        assert fence.role_setting() is None
        fence.release()


def test_actual_sql_rejects_multiple_obligations_exceeding_parent_reservation(state):
    module = handoff()
    docker(
        "exec",
        state["name"],
        "psql",
        "-X",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        "pii_dev",
        "-c",
        """
        INSERT INTO pii.operations
        SELECT run_id,'second-op',jsonb_set(jsonb_set(record,'{operation_ref}',
            '"second-op"'::jsonb),'{error,model_execution,operation_ref}',
            '"second-op"'::jsonb),fingerprint FROM pii.operations;
        INSERT INTO pii.research_budget_operations
        SELECT 'second-op',reserved_usd,actual_usd,owner_scope,run_ref,fingerprint
        FROM pii.research_budget_operations;
        """,
    )
    with (
        module.SqlSession(state["command"]) as holder,
        module.SqlSession(state["command"]) as control,
    ):
        fence = module.DatabaseFence(holder, control)
        fence.freeze()
        before = fence.snapshot()
        with pytest.raises(ValueError, match="terminal financial obligation"):
            module.terminal_obligations(holder)
        assert fence.snapshot() == before
        fence.release()


class RealContainerOperator:
    """TEST routing adapter; every state read/signal uses actual Docker processes."""

    def __init__(self, name):
        self.name = name

    def compose(self, *args, env):
        assert args == ("ps", "-aq", "pib-runtime")
        return docker("inspect", "--format", "{{.Id}}", self.name).stdout

    def execute(self, command):
        assert command[0] == "docker"
        return docker(*command[1:]).stdout


@pytest.mark.parametrize("ignores_termination", [False, True])
def test_actual_container_graceful_drain_or_bounded_safe_failure(cluster, ignores_termination):
    module = handoff()
    name = "pib-handoff-drain-" + uuid4().hex[:12]
    term = "" if ignores_termination else "exit 0"
    script = (
        f"trap '{term}' TERM; trap 'exit 0' USR1; "
        "echo synthetic-worker-ready; while true; do sleep 0.1; done"
    )
    docker(
        "run",
        "--detach",
        "--network",
        "none",
        "--name",
        name,
        "--label",
        "pib.test=populated-handoff-drain",
        "--restart",
        "unless-stopped",
        "--entrypoint",
        "sh",
        "postgres:16-alpine",
        "-c",
        script,
    )
    try:
        deadline = time.monotonic() + 10
        while "synthetic-worker-ready" not in docker("logs", name).stdout:
            assert time.monotonic() < deadline
            time.sleep(0.05)
        operator = RealContainerOperator(name)
        if ignores_termination:
            with pytest.raises(ValueError, match="NEVER force-kill"):
                module.graceful(operator, "pib-runtime", {}, timeout=0.3)
            state = json.loads(docker("inspect", name).stdout)[0]
            assert state["State"]["Running"]
            assert not state["State"]["OOMKilled"]
            assert state["HostConfig"]["RestartPolicy"]["Name"] == "no"
        else:
            module.graceful(operator, "pib-runtime", {}, timeout=5)
            assert docker("ps", "-q", "--filter", "name=^/" + name + "$").stdout.strip() == ""
    finally:
        # A separate TEST-only signal exits even the intentionally TERM-resistant
        # synthetic worker. The production drain function never force-kills it.
        docker("kill", "--signal", "SIGUSR1", name, check=False)
        docker("wait", name, check=False)
        docker("rm", name, check=False)


FILE_FENCE_PROCESS = r'''
import json,os,shutil,subprocess,sys,tempfile,time
from pathlib import Path
source=Path(sys.argv[1]);sys.path.insert(0,str(source/'infra/cloud/pib-dev'))
from populated_handoff import FileFence
child = r"""
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]+'/src')
from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.model.models import ModelRequest,ModelResponse,ModelUsage
root=Path(sys.argv[2])
class Provider:
 async def generate(self,request,output_type):
  if len(sys.argv)>3 and sys.argv[3]=='inflight':
   (root/'calls/provider-started').write_text('started')
   while not (root/'calls/provider-finish').exists():await asyncio.sleep(.01)
  (root/'calls'/'provider-marker').write_text('dispatched')
  return ModelResponse(output={'decision':'DENY','minimized_excerpt':''},
   provider='test',model='test',usage=ModelUsage(input_tokens=10,output_tokens=5))
request=ModelRequest(operation_ref='synthetic-pre-db-sanitizer',instructions='test',
 input_json='{}',prompt_version='test',output_schema_version='test',max_output_tokens=100)
try:
 asyncio.run(LocalAcceptanceBudget(Provider(),root/'acceptance/model-ledger.json',0.000002,0.000010,lock_timeout_seconds=.2).generate(request,PrivacyDecision))
except (PermissionError,OSError):
 raise SystemExit(23)
"""
def as_app():
 os.setgid(10001);os.setuid(10001)
with tempfile.TemporaryDirectory(prefix='pib-local-model-handoff-') as temp:
 root=Path(temp);root.chmod(0o755)
 public_source=root/'public-source';public_source.mkdir(mode=0o755)
 shutil.copytree(source/'src',public_source/'src',ignore=shutil.ignore_patterns('__pycache__'))
 for name in ['acceptance','calls']:
  (root/name).mkdir(mode=0o700);os.chown(root/name,10001,10001)
 ledger=root/'acceptance/model-ledger.json'
 ledger.write_text(json.dumps({'approval_ref':'test-only','max_calls':3,'max_usd':1,'single_attempt_per_operation':True,'calls':[]}))
 lock=root/'acceptance/model-ledger.dispatch.lock';lock.write_bytes(b'0')
 for path in (ledger,lock):path.chmod(0o600);os.chown(path,10001,10001)
 before=ledger.read_bytes();fence=FileFence(root);original=fence.metadata()
 if len(sys.argv)>2 and sys.argv[2]=='inflight':
  active=subprocess.Popen([str(Path(sys.executable).resolve()),'-c',child,str(public_source),str(root),'inflight'],
   preexec_fn=as_app,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  deadline=time.monotonic()+5
  while not (root/'calls/provider-started').exists():
   assert time.monotonic()<deadline
   time.sleep(.01)
  try:fence.acquire(timeout=.1)
  except ValueError as error:assert 'still active' in str(error)
  else:raise AssertionError('in-flight provider call must block handoff')
  assert fence.metadata()==original
  (root/'calls/provider-finish').write_text('finish')
  stdout,stderr=active.communicate(timeout=5)
  assert active.returncode==0,(stdout,stderr)
  calls=json.loads(ledger.read_text())['calls']
  assert len(calls)==1 and calls[0]['status']=='COMPLETED'
  fence.acquire(timeout=1);fence.install(original);fence.restore(original);fence.close()
  print('real-local-budget-drain-pass')
  raise SystemExit(0)
 controller=("import os,sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);"
  "from populated_handoff import FileFence;f=FileFence(Path(sys.argv[2]));"
  "o=f.metadata();f.acquire(timeout=1);f.install(o);os._exit(47)")
 result=subprocess.run([sys.executable,'-c',controller,str(source/'infra/cloud/pib-dev'),str(root)])
 assert result.returncode==47
 fence.verify(original)
 result=subprocess.run([str(Path(sys.executable).resolve()),'-c',child,str(public_source),str(root)],preexec_fn=as_app,capture_output=True,text=True,timeout=10)
 assert result.returncode==23,(result.returncode,result.stderr)
 assert not (root/'calls/provider-marker').exists()
 assert ledger.read_bytes()==before
 fence.acquire(timeout=1);fence.restore(original);fence.close()
 result=subprocess.run([str(Path(sys.executable).resolve()),'-c',child,str(public_source),str(root)],preexec_fn=as_app,capture_output=True,text=True,timeout=10)
 assert result.returncode==0,(result.returncode,result.stderr)
 assert (root/'calls/provider-marker').read_text()=='dispatched'
 assert len(json.loads(ledger.read_text())['calls'])==1
 print('real-local-budget-fence-pass')
'''


@pytest.mark.skipif(os.name != "posix", reason="Linux UID/DAC permissions; cloud runtime is Linux")
def test_actual_file_ledger_provider_is_fenced_after_controller_process_dies():
    command = [sys.executable, "-c", FILE_FENCE_PROCESS, str(ROOT)]
    if os.geteuid() != 0:
        assert shutil.which("sudo"), "Linux operational fence test requires existing sudo"
        command = ["sudo", "-n", *command]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "real-local-budget-fence-pass" in result.stdout


@pytest.mark.skipif(os.name != "posix", reason="Linux UID/DAC permissions; cloud runtime is Linux")
def test_actual_inflight_file_ledger_provider_finishes_before_fence_can_install():
    command = [sys.executable, "-c", FILE_FENCE_PROCESS, str(ROOT), "inflight"]
    if os.geteuid() != 0:
        assert shutil.which("sudo"), "Linux operational fence test requires existing sudo"
        command = ["sudo", "-n", *command]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "real-local-budget-drain-pass" in result.stdout


@pytest.mark.parametrize("scenario", ["accept", "rollback"])
def test_coordinator_with_real_database_unprivileged_application_and_edge_processes(
    state, scenario
):
    script = ROOT / "tests/fixtures/populated_handoff_process.py"
    admin = state["dsn"].replace("pii_app:synthetic-test-only", "postgres:synthetic-handoff-only")
    if os.name == "posix":
        command = [sys.executable, str(script), "main", str(ROOT), admin, state["dsn"], scenario]
        if os.geteuid() != 0:
            command = ["sudo", "-n", *command]
    else:
        command = [
            "docker",
            "run",
            "--rm",
            "--network",
            "container:" + state["name"],
            "--entrypoint",
            "python",
            "--mount",
            f"type=bind,source={ROOT},target=/work,readonly",
            "--workdir",
            "/work",
            "-e",
            "PYTHONPATH=/work/src",
            "pib145-fast-local:verified",
            "tests/fixtures/populated_handoff_process.py",
            "main",
            "/work",
            "postgresql://postgres:synthetic-handoff-only@127.0.0.1:5432/pii_dev",
            "postgresql://pii_app:synthetic-test-only@127.0.0.1:5432/pii_dev",
            scenario,
        ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "coordinator-real-process-" + scenario + "-pass" in result.stdout
