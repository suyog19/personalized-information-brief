"""Real Dapr worker + PostgreSQL; only model and HTTP responses are controlled."""

import os
import subprocess
import sys
import time

import pytest

from tests.integration.test_research_storage import run
from tests.integration.test_review_acquisition import start
from tests.runtime.test_integrated_research_workflow import stop_process

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="real isolated PostgreSQL/Dapr required",
)


def test_acquisition_workflow_durable_continuation(tmp_path):
    import asyncio

    async def exercise():
        config = tmp_path / "source-configuration.json"
        owner, app, research, service, launch, *_ = await start(config, "accept")
        # start() uses the production Runtime service directly for deterministic
        # accounting tests. Now schedule this same admitted run on real Dapr.
        # Its durable START outbox entry is delivered by the worker reconciler.
        # Register that worker before delivering: a sidecar without registered
        # workflow actors legitimately cannot schedule this workflow yet.
        ready = tmp_path / "worker.ready"
        with (tmp_path / "worker.log").open("w") as log:
            worker = subprocess.Popen(
                [sys.executable, "-m", "tests.review_acquisition_support"],
                env={
                    **os.environ,
                    "PIB_TEST_ACQUISITION_CONFIG": str(config),
                    "PIB_TEST_WORKER_READY": str(ready),
                },
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                deadline = time.monotonic() + 60
                while time.monotonic() < deadline:
                    current = await service.repository.get(owner, launch.start.agent_run_id)
                    if current.snapshot.status in {"COMPLETED", "FAILED"}:
                        break
                    await asyncio.sleep(0.2)
                log.flush()
                assert ready.exists(), (tmp_path / "worker.log").read_text()
                assert current.snapshot.status == "COMPLETED", (
                    current.snapshot.error,
                    (tmp_path / "worker.log").read_text()[-4000:],
                )
                completion = await research.sessions.completion(owner, launch.admission.run_ref)
                assert completion.disposition == "SUPPORTED"
                assert len(completion.proposal.outcome.findings) == 2
                assert (
                    completion.review.assessment_ref
                    != current.working_state["correction_original"]["review"]["assessment_ref"]
                )
                assert (
                    await research.sessions.financial_status(owner, launch.admission.run_ref)
                ).exact_settlement_complete
                async with app.database.transaction() as cx:
                    counts = await (
                        await cx.execute(
                            "SELECT operation_ref,count(*) AS n "
                            "FROM pii.test_integrated_research_calls WHERE operation_ref IN "
                            "(SELECT operation_ref FROM pii.operations WHERE run_id=%s) "
                            "GROUP BY operation_ref",
                            (launch.start.agent_run_id,),
                        )
                    ).fetchall()
                assert counts and all(row["n"] == 1 for row in counts)
            finally:
                stop_process(worker)

    run(exercise())
