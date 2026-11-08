"""Bounded populated DEV handoff; no schema, ledger or runtime-admission changes.

Invoked by cloudctl under its mount/installation lock. A committed, DB-specific
pii_app read-only default survives operator loss. Existing connections are fenced
and discarded only after durable execution claims prove quiescent. Never SIGKILL.
"""

import hashlib
import json
import os
import queue
import re
import stat
import subprocess
import threading
import time
from contextlib import ExitStack
from pathlib import Path
from typing import Any, cast

from handoff_assessment import amount, validate_obligations

RELEASES = Path("/opt/pib-dev/releases")


def quote(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


class SqlSession:
    """Local psql channel. No DSN/password in argv, output or receipt."""

    def __init__(self, command: list[str], timeout: float = 30):
        self.timeout = timeout
        self.process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
        self.lines: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def query(self, sql: str) -> Any:
        marker = os.urandom(16).hex()
        assert self.process.stdin is not None
        try:
            self.process.stdin.write(sql.rstrip(";\n ") + ";\nSELECT '" + marker + "';\n")
            self.process.stdin.flush()
            values: list[Any] = []
            deadline = time.monotonic() + self.timeout
            while True:
                line = self.lines.get(timeout=max(0.001, deadline - time.monotonic()))
                if line is None:
                    raise ValueError(
                        "Database operator channel closed; fence state must be checked"
                    )
                text = line.strip()
                if text == marker:
                    return values[0] if len(values) == 1 else values
                if text:
                    values.append(json.loads(text))
        except (queue.Empty, BrokenPipeError, OSError, json.JSONDecodeError):
            raise ValueError(
                "Database operator channel failed; preserve the durable fence"
            ) from None

    def close(self) -> None:
        if self.process.stdin:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()  # psql transport only, NEVER an application process.
            self.process.wait(timeout=5)

    def __enter__(self) -> "SqlSession":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class DatabaseFence:
    def __init__(self, session: SqlSession, control_session: SqlSession):
        self.session, self.control = session, control_session

    def role_setting(self) -> str | None:
        return cast(
            str | None,
            self.control.query("""SELECT coalesce(to_json((SELECT split_part(v,'=',2)
            FROM pg_db_role_setting s,unnest(s.setconfig) v
            WHERE s.setrole=(SELECT oid FROM pg_roles WHERE rolname='pii_app')
            AND s.setdatabase=(SELECT oid FROM pg_database WHERE datname=current_database())
            AND v LIKE 'default_transaction_read_only=%')),'null'::json)"""),
        )

    def freeze(self) -> list[str]:
        self.session.query("BEGIN; SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='30s'")
        tables: list[str] = (
            self.session.query("""SELECT coalesce(json_agg(relname ORDER BY relname),'[]')
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='pii' AND c.relkind IN ('r','p')""")
        )
        if not tables:
            raise ValueError("Existing application schema required")
        self.session.query(
            "LOCK TABLE " + ",".join("pii." + quote(t) for t in tables) + " IN SHARE MODE"
        )
        return tables

    def install(self) -> None:
        # Caller has written the prior role setting to the durable journal first.
        valid = self.control.query("""SELECT to_json(count(*)=1) FROM pg_roles
            WHERE rolname='pii_app' AND NOT rolsuper AND NOT rolcreaterole AND NOT rolcreatedb
            AND NOT rolreplication AND NOT rolbypassrls""")
        if not valid:
            raise ValueError("Expected bounded application role")
        self.control.query(
            "ALTER ROLE pii_app IN DATABASE pii_dev SET default_transaction_read_only=on"
        )
        # Under SHARE locks and zero durable claims, interrupt only DB sessions:
        # no provider attempt or application worker is killed. Reconnects are RO.
        prior = self.control.query("""SELECT coalesce(json_agg(pid),'[]') FROM pg_stat_activity
            WHERE datname='pii_dev' AND usename='pii_app'""")
        if prior:
            ids = ",".join(str(int(pid)) for pid in prior)
            self.control.query(
                "SELECT json_agg(pg_terminate_backend(pid)) FROM pg_stat_activity "
                + "WHERE pid IN ("
                + ids
                + ")"
            )
            remaining = self.control.query(
                "SELECT to_json(count(*)) FROM pg_stat_activity WHERE pid IN (" + ids + ")"
            )
            if remaining:
                raise ValueError("Old writable database sessions remain; fence not yet active")
        if self.role_setting() != "on":
            raise ValueError("Persistent admission fence was not installed")

    def restore(self, original: str | None) -> None:
        if original is None:
            clause = "RESET default_transaction_read_only"
        elif original in {"on", "off"}:
            clause = "SET default_transaction_read_only=" + original
        else:
            raise ValueError("Unsupported original read-only setting; no change")
        self.control.query("ALTER ROLE pii_app IN DATABASE pii_dev " + clause)
        if self.role_setting() != original:
            raise ValueError("Original role setting was not restored")

    def release(self) -> None:
        self.session.query("COMMIT")

    def work_counts(self) -> dict[str, int]:
        result: dict[str, int] = self.session.query("""SELECT json_build_object(
          'runs',(SELECT count(*) FROM pii.runs WHERE status NOT IN
            ('COMPLETED','FAILED','CANCELLED')),
          'operations',(SELECT count(*) FROM pii.operations WHERE record->>'status' NOT IN
            ('SUCCEEDED','FAILED') OR record->>'status' IS NULL),
          'outbox',(SELECT count(*) FROM pii.outbox WHERE NOT delivered),
          'interactions',(SELECT count(*) FROM pii.interactions WHERE status='OPEN'),
          'presentations',(SELECT count(*) FROM pii.intent_presentations WHERE body IS NULL),
          'schedules',(SELECT count(*) FROM pii.fulfilment_schedules WHERE
            body->>'status'='ACTIVE'),
          'occurrences',(SELECT count(*) FROM pii.fulfilment_occurrences WHERE status IN
            ('QUEUED','DISPATCHING','RUNNING')),
          'conversations',(SELECT count(*) FROM pii.conversation_executions WHERE state IN
            ('ADMITTED','RUNNING','WAITING_FOR_USER')),
          'learning',(SELECT count(*) FROM pii.conversation_learning_dispatches WHERE
            outcome='RESERVED'),
          'feedback',(SELECT count(*) FROM (SELECT owner_scope,request FROM
            pii.feedback_dispatches UNION ALL SELECT owner_scope,request FROM
            pii.feedback_effect_dispatches) d LEFT JOIN pii.runs r ON
            r.owner_scope=d.owner_scope AND r.run_id=d.request->>'agent_run_id' WHERE r.run_id
            IS NULL OR r.status NOT IN ('COMPLETED','FAILED','CANCELLED')),
          'advisory',(SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND
            database=(SELECT oid FROM pg_database WHERE datname=current_database())),
          'prepared',(SELECT count(*) FROM pg_prepared_xacts WHERE database=current_database()))""")
        return result

    def snapshot(self) -> dict[str, Any]:
        tables = self.session.query("""SELECT json_agg(relname ORDER BY relname)
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='pii' AND c.relkind IN ('r','p')""")
        result = {}
        for table in tables:
            result[table] = self.session.query(
                """SELECT json_build_object('rows',count(*),
                'sha256',encode(sha256(convert_to(coalesce(jsonb_agg(to_jsonb(t)
                ORDER BY to_jsonb(t)::text),'[]'::jsonb)::text,'UTF8')),'hex')) FROM pii."""
                + quote(table)
                + " t"
            )
        # No nextval call: observe sequence counters without advancing them.
        sequences = self.session.query("""SELECT coalesce(json_agg(sequencename ORDER BY
          sequencename),'[]')
            FROM pg_sequences WHERE schemaname='pii'""")
        return {
            "tables": result,
            "sequences": {
                name: self.session.query(
                    "SELECT json_build_array(last_value,is_called) FROM pii." + quote(name)
                )
                for name in sequences
            },
        }


class FileFence:
    """Existing local model dispatch lock + crash-persistent reservation-save fence."""

    def __init__(self, root: Path):
        self.directory = root / "acceptance"
        self.path = self.directory / "model-ledger.dispatch.lock"
        self.fd: int | None = None

    def metadata(self) -> dict[str, int]:
        directory = self.directory.lstat()
        lock = self.path.lstat()
        if (
            not stat.S_ISDIR(directory.st_mode)
            or not stat.S_ISREG(lock.st_mode)
            or not lock.st_size
        ):
            raise ValueError("Existing protected nonempty dispatch lock required")
        if directory.st_uid != 10001 or lock.st_uid != 10001:
            raise ValueError("Expected unprivileged application ownership")
        return {
            "mode": stat.S_IMODE(directory.st_mode),
            "uid": directory.st_uid,
            "gid": directory.st_gid,
            "lock_dev": lock.st_dev,
            "lock_ino": lock.st_ino,
        }

    def acquire(self, timeout: float = 120) -> None:
        import fcntl

        expected = self.metadata()
        self.fd = os.open(self.path, os.O_RDWR | os.O_NOFOLLOW)
        opened = os.fstat(self.fd)
        if (opened.st_dev, opened.st_ino) != (expected["lock_dev"], expected["lock_ino"]):
            self.close()
            raise ValueError("Dispatch lock changed while acquiring fence")
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    self.close()
                    raise ValueError(
                        "Local model call still active; do not interrupt or release it"
                    ) from None
                time.sleep(0.1)

    def install(self, original: dict[str, int]) -> None:
        if self.fd is None or self.metadata() != original:
            raise ValueError("Retained dispatch lock/permissions changed")
        os.chmod(self.directory, original["mode"] & ~0o222)
        self._sync()
        self.verify(original)

    def verify(self, original: dict[str, int]) -> None:
        expected = {**original, "mode": original["mode"] & ~0o222}
        if self.metadata() != expected:
            raise ValueError("Persistent local model fence missing")

    def restore(self, original: dict[str, int]) -> None:
        self.verify(original)
        os.chmod(self.directory, original["mode"])
        self._sync()
        if self.metadata() != original:
            raise ValueError("Original local model directory mode not restored")

    def _sync(self) -> None:
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def check_quiescent(counts: dict[str, int]) -> None:
    required = {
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
    }
    if set(counts) != required or any(type(v) is not int or v != 0 for v in counts.values()):
        raise ValueError(
            "Active/pending work prevents handoff; preserve the old running application"
        )


def verify_sources(args: Any) -> str:
    """Verify pinned complete archives and unchanged financial/recovery code."""
    if not args.source_manifest or not re.fullmatch(
        r"[a-f0-9]{64}", args.source_manifest_sha256 or ""
    ):
        raise ValueError("Pinned source archive inventory required")
    raw = args.source_manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.source_manifest_sha256:
        raise ValueError("Source inventory digest mismatch")
    manifests = json.loads(raw)
    for tag in (args.previous_tag, args.tag):
        if not re.fullmatch(r"[a-f0-9]{40}", tag or ""):
            raise ValueError("Exact source SHA required")
        source = RELEASES / tag
        actual = {}
        if source.is_symlink() or not source.is_dir():
            raise ValueError("Retained source archive required")
        for path in sorted(source.rglob("*")):
            if path.is_symlink():
                raise ValueError("Source archive symlink refused")
            if path.is_file():
                if "__pycache__" in path.relative_to(source).parts and path.suffix == ".pyc":
                    # These archives are inventory inputs, never imported by
                    # the operator or mounted into either application image.
                    continue
                actual[path.relative_to(source).as_posix()] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
        if actual != manifests[tag]:
            raise ValueError("Source archive differs from pinned reviewed inventory")
    old, new = manifests[args.previous_tag], manifests[args.tag]
    allowed = {
        "src/pib/adapters/postgres/execution_trace.py",
        "src/pib/api/product_api.py",
        "web/src/ExecutionTraceAdmin.tsx",
        "web/src/trace-model.ts",
    }
    changed = {p for p in set(old) | set(new) if old.get(p) != new.get(p)}
    production = {
        p
        for p in changed
        if p.startswith(("src/", "web/src/", "consumer/src/", "migrations/"))
        or p in {"Dockerfile", "requirements-runtime.lock", "pyproject.toml"}
    }
    if production - allowed:
        raise ValueError("Application change exceeds the reviewed Explorer-only handoff")
    return str(args.source_manifest_sha256)


def durable(path: Path, value: Any) -> None:
    if path.is_symlink():
        raise ValueError("Unsafe operator receipt")
    pending = path.with_suffix(".pending")
    fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if pending.exists():
            pending.unlink()


def archive_receipt(root: Path, path: Path, tag: str, phase: str) -> None:
    history = root / "release-history"
    if history.is_symlink():
        raise ValueError("Unsafe release history directory")
    history.mkdir(mode=0o700, exist_ok=True)
    target = history / ("populated-" + tag + "-" + phase + "-" + os.urandom(8).hex() + ".json")
    os.link(path, target)  # Exclusive, never overwrite retained audit evidence.
    for directory in (history,):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    path.unlink()
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def files_witness(root: Path) -> dict[str, str]:
    ledger = json.loads((root / "acceptance/model-ledger.json").read_text())
    calls = ledger.get("calls")
    if not isinstance(calls, list) or any(
        call.get("status") != "COMPLETED"
        or type(call.get("input_tokens")) is not int
        or type(call.get("output_tokens")) is not int
        for call in calls
    ):
        raise ValueError("Unsettled file-ledger attempt prevents handoff")
    for call in calls:
        amount(call.get("charged_usd"))
        if call["input_tokens"] < 0 or call["output_tokens"] < 0:
            raise ValueError("Invalid local file-ledger usage")
    values = {}
    for name in (
        "provider-key",
        "provider-credentials",
        "knowledge-authority",
        "acceptance",
        "research",
    ):
        directory = root / name
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("Missing protected retained directory")
        for path in sorted(directory.rglob("*")):
            if path.is_symlink() or not (path.is_dir() or stat.S_ISREG(path.lstat().st_mode)):
                raise ValueError("Unsafe protected retained state")
            if path.is_file():
                info = path.lstat()
                values[str(path.relative_to(root))] = hashlib.sha256(
                    json.dumps(
                        {
                            "bytes": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "mode": stat.S_IMODE(info.st_mode),
                            "uid": info.st_uid,
                            "gid": info.st_gid,
                        },
                        sort_keys=True,
                    ).encode()
                ).hexdigest()
    path = root / "deployment.env"
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing protected deployment settings")
    values["deployment.env"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return values


def graceful(operator: Any, service: str, env: dict[str, str], timeout: float = 120) -> None:
    ids = operator.compose("ps", "-aq", service, env=env).split()
    if len(ids) != 1:
        raise ValueError("Expected exactly one retained service")
    item = json.loads(operator.execute(["docker", "inspect", ids[0]]))[0]
    if not item["State"]["Running"]:
        return
    operator.execute(["docker", "update", "--restart=no", ids[0]])
    operator.execute(["docker", "kill", "--signal", "SIGTERM", ids[0]])
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = json.loads(operator.execute(["docker", "inspect", ids[0]]))[0]["State"]
        if not state["Running"]:
            if state["OOMKilled"] or state["ExitCode"] not in (0, 143):
                raise ValueError("Service did not drain cleanly; fence retained")
            return
        time.sleep(0.25)
    raise ValueError("Graceful drain timed out; NEVER force-kill; fence retained")


def stable_services(operator: Any) -> dict[str, Any]:
    ids = operator.execute(
        ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
    ).split()
    values = json.loads(operator.execute(["docker", "inspect", *ids]))
    required = {"postgres", "pii-runtime-dapr", "dapr-placement", "dapr-scheduler"}
    selected = [
        x for x in values if x["Config"]["Labels"]["com.docker.compose.service"] in required
    ]
    if {x["Config"]["Labels"]["com.docker.compose.service"] for x in selected} != required or any(
        not x["State"]["Running"] or x["State"].get("Health", {}).get("Status") != "healthy"
        for x in selected
    ):
        raise ValueError("Complete healthy stateful service inventory required")
    return {
        x["Config"]["Labels"]["com.docker.compose.service"]: {
            "id": x["Id"],
            "image": x["Image"],
            "started": x["State"]["StartedAt"],
        }
        for x in values
        if x["Config"]["Labels"]["com.docker.compose.service"]
        in {"postgres", "pii-runtime-dapr", "dapr-placement", "dapr-scheduler"}
    }


def verify_inventory(operator: Any, release: dict[str, Any], args: Any) -> None:
    flags = dict(
        workload=args.workload, private_auth=args.private_auth, live=args.live, public=args.public
    )
    actual = operator.release_identity(release["source_tag"], args.filesystem_uuid, **flags)
    actual["live_authority_sha256"] = operator.live_authority_digest(
        args.root, release["source_tag"]
    )
    if actual != release:
        raise ValueError("Retained image/configuration/authority inventory changed")


def verify_edge(operator: Any, release: dict[str, Any]) -> None:
    image = release["images"]["admin-edge"]
    operator.execute(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--cap-add",
            "NET_BIND_SERVICE",
            "--security-opt",
            "no-new-privileges",
            "--entrypoint",
            "caddy",
            image,
            "validate",
            "--config",
            "/etc/caddy/Caddyfile",
            "--adapter",
            "caddyfile",
        ]
    )
    operator.execute(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--entrypoint",
            "sh",
            image,
            "-c",
            "test -s /srv/admin/index.html",
        ]
    )


