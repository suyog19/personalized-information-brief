"""Automatic recurring Dapr execution through independent research and Cluster 1 gates."""

import asyncio
import contextlib
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.persistence.research_execution import utc_now
from pib.runtime.models import RunStatus
from tests.integration.test_research_storage import setup
from tests.runtime.integrated_research_support import application, install
from tests.runtime.test_integrated_research_workflow import Authentication, run
from tests.runtime.test_integrated_research_workflow import research_worker as _research_worker

research_worker = _research_worker

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="isolated PostgreSQL/Dapr required",
)


def test_background_recurring_research_publishes_briefs_and_supplies_history(
    research_worker, monkeypatch
):
    run(Database(os.environ["PIB_TEST_POSTGRES_DSN"]).migrate_all(Path("migrations")))
    research_worker("brief-recurring")

    async def exercise():
        owner = Principal(user_id="runtime-test:recurring-" + uuid4().hex)
        meaning = {
            "text": "Hourly UTC monitoring",
            "authority": "CURRENT_USER",
            "evidence_refs": ["turn:current"],
        }
        db, _, tracking, _, record, *_ = await setup(
            owner,
            semantic_payload={
                "goal": {**meaning, "text": "Understand measured result"},
                "lifecycle": "RECURRING",
                "lifecycle_basis": meaning,
                "cadence": meaning,
            },
        )
        app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], "brief-recurring")
        await install(app, program)
        # Retain the exact synthetic original expression behind this accepted fixture.
        formation = PostgresRuntimeRepository(db, record.start.versions)
        await formation.create(
            record.start,
            str(record.start.input["conversation_id"]),
            ConversationEvidence(
                evidence_ref="turn:current",
                conversation_id=str(record.start.input["conversation_id"]),
                role="user",
                original_expression="Monitor the measured result hourly in UTC.",
            ),
            {},
        )
        original = await formation.get(owner, record.start.agent_run_id)
        await formation.checkpoint(
            original.model_copy(
                update={
                    "updated_at": utc_now(),
                    "snapshot": original.snapshot.model_copy(
                        update={"status": RunStatus.COMPLETED, "revision": 1}
                    ),
                }
            ),
            0,
        )
        product = product_api(app, Authentication())
        product.research = research
        product.monitoring.research = research
        product.workbench.research = research
        product.workbench.dev_owners = frozenset({owner})
        api = RuntimeAPI(app, Authentication(), product=product, monitoring_interval_seconds=1)
        task = asyncio.create_task(api.reconcile_monitoring())
        try:

            async def wait_for_briefs(count):
                async with asyncio.timeout(180):
                    while True:
                        briefs = await research.briefs.list(owner, record.id)
                        if len(briefs["briefs"]) >= count:
                            return briefs
                        latest = await research.current(owner, record.id)
                        if latest["run"] and latest["run"]["status"] in {
                            "FAILED",
                            "CANCELLED",
                            "REVOKED",
                            "SUPERSEDED",
                        }:
                            pytest.fail(
                                "Scheduled investigation stopped: " + str(latest["run"]["status"])
                            )
                        await asyncio.sleep(1)

            first = await wait_for_briefs(1)
            assert first["briefs"][0]["current_need"]
            # Advance only the deterministic scheduler's clock. Real evidence times
            # and provider calls remain synthetic. No manual research start is invoked.
            future = utc_now() + timedelta(minutes=65)
            monkeypatch.setattr("pib.application.fulfilment.utc_now", lambda: future)
            second = await wait_for_briefs(2)
            assert len({b["brief_id"] for b in second["briefs"]}) == 2
            async with asyncio.timeout(30):
                while True:
                    diagnostic = await product.monitoring.read(owner, record.id, diagnostics=True)
                    done = [v for v in diagnostic["history"] if v["status"] == "COMPLETED"]
                    if len(done) >= 2:
                        break
                    await asyncio.sleep(0.5)
            assert diagnostic["schedule"]["plan_run_ref"]
            runs = diagnostic["executions"]
            assert len(runs) >= 2 and any(r["historical_context_refs"] for r in runs)
            assert all(r["publication"]["eligible"] for r in runs)
            assert all(r["usage"]["programme_unresolved_cost_usd"] == 0 for r in runs)
            unchanged = await tracking.get(owner, record.id)
            assert (
                unchanged.canonical_ref == record.canonical_ref and unchanged.canonical_version == 1
            )
            # All durable external operation identities appear only once in the fixture ledger.
            async with db.transaction() as cx:
                duplicates = await (
                    await cx.execute(
                        "SELECT c.operation_ref FROM pii.test_integrated_research_calls c "
                        "JOIN pii.research_budget_operations b USING(operation_ref) "
                        "WHERE b.run_ref=ANY(%s) GROUP BY c.operation_ref HAVING count(*)>1",
                        ([r["run_id"] for r in runs],),
                    )
                ).fetchall()
            assert not duplicates
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    run(exercise())
