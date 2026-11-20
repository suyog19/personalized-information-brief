"""Synthetic process fixture for the real populated handoff coordinator.

Runs only inside disposable PostgreSQL/filesystem state supplied by its test.
No AWS, platform principal, external model/provider or production resource access.
"""

import asyncio
import http.client
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import psycopg

SOURCE = Path(sys.argv[2])
sys.path.insert(0, str(SOURCE / "src"))
sys.path.insert(0, str(SOURCE / "infra/cloud/pib-dev"))


def request(port, path, method="GET"):
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    client.request(method, path)
    response = client.getresponse()
    response.read()
    return response.status


def worker():
    """Real unprivileged HTTP/process startup with actual terminal recovery/gates."""
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.runtime import PostgresRuntimeRepository
    from pib.bootstrap.durable_runtime import deployed_versions
    from pib.model.models import ModelRequest, ModelResponse, ModelUsage
    from pib.runtime.execution import RuntimeService

    root = Path(os.environ["HANDOFF_FIXTURE_ROOT"])
    dsn = os.environ["PIB_POSTGRES_DSN"]
    edge = os.environ.get("HANDOFF_FIXTURE_EDGE") == "1"

    async def recover():
        repository = PostgresRuntimeRepository(
            Database(dsn), deployed_versions("fixture", "fixture")
        )
        result = await RuntimeService._advance(
            SimpleNamespace(repository=repository), "retained-run"
        )
        assert result == {"status": "FAILED"}

    if not edge:
        asyncio.run(recover())
        if os.environ.get("HANDOFF_FIXTURE_AUTONOMOUS") == "1":

            class Provider:
                async def generate(self, value, output_type):
                    (root / "calls/provider-marker").write_text("synthetic provider")
                    return ModelResponse(
                        output={"decision": "DENY", "minimized_excerpt": ""},
                        provider="fixture",
                        model="fixture",
                        usage=ModelUsage(input_tokens=10, output_tokens=5),
                    )

            value = ModelRequest(
                operation_ref="synthetic-autonomy",
                instructions="fixture",
                input_json="{}",
                prompt_version="fixture",
                output_schema_version="fixture",
                max_output_tokens=100,
            )
            try:
                asyncio.run(
                    LocalAcceptanceBudget(
                        Provider(),
                        root / "acceptance/model-ledger.json",
                        0.000002,
                        0.00001,
                        lock_timeout_seconds=0.2,
                    ).generate(value, PrivacyDecision)
                )
            except PermissionError:
                pass  # Expected durable file fence before DB admission.
            try:
                with psycopg.connect(dsn) as connection:
                    connection.execute("INSERT INTO pii.claims(producer) VALUES ('autonomous')")
            except psycopg.errors.ReadOnlySqlTransaction:
                pass  # Expected durable database fence.

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if edge:
                code = request(8000, self.path)
            elif self.path == "/healthz":
                with psycopg.connect(dsn) as connection:
                    assert connection.execute("SELECT 1").fetchone()[0] == 1
                code = 503 if os.environ.get("HANDOFF_FIXTURE_BAD_HEALTH") == "1" else 200
            else:
                code = 401
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"{}")

        def do_POST(self):
            if edge:
                code = request(8000, self.path, "POST")
            else:
                try:
                    with psycopg.connect(dsn) as connection:
                        connection.execute("INSERT INTO pii.claims(producer) VALUES ('http')")
                    (root / "calls/http-marker").write_text("synthetic dispatch")
                    code = 202
                except psycopg.errors.ReadOnlySqlTransaction:
                    code = 503
            self.send_response(code)
            self.end_headers()

    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", int(os.environ["HANDOFF_FIXTURE_PORT"])), Handler
    )
    server.serve_forever()