def verify_candidate(
    operator: Any, tag: str, env: dict[str, str], expected_image: str, read_only: bool
) -> None:
    identity = operator.compose("ps", "-q", "pib-runtime", env=env).strip()
    value = json.loads(operator.execute(["docker", "inspect", identity]))[0]
    if (
        value["Image"] != expected_image
        or value["State"].get("Health", {}).get("Status") != "healthy"
    ):
        raise ValueError("Candidate identity/health failed")
    if value["Config"].get("User") not in ("10001", "10001:10001"):
        raise ValueError("Unprivileged application user required for local model fence")
    settings = dict(item.split("=", 1) for item in value["Config"]["Env"])
    if settings.get("PGOPTIONS") or any(
        v not in ("", "0") for k, v in settings.items() if k.startswith("PIB_POSTGRES_POOL_")
    ):
        raise ValueError("Database read-only overrides or pooled sessions outside reviewed handoff")
    probe = """import http.client,json,os,psycopg
def status(path):
 c=http.client.HTTPConnection('127.0.0.1',8000,timeout=5)
 c.request('GET',path);r=c.getresponse();r.read();return r.status
assert status('/healthz')==200
assert status('/api/v1/admin/providers') in (401,403)
assert status('/v0.1/runs/synthetic-unauthenticated') in (401,403)
with psycopg.connect(os.environ['PIB_POSTGRES_DSN']) as c:
 assert c.execute('SHOW transaction_read_only').fetchone()[0]==EXPECTED_MODE
print('accepted')""".replace("EXPECTED_MODE", repr("on" if read_only else "off"))
    if operator.execute(["docker", "exec", identity, "python", "-c", probe]).strip() != "accepted":
        raise ValueError("Candidate authorization closure failed")


