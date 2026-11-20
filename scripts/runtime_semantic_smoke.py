"""Three frozen real-model scenarios, aggregate hard ceiling $1.65.

No corpus/evaluator access; runtime smoke only. Requires real Dapr/PostgreSQL.
"""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from runtime_smoke_worker import application  # noqa: E402

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository  # noqa: E402
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION  # noqa: E402
from pib.bootstrap.durable_runtime import deployed_versions  # noqa: E402
from pib.identity.models import Principal  # noqa: E402
from pib.runtime.models import (  # noqa: E402
    HumanInputResponse,
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    RunStatus,
    StartRequest,
)

CASES = (
    (
        "direct",
        "Explain what a database transaction is, once. "
        "I want a short beginner-friendly explanation.",
    ),
    (
        "recurring",
        "Keep me informed about important developments in clean energy every week. "
        "I want a broad overview, without restricting technologies or regions.",
    ),
    ("clarification", "Keep me updated about it every week."),
)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


def main():
    app = application()
    evidence = {"model": "gpt-6-sol", "hard_cost_ceiling_usd": 1.65, "cases": []}
    processes = []
    with tempfile.TemporaryDirectory(prefix="pib-smoke-", ignore_cleanup_errors=True) as directory:
        directory = Path(directory)

        def worker(crash_run_id=None):
            ready = directory / (uuid4().hex + ".ready")
            env = {**os.environ, "PIB_TEST_WORKER_READY": str(ready)}
            env.pop("PIB_TEST_CRASH_EVENT", None)
            env.pop("PIB_TEST_CRASH_RUN_ID", None)
            if crash_run_id:
                env.update(
                    PIB_TEST_CRASH_EVENT="model.succeeded",
                    PIB_TEST_CRASH_RUN_ID=crash_run_id,
                    PIB_TEST_CRASH_MARKER=str(directory / "paid-crash.marker"),
                )
            log = (directory / (uuid4().hex + ".log")).open("w", encoding="utf-8")
            process = subprocess.Popen(
                [sys.executable, "scripts/runtime_smoke_worker.py"],
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            processes.append((process, log))
            deadline = time.monotonic() + 30
            while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.2)
            assert ready.exists(), "worker startup failed"
            return process

        def status(start):
            return run(
                app.runtime.status(
                    RunRequest(agent_run_id=start.agent_run_id, principal=start.principal)
                )
            )

        try:
            process = None
            for name, expression in CASES:
                identity = uuid4().hex
                start = StartRequest(
                    agent_run_id="run:" + identity,
                    principal=Principal(user_id="runtime-test:" + identity),
                    agent_definition=AGENT_VERSION,
                    idempotency_key="start:" + identity,
                    versions=deployed_versions("openai", "gpt-6-sol"),
                    limits=ResourceLimits(
                        max_model_calls=6,
                        max_cost_usd=0.55,
                        max_output_tokens=8192,
                        max_total_tokens=150000,
                    ),
                    input={
                        "conversation_id": "smoke:" + identity,
                        "latest_user_input": {
                            "kind": "NATURAL_LANGUAGE",
                            "evidence_ref": "turn:" + identity,
                            "original_expression": expression,
                        },
                    },
                )
                if process is None:
                    process = worker(crash_run_id=start.agent_run_id)
                run(app.runtime.start(start))
                deadline = time.monotonic() + 240
                resumed = False
                crashed = False
                while time.monotonic() < deadline:
                    snapshot = status(start)
                    if name == "direct" and process.poll() is not None and not crashed:
                        assert process.returncode == 89
                        marker = json.loads((directory / "paid-crash.marker").read_text())
                        assert marker["agent_run_id"] == start.agent_run_id
                        assert marker["event"] == "model.succeeded"
                        assert marker["operation_ref"].startswith(start.agent_run_id + ":")
                        process = worker()
                        crashed = True
                    if snapshot.status == RunStatus.WAITING_FOR_USER:
                        assert name == "clarification" and not resumed, (
                            "unexpected extra clarification"
                        )
                        ref = "turn:" + uuid4().hex
                        resume = ResumeRequest(
                            agent_run_id=start.agent_run_id,
                            principal=start.principal,
                            idempotency_key="resume:" + ref,
                            expected_revision=snapshot.revision,
                            expected_versions=snapshot.versions,
                            response=HumanInputResponse(
                                interaction_ref=snapshot.pending_input.interaction_ref,
                                input_schema_version=snapshot.pending_input.input_schema_version,
                                evidence_ref=ref,
                                payload={
                                    "kind": "STRUCTURED_RESPONSE",
                                    "evidence_ref": ref,
                                    "original_expression": (
                                        "By 'it' I mean clean energy research and deployment."
                                    ),
                                },
                            ),
                        )
                        run(app.runtime.resume(resume))
                        resumed = True
                    if snapshot.status in {RunStatus.COMPLETED, RunStatus.FAILED}:
                        break
                    time.sleep(0.3)
                canonical = run(
                    PostgresCanonicalIntentRepository(app.database).current(
                        start.principal, start.input["conversation_id"]
                    )
                )

                async def events(run_id):
                    async with app.database.transaction() as connection:
                        cursor = await connection.execute(
                            "SELECT event FROM pii.audit WHERE run_id=%s ORDER BY id",
                            (run_id,),
                        )
                        return [row["event"]["name"] for row in await cursor.fetchall()]

                names = run(events(start.agent_run_id))
                result = {
                    "case": name,
                    "agent_run_id": start.agent_run_id,
                    "status": snapshot.status,
                    "error": snapshot.error.model_dump(mode="json") if snapshot.error else None,
                    "usage": snapshot.usage.model_dump(mode="json"),
                    "result_ref": snapshot.result_ref,
                    "process_killed_after_paid_result": crashed,
                    "same_run_resumed": resumed,
                    "model_replays": names.count("model.replayed"),
                    "canonical_version": canonical.version if canonical else None,
                }
                evidence["cases"].append(result)
                Path("docs/implementation/runtime-semantic-smoke-evidence.json").write_text(
                    json.dumps(evidence, indent=2) + "\n", encoding="utf-8", newline="\n"
                )
                print(json.dumps(result), flush=True)
                assert snapshot.status == RunStatus.COMPLETED and canonical is not None
                if name == "direct":
                    assert (
                        crashed
                        and names.count("model.replayed") >= 1
                        and snapshot.usage.model_calls == 2
                    )
                if name == "clarification":
                    assert resumed
            evidence["estimated_total_cost_usd"] = sum(
                item["usage"]["cost_usd"] for item in evidence["cases"]
            )
            Path("docs/implementation/runtime-semantic-smoke-evidence.json").write_text(
                json.dumps(evidence, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
        finally:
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


if __name__ == "__main__":
    main()
