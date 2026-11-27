"""Synthetic HTTP/durable boundary for the independently owned local TEST stack."""

from __future__ import annotations

import asyncio
import importlib.metadata
import json
import mimetypes
import os
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from scripts.local_test_stack import validate_manifest
from scripts.test_stack_diagnostics import event
from scripts.test_stack_files import atomic_write


def configuration():
    manifest = json.loads(Path("/test/manifest.json").read_text())
    validate_manifest(manifest)
    for name in os.environ:
        if name.startswith(("AWS_", "OPENAI_", "EXA_", "PIB_")):
            raise ValueError("Live or legacy configuration is forbidden in TEST")
    if os.environ.get("PII_TEST_RUN") != manifest["run"]:
        raise ValueError("TEST execution identity mismatch")
    return manifest


def guard_dispatch(manifest, dsn, app_id, host):
    validate_manifest(manifest)
    if dsn != manifest["dsn"] or app_id != manifest["app_id"] or host != "sidecar":
        raise ValueError("Foreign database or Dapr worker dispatch rejected")


async def serve():
    manifest = configuration()
    import uvicorn

    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.telemetry import PostgresTelemetry
    from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
    from pib.bootstrap.runtime_server import RuntimeAPI, product_api
    from pib.identity.models import Principal
    from tests.runtime.support import TestAuthorization, TestModel

    evidence = Path(os.environ["PII_TEST_EVIDENCE"])
    inventory = {
        "python": sys.version,
        "packages": sorted(
            (d.metadata["Name"], d.version) for d in importlib.metadata.distributions()
        ),
        "fingerprint": json.loads(Path("fingerprint.json").read_text()),
    }
    atomic_write(evidence / "runtime.json", json.dumps(inventory, indent=2).encode())
    from pib.adapters.postgres.pool import PoolSettings

    pool_config = evidence / "pool-config.json"
    settings = (
        PoolSettings.model_validate_json(pool_config.read_text())
        if pool_config.exists()
        else PoolSettings()
    )
    database = Database(manifest["dsn"], pool_settings=settings)
    with urlopen("http://sidecar:3500/v1.0/metadata", timeout=5) as response:
        metadata = json.load(response)
    guard_dispatch(manifest, database.dsn, metadata["id"], "sidecar")
    original_migrate = database.migrate

    async def timed_migrate(path):
        started = time.monotonic()
        try:
            await original_migrate(path)
        finally:
            event(
                "migration_version_check",
                migration_version=int(path.name.split("_", 1)[0]),
                seconds=time.monotonic() - started,
            )

    database.migrate = timed_migrate
    started = time.monotonic()
    await database.migrate_all(Path("migrations"))
    event("migration_check", seconds=time.monotonic() - started)
    async with database.transaction() as connection:
        cursor = await connection.execute(
            "SELECT version FROM pii.schema_migrations ORDER BY version"
        )
        versions = [r["version"] for r in await cursor.fetchall()]
    atomic_write(evidence / "schema.json", json.dumps({"versions": versions}).encode())

    class Authentication:
        async def authenticate(self, token):
            if token not in {"owner", "foreign"}:
                raise ValueError("Synthetic owner required")
            return Principal(user_id="runtime-test:" + manifest["project"] + ":" + token)

    if (evidence / "conversation-enabled").exists():
        from tests.conversation_stack_support import compose

        api = await compose(database, PostgresTelemetry(database.dsn), Authentication())
        app = api.application
    elif manifest.get("profile") == "cohort-v1":
        from tests.local_cohort.support import compose

        api = await compose(database, PostgresTelemetry(database.dsn), manifest["project"])
        app = api.application
    else:
        app = compose_durable(
            database=database,
            model=TestModel(database),
            authorization=TestAuthorization(),
            telemetry=PostgresTelemetry(database.dsn),
            versions=deployed_versions("test", "test"),
            dapr_host="sidecar",
            dapr_port="50001",
        )
        api = RuntimeAPI(app, Authentication(), product=product_api(app, Authentication()))
    if (evidence / "pool-metrics-enabled").exists():
        from scripts.test_stack_pool_metrics import PoolMetrics

        PoolMetrics(database).install()
    original_start = app.runtime.start_worker
    original_stop = app.runtime.stop_worker

    def start_worker():
        event("worker_spawn", pid=os.getpid(), worker=manifest["app_id"])
        started = time.monotonic()
        original_start()
        event("worker_ready", pid=os.getpid(), seconds=time.monotonic() - started)

    def stop_worker():
        started = time.monotonic()
        try:
            original_stop()
        finally:
            event("worker_exit", pid=os.getpid(), seconds=time.monotonic() - started)

    app.runtime.start_worker = start_worker
    app.runtime.stop_worker = stop_worker

    class Surface:
        async def __call__(self, scope, receive, send):
            if scope["type"] != "http" or scope["path"].startswith("/api/"):
                return await api(scope, receive, send)
            path = scope["path"]
            if path == "/__test/identity":
                value = {"project": manifest["project"], "app_id": manifest["app_id"]}
            elif path == "/me":
                value = {"user": {"status": "ACTIVE", "roles": ["USER"]}}
            elif path.startswith("/auth/"):
                if manifest.get("profile") == "cohort-v1":
                    await send({"type": "http.response.start", "status": 404, "headers": []})
                    await send({"type": "http.response.body", "body": b""})
                    return
                value = {"accessToken": "owner"} if path == "/auth/otp/verify" else {}
            else:
                root = Path("pib-app/dist").resolve()
                target = (root / path.lstrip("/")).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    target = root / "index.html"
                await respond(send, target.read_bytes(), mimetypes.guess_type(str(target))[0])
                return
            await respond(send, json.dumps(value).encode(), "application/json")

    async def respond(send, content, kind):
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", (kind or "application/octet-stream").encode()),
                    (b"cache-control", b"no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": content})

    await uvicorn.Server(
        uvicorn.Config(Surface(), host="0.0.0.0", port=8000, access_log=False, log_level="critical")
    ).serve()


if __name__ == "__main__":
    if sys.argv[1:] != ["serve"]:
        raise SystemExit("Only the synthetic TEST server is supported")
    asyncio.run(serve())