def start(operator: Any, env: dict[str, str], *services: str) -> None:
    operator.compose("up", "-d", "--no-deps", "--wait", "--wait-timeout", "120", *services, env=env)
    for service in services:
        identity = operator.compose("ps", "-q", service, env=env).strip()
        operator.execute(["docker", "update", "--restart=unless-stopped", identity])


def terminal_obligations(session: SqlSession) -> None:
    # Share the strict offline validator; no duplicated settlement semantics.
    records = session.query("""SELECT coalesce(jsonb_agg(jsonb_build_object(
      'run_id',o.run_id,'operation_ref',o.operation_ref,
      'record_run_id',o.record->>'agent_run_id',
      'status',o.record->>'status','kind',o.record->>'kind',
      'run_status',CASE WHEN r.record->'snapshot'->>'status'=r.status
        AND r.record->'snapshot'->>'agent_run_id'=r.run_id THEN r.status END,
      'financial_outcome',o.record->'attribution'->>'financial_outcome',
      'receipt_operation_ref',o.record->'error'->'model_execution'->>'operation_ref',
      'phase',o.record->'error'->'model_execution'->>'phase',
      'request_fingerprint',o.record->>'request_fingerprint','stored_fingerprint',o.fingerprint,
      'reserved_usd',o.record->'attribution'->>'cost_reservation',
      'reserved_tokens',o.record->'attribution'->'token_reservation',
      'run_reserved_usd',r.record->'snapshot'->'usage'->>'reserved_cost_usd',
      'run_reserved_tokens',r.record->'snapshot'->'usage'->'reserved_tokens',
      'research_linked',b.matches=1,'research_match_count',b.matches,
      'research_actual_usd',b.actual,'research_reserved_usd',b.reserved,
      'research_fingerprint',b.fingerprint)),'[]'::jsonb)
    FROM pii.operations o LEFT JOIN pii.runs r ON r.run_id=o.run_id
    LEFT JOIN LATERAL (SELECT count(*) AS matches,min(x.actual_usd)::text AS actual,
      min(x.reserved_usd)::text AS reserved,min(x.fingerprint) AS fingerprint
      FROM pii.research_runs rr JOIN pii.research_budget_operations x
        ON x.owner_scope=rr.owner_scope AND x.run_ref=rr.run_ref
      WHERE rr.runtime_run_ref=o.run_id AND rr.owner_scope=r.owner_scope
        AND x.operation_ref=o.operation_ref) b ON true
    WHERE o.record->'attribution'->>'financial_outcome'='UNRESOLVED'""")
    blockers, _ = validate_obligations(records)
    if blockers:
        raise ValueError("Unmatched terminal financial obligation; no handoff")