class Session:
    """Actual libpq transactions, replacing only the Docker/psql transport."""

    def __init__(self, dsn):
        self.connection = psycopg.connect(dsn, autocommit=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.connection.close()

    def query(self, sql):
        try:
            cursor = self.connection.execute(sql)
            values = []
            while True:
                if cursor.description:
                    values.extend(row[0] for row in cursor.fetchall())
                if not cursor.nextset():
                    break
            return values[0] if len(values) == 1 else values
        except psycopg.Error as error:
            raise ValueError("Synthetic operator SQL failed") from error


def release(tag):
    return {
        "source_tag": tag,
        "filesystem_uuid": "test-only",
        "configuration": {"same": "a" * 64},
        "migrations": {"same": "b" * 64},
        "live_authority_sha256": "c" * 64,
        "images": {
            "runtime": "runtime:" + tag,
            "admin-edge": "admin:" + tag,
            **dict.fromkeys(
                ("consumer-edge", "dapr-placement", "dapr-scheduler", "dapr-sidecar"), "same"
            ),
        },
    }


def main():
    import populated_handoff as module

    from pib.bootstrap.durable_runtime import deployed_versions
    from pib.core.errors import ErrorCategory
    from pib.identity.models import Principal
    from pib.runtime.models import ResourceLimits, RunSnapshot, RunStatus
    from pib.runtime.policy import fail
    from pib.runtime.records import AgentRunRecord

    admin_dsn, app_dsn, scenario = sys.argv[3:6]
    old, new = "1" * 40, "2" * 40
    assert scenario in {"accept", "rollback"}
    now = datetime.now(UTC)
    record = AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id="retained-run",
            status=RunStatus.FAILED,
            versions=deployed_versions("fixture", "fixture"),
            revision=1,
            usage={"reserved_cost_usd": 0.255726, "reserved_tokens": 111479},
            error=fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_incomplete").error,
        ),
        principal=Principal(user_id="synthetic-process-owner"),
        conversation_id="synthetic",
        limits=ResourceLimits(),
        agent_definition="synthetic",
        working_state={},
        created_at=now,
        updated_at=now,
    )
    with psycopg.connect(admin_dsn) as connection:
        connection.execute(
            "UPDATE pii.runs SET record=%s::jsonb WHERE run_id='retained-run'",
            (record.model_dump_json(),),
        )

    with tempfile.TemporaryDirectory(prefix="pib-coordinator-process-") as directory:
        root = Path(directory)
        root.chmod(0o755)
        # UID10001 must not depend on the CI runner's private home permissions.
        # Copy only TEST source code, never credentials or runtime records.
        public_source = root / "public-source"
        public_source.mkdir(mode=0o755)
        shutil.copytree(
            SOURCE / "src", public_source / "src", ignore=shutil.ignore_patterns("__pycache__")
        )
        public_script = public_source / "process.py"
        shutil.copyfile(__file__, public_script)
        for name in (
            "provider-key",
            "provider-credentials",
            "knowledge-authority",
            "acceptance",
            "research",
            "calls",
        ):
            (root / name).mkdir(mode=0o700)
            os.chown(root / name, 10001, 10001)
        ledger = root / "acceptance/model-ledger.json"
        ledger.write_text(
            json.dumps(
                {
                    "approval_ref": "fixture",
                    "max_calls": 3,
                    "max_usd": 1,
                    "single_attempt_per_operation": True,
                    "calls": [
                        {
                            "status": "COMPLETED",
                            "operation_hash": "e" * 64,
                            "charged_usd": 0.00007,
                            "input_tokens": 10,
                            "output_tokens": 5,
                        }
                    ],
                }
            )
        )
        dispatch_lock = root / "acceptance/model-ledger.dispatch.lock"
        dispatch_lock.write_text("0")
        for path in (ledger, dispatch_lock):
            path.chmod(0o600)
            os.chown(path, 10001, 10001)
        (root / "deployment.env").write_text("fixture-only")
        (root / "release.json").write_text(json.dumps(release(old)))
        before_ledger = ledger.read_bytes()
        processes = {}

        def as_app():
            os.setgid(10001)
            os.setuid(10001)

        class Operator:
            def preflight(self, *_):
                pass

            def verify_metadata_policy(self, **_):
                pass

            def verify_workload_model(self, *_):
                pass

            def live_authority_digest(self, *_):
                return "c" * 64

            def release_identity(self, tag, *_, **__):
                value = release(tag)
                del value["live_authority_sha256"]
                return value

            def verify_release(self, location, tag, *_, **__):
                assert json.loads((location / "release.json").read_text()) == release(tag)

            def launch(self, service, tag):
                previous = processes.get(service)
                assert previous is None or previous[0].poll() is not None
                env = {
                    **os.environ,
                    "PIB_POSTGRES_DSN": app_dsn,
                    "HANDOFF_FIXTURE_ROOT": str(root),
                    "HANDOFF_FIXTURE_PORT": str(
                        {"pib-runtime": 8000, "consumer-edge": 18443, "operator-edge": 18080}[
                            service
                        ]
                    ),
                    "HANDOFF_FIXTURE_EDGE": "0" if service == "pib-runtime" else "1",
                    "HANDOFF_FIXTURE_AUTONOMOUS": "1"
                    if tag == new and service == "pib-runtime"
                    else "0",
                    "HANDOFF_FIXTURE_BAD_HEALTH": "1"
                    if scenario == "rollback" and tag == new
                    else "0",
                }
                log = (root / (service + ".log")).open("a")
                process = subprocess.Popen(
                    [
                        str(Path(sys.executable).resolve()),
                        str(public_script),
                        "worker",
                        str(public_source),
                    ],
                    env=env,
                    preexec_fn=as_app,
                    stdout=log,
                    stderr=log,
                )
                processes[service] = (process, tag, env)
                deadline = time.monotonic() + 30
                while True:
                    assert process.poll() is None, (root / (service + ".log")).read_text()
                    try:
                        request(int(env["HANDOFF_FIXTURE_PORT"]), "/healthz")
                        break
                    except (OSError, http.client.HTTPException):
                        assert time.monotonic() < deadline, (
                            service
                            + " startup deadline: "
                            + (root / (service + ".log")).read_text()
                        )
                        time.sleep(0.05)

            def compose(self, *args, env):
                if args[:1] == ("ps",):
                    return args[-1]
                assert args[:6] == ("up", "-d", "--no-deps", "--wait", "--wait-timeout", "120")
                for service in args[6:]:
                    self.launch(service, env["PIB_DEV_IMAGE_TAG"])
                return ""

            def execute(self, command):
                assert command[0] == "docker"
                if command[1] == "inspect":
                    service = command[2]
                    process, tag, env = processes[service]
                    code = process.poll()
                    return json.dumps(
                        [
                            {
                                "Image": release(tag)["images"]["runtime"],
                                "Config": {
                                    "User": "10001:10001",
                                    "Env": ["PIB_POSTGRES_DSN=" + app_dsn],
                                },
                                "State": {
                                    "Running": code is None,
                                    "OOMKilled": False,
                                    "ExitCode": 0
                                    if code is None
                                    else (128 - code if code < 0 else code),
                                    "Health": {"Status": "healthy"},
                                },
                            }
                        ]
                    )
                if command[1] == "update":
                    return ""
                if command[1] == "kill":
                    assert command[2:4] == ["--signal", "SIGTERM"]
                    processes[command[4]][0].send_signal(signal.SIGTERM)
                    return ""
                if command[1] == "exec":
                    process, tag, env = processes[command[2]]
                    assert process.poll() is None
                    result = subprocess.run(
                        [sys.executable, "-c", command[-1]],
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    if result.returncode:
                        raise ValueError("Synthetic process probe failed")
                    return result.stdout
                raise AssertionError(command)

        operator = Operator()
        module.sessions = lambda _: Session(admin_dsn)
        module.verify_sources = lambda _: "d" * 64
        module.verify_edge = lambda *_: None  # No Caddy image in synthetic process fixture.

        def stable_database(_):
            with Session(admin_dsn) as observer:
                return {
                    "database": observer.query("SELECT to_json(pg_postmaster_start_time()::text)")
                }

        module.stable_services = stable_database
        args = SimpleNamespace(
            root=root,
            command="prepare-populated",
            previous_tag=old,
            tag=new,
            filesystem_uuid="test-only",
            installation="test-only",
            drain_seconds=3,
            workload=True,
            private_auth=True,
            live=True,
            public=True,
            acceptance_ref=None,
        )
        env = {"PIB_DEV_IMAGE_TAG": new}
        try:
            for service in ("pib-runtime", "consumer-edge", "operator-edge"):
                operator.launch(service, old)
            if scenario == "rollback":
                try:
                    module.run(operator, args, env)
                except ValueError:
                    pass
                else:
                    raise AssertionError("candidate health failure must block prepare acceptance")
                assert not (root / "calls/provider-marker").exists()
                args.command = "rollback-populated"
                module.run(operator, args, env)
            else:
                module.run(operator, args, env)
            value = json.loads((root / "populated-handoff.json").read_text())
            assert value["phase"] == (
                "PREVIOUS_ACCEPTED_READ_ONLY"
                if scenario == "rollback"
                else "CANDIDATE_ACCEPTED_READ_ONLY"
            )
            assert ledger.read_bytes() == before_ledger
            assert not (root / "calls/provider-marker").exists()
            assert request(8000, "/admit", "POST") == 503
            assert not (root / "calls/http-marker").exists()
            for port in (18443, 18080):
                try:
                    request(port, "/admit", "POST")
                except OSError:
                    pass
                else:
                    raise AssertionError("edge admission must remain closed")
            with Session(admin_dsn) as observer, Session(admin_dsn) as control:
                assert module.DatabaseFence(observer, control).snapshot() == value["database"]
            args.command, args.acceptance_ref = "accept-populated", "synthetic-owner-acceptance"
            module.run(operator, args, env)
            assert not (root / "populated-handoff.json").exists()
            accepted = old if scenario == "rollback" else new
            assert json.loads((root / "release.json").read_text())["source_tag"] == accepted
            assert (
                json.loads(ledger.read_text())["calls"][0] == json.loads(before_ledger)["calls"][0]
            )
            assert request(18443, "/admit", "POST") == 202
            assert request(18080, "/admit", "POST") == 202
            with psycopg.connect(admin_dsn) as connection:
                assert connection.execute(
                    "SELECT reserved_usd::text,actual_usd FROM pii.research_budget_operations"
                ).fetchone() == ("0.255726", None)
                assert connection.execute("SELECT status FROM pii.runs").fetchone() == ("FAILED",)
            print("coordinator-real-process-" + scenario + "-pass")
        except BaseException as error:
            if error.__context__ is not None:
                traceback.print_exception(error.__context__)
            for log_path in root.glob("*.log"):
                print(log_path.name + ": " + log_path.read_text()[-2000:], file=sys.stderr)
            raise
        finally:
            for process, _, _ in processes.values():
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        worker()
    else:
        main()