def sessions(operator: Any) -> SqlSession:
    return SqlSession(
        [
            "docker",
            "--host",
            "unix:///var/run/docker.sock",
            "exec",
            "-i",
            "pib-dev-postgres-1",
            "psql",
            "-X",
            "-q",
            "-A",
            "-t",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "pii_migrator",
            "-d",
            "pii_dev",
        ]
    )


def compatible(previous: dict[str, Any], target: dict[str, Any]) -> None:
    # Narrow app-only handoff: no migrations, base service or ingress changes.
    left = {k: v for k, v in previous.items() if k not in {"source_tag", "images"}}
    right = {k: v for k, v in target.items() if k not in {"source_tag", "images"}}
    if left != right:
        raise ValueError("Populated handoff requires identical schema/configuration/authority")
    for name in ("consumer-edge", "dapr-placement", "dapr-scheduler", "dapr-sidecar"):
        if previous["images"][name] != target["images"][name]:
            raise ValueError("Unchanged Consumer/Dapr image inventory required")


def run(operator: Any, args: Any, env: dict[str, str]) -> None:
    """Prepare/accept/rollback stages share cloudctl's retained-installation lock."""
    root = args.root
    path = root / "populated-handoff.json"
    flags = dict(
        workload=args.workload, private_auth=args.private_auth, live=args.live, public=args.public
    )
    operator.preflight(root, args.installation)
    operator.verify_metadata_policy(workload=args.workload)
    operator.verify_workload_model(env)
    if not all(flags.values()):
        raise ValueError("Populated handoff supports the retained authenticated live DEV mode only")
    with ExitStack() as stack:
        lock = stack.enter_context(sessions(operator))
        control = stack.enter_context(sessions(operator))
        fence = DatabaseFence(lock, control)
        file_fence = FileFence(root)
        stack.callback(file_fence.close)
        if args.command == "prepare-populated":
            if path.exists() or not args.previous_tag or args.previous_tag == args.tag:
                raise ValueError("Exact previous release and no pending handoff required")
            operator.verify_release(root, args.previous_tag, args.filesystem_uuid, **flags)
            previous = json.loads((root / "release.json").read_text())
            if previous["source_tag"] != args.previous_tag:
                raise ValueError("Previous release mismatch")
            target = operator.release_identity(args.tag, args.filesystem_uuid, **flags)
            target["live_authority_sha256"] = operator.live_authority_digest(root, args.tag)
            compatible(previous, target)
            source_digest = verify_sources(args)
            verify_inventory(operator, previous, args)
            verify_inventory(operator, target, args)
            verify_edge(operator, target)
            verify_candidate(operator, args.previous_tag, env, previous["images"]["runtime"], False)
            original = fence.role_setting()
            if original not in (None, "off"):
                raise ValueError("Application is already fenced; recover the existing handoff")
            receipt = {
                "version": 1,
                "phase": "PREPARING",
                "previous": previous,
                "target": target,
                "original_role_setting": original,
                "stable": stable_services(operator),
                "source_manifest_sha256": source_digest,
                "original_file_mode": file_fence.metadata(),
            }
            durable(path, receipt)
            for edge in ("consumer-edge", "operator-edge"):
                graceful(operator, edge, env)
            # Existing admitted work may complete; never force or settle it. If
            # a lock/claim races, fail closed with old backend alive, edges closed.
            deadline = time.monotonic() + args.drain_seconds
            while True:
                try:
                    fence.freeze()
                    check_quiescent(fence.work_counts())
                    terminal_obligations(lock)
                    file_fence.acquire(timeout=min(2, args.drain_seconds))
                    check_quiescent(fence.work_counts())
                    files_witness(root)  # Dispatch lock held: no charged call is in flight.
                    break
                except ValueError:
                    file_fence.close()
                    lock.close()
                    if time.monotonic() >= deadline:
                        raise ValueError(
                            "Drain/freeze incomplete; old backend retained, edges closed"
                        ) from None
                    lock = stack.enter_context(sessions(operator))
                    fence.session = lock
                    time.sleep(1)
            receipt["database"] = fence.snapshot()
            receipt["files"] = files_witness(root)
            durable(path, receipt)  # Witness is durable BEFORE installing persistent fence.
            file_fence.install(receipt["original_file_mode"])
            fence.install()  # Persist before old sessions can reconnect / lock loss.
            receipt["phase"] = "FENCED"
            durable(path, receipt)
            fence.release()
            file_fence.close()
            graceful(operator, "pib-runtime", env, timeout=args.drain_seconds)
            check_quiescent(fence.work_counts())
            terminal_obligations(lock)
            if fence.snapshot() != receipt["database"] or files_witness(root) != receipt["files"]:
                raise ValueError("Drain changed protected witnesses; fence retained")
            receipt["phase"] = "DRAINED"
            durable(path, receipt)
            verify_inventory(operator, target, args)
            start(operator, env, "pib-runtime")
            verify_candidate(operator, args.tag, env, target["images"]["runtime"], True)
            file_fence.verify(receipt["original_file_mode"])
            if (
                fence.role_setting() != "on"
                or fence.snapshot() != receipt["database"]
                or files_witness(root) != receipt["files"]
            ):
                raise ValueError("Frozen acceptance witness mismatch; fence retained")
            if stable_services(operator) != receipt["stable"]:
                raise ValueError("Stateful service identity changed; fence retained")
            receipt["phase"] = "CANDIDATE_ACCEPTED_READ_ONLY"
            durable(path, receipt)
            print("Candidate verified behind durable fence. Explicit accept-populated required.")
            return
        if not path.is_file() or path.is_symlink():
            raise ValueError("Retained handoff receipt required")
        receipt = json.loads(path.read_text())
        if receipt["target"]["source_tag"] != args.tag:
            raise ValueError("Handoff target mismatch")
        if verify_sources(args) != receipt["source_manifest_sha256"]:
            raise ValueError("Source inventory changed during handoff")
        if args.command == "rollback-populated":
            if (
                receipt["phase"] == "PREPARING"
                and fence.role_setting() == receipt["original_role_setting"]
                and file_fence.metadata() == receipt["original_file_mode"]
            ):
                # No persistent fence was installed. No application replacement
                # occurred; retain its admitted work and restore only old ingress.
                oldenv = {**env, "PIB_DEV_IMAGE_TAG": receipt["previous"]["source_tag"]}
                verify_inventory(operator, receipt["previous"], args)
                verify_candidate(
                    operator,
                    receipt["previous"]["source_tag"],
                    oldenv,
                    receipt["previous"]["images"]["runtime"],
                    False,
                )
                start(operator, oldenv, "operator-edge", "consumer-edge")
                receipt["phase"] = "ABORTED_BEFORE_FENCE"
                durable(path, receipt)
                archive_receipt(root, path, args.tag, receipt["phase"])
                print("Preparation aborted; previous application/ingress retained.")
                return
            # Never remove the durable fence while an unaccepted app is running.
            for edge in ("consumer-edge", "operator-edge"):
                graceful(operator, edge, env)
            if fence.role_setting() not in ("on", receipt["original_role_setting"]):
                raise ValueError("Durable fence missing; manual preservation recovery required")
            fence.freeze()
            check_quiescent(fence.work_counts())
            terminal_obligations(lock)
            file_fence.acquire(timeout=args.drain_seconds)
            if file_fence.metadata() == receipt["original_file_mode"]:
                file_fence.install(receipt["original_file_mode"])
            file_fence.verify(receipt["original_file_mode"])
            fence.install()
            fence.release()  # Also remove any pre-fence writable sessions.
            file_fence.close()
            graceful(operator, "pib-runtime", env, timeout=args.drain_seconds)
            if (
                "database" not in receipt
                or fence.snapshot() != receipt["database"]
                or files_witness(root) != receipt["files"]
            ):
                raise ValueError("Rollback witness mismatch; no state rewrite permitted")
            oldenv = {**env, "PIB_DEV_IMAGE_TAG": receipt["previous"]["source_tag"]}
            verify_inventory(operator, receipt["previous"], args)
            start(operator, oldenv, "pib-runtime")
            verify_candidate(
                operator,
                receipt["previous"]["source_tag"],
                oldenv,
                receipt["previous"]["images"]["runtime"],
                True,
            )
            if fence.snapshot() != receipt["database"] or files_witness(root) != receipt["files"]:
                raise ValueError("Rollback startup changed protected state; fence retained")
            if stable_services(operator) != receipt["stable"]:
                raise ValueError("Stateful services changed during rollback")
            receipt["phase"] = "PREVIOUS_ACCEPTED_READ_ONLY"
            durable(path, receipt)
            print(
                "Previous application restored read-only; explicit acceptance required to reopen."
            )
            return
        if args.command != "accept-populated" or not args.acceptance_ref:
            raise ValueError("Explicit acceptance reference required")
        if receipt["phase"] not in ("CANDIDATE_ACCEPTED_READ_ONLY", "PREVIOUS_ACCEPTED_READ_ONLY"):
            raise ValueError("Only a verified read-only application can be accepted")
        selected = (
            receipt["target"]
            if receipt["phase"] == "CANDIDATE_ACCEPTED_READ_ONLY"
            else receipt["previous"]
        )
        selectedenv = {**env, "PIB_DEV_IMAGE_TAG": selected["source_tag"]}
        if fence.role_setting() != "on":
            raise ValueError("Durable fence missing")
        file_fence.verify(receipt["original_file_mode"])
        verify_inventory(operator, selected, args)
        verify_edge(operator, selected)
        verify_candidate(
            operator, selected["source_tag"], selectedenv, selected["images"]["runtime"], True
        )
        check_quiescent(fence.work_counts())
        terminal_obligations(lock)
        if (
            fence.snapshot() != receipt["database"]
            or files_witness(root) != receipt["files"]
            or stable_services(operator) != receipt["stable"]
        ):
            raise ValueError("Acceptance witness mismatch")
        graceful(operator, "pib-runtime", selectedenv, timeout=args.drain_seconds)
        # The acceptance decision is durable before reopening autonomous dispatch.
        receipt.update(
            phase="COMMITTING", accepted=selected["source_tag"], acceptance_ref=args.acceptance_ref
        )
        durable(path, receipt)
        file_fence.restore(receipt["original_file_mode"])
        fence.restore(receipt["original_role_setting"])
        try:
            start(operator, selectedenv, "pib-runtime")
            verify_candidate(
                operator, selected["source_tag"], selectedenv, selected["images"]["runtime"], False
            )
            # Existing Consumer is unchanged; Admin is the only edge image changed.
            durable(root / "release.json", selected)
            operator.verify_release(root, selected["source_tag"], args.filesystem_uuid, **flags)
            start(operator, selectedenv, "operator-edge", "consumer-edge")
            receipt["phase"] = "COMPLETE"
            durable(path, receipt)
            archive_receipt(root, path, args.tag, receipt["phase"])
            print("Accepted application healthy; admissions reopened; financial history retained.")
        except BaseException:
            # Re-fence fresh connections immediately. Do not roll financial state
            # back or force-stop work that could have started after acceptance.
            control.query(
                "ALTER ROLE pii_app IN DATABASE pii_dev SET default_transaction_read_only=on"
            )
            # Existing accepted work might have begun. Do not call this fully
            # frozen or terminate its sessions until durable claims prove idle.
            receipt["phase"] = "ACCEPTED_FAILURE_NEEDS_DRAIN"
            durable(path, receipt)
            for edge in ("consumer-edge", "operator-edge"):
                graceful(operator, edge, selectedenv)
            try:
                fence.freeze()
                check_quiescent(fence.work_counts())
                file_fence.acquire(timeout=args.drain_seconds)
                files_witness(root)
                if file_fence.metadata() == receipt["original_file_mode"]:
                    file_fence.install(receipt["original_file_mode"])
                fence.install()
                fence.release()
                file_fence.close()
                receipt["phase"] = "COMMIT_FAILED_FENCED"
                durable(path, receipt)
            except ValueError:
                # No force, refund, historical restore or false frozen-state claim.
                pass
            raise ValueError(
                "Accepted startup failed; fence retained, inspect admitted work before rollback"
            ) from None
