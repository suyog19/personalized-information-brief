"""Automatic recurring Dapr execution through independent research and Cluster 1 gates."""

import asyncio
import contextlib
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.models import ChangeCommand, ProductError
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.core.errors import PortError
from pib.core.fulfilment import (
    DEMO_FULFILMENT_VERSION,
    DEMO_MIN_INTERVAL_MINUTES,
    FULFILMENT_VERSION,
)
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.persistence.research_execution import utc_now
from pib.runtime.models import RunStatus
from tests.capability_support import set_capabilities
from tests.integration.test_research_storage import RetentionPolicy, setup
from tests.runtime.integrated_research_support import application, install
from tests.runtime.test_integrated_research_workflow import Authentication, run
from tests.runtime.test_integrated_research_workflow import research_worker as _research_worker

research_worker = _research_worker

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="isolated PostgreSQL/Dapr required",
)


@pytest.mark.parametrize(
    "ending,mode",
    [
        ("remove", "brief-recurring"),
        ("edit", "brief-recurring"),
        ("expiry", "brief-recurring"),
        ("remove", "brief-world-recurring"),
        ("remove", "brief-demo-recurring"),
    ],
)
def test_background_recurring_research_publishes_briefs_and_supplies_history(
    research_worker, monkeypatch, ending, mode
):
    run(Database(os.environ["PIB_TEST_POSTGRES_DSN"]).migrate_all(Path("migrations")))
    research_worker(mode)

    async def exercise():
        owner = Principal(user_id="runtime-test:recurring-" + uuid4().hex)
        demo = mode == "brief-demo-recurring"
        interval = DEMO_MIN_INTERVAL_MINUTES if demo else 60
        meaning = {
            "text": f"Every {interval} minutes in UTC for three hours, starting when ready",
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
        await set_capabilities(
            db,
            enable_brief_composition=True,
            enable_recurring_monitoring=True,
            enable_world_knowledge=mode == "brief-world-recurring",
        )
        app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], mode)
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
                original_expression=f"Monitor the measured result every {interval} minutes in UTC.",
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
        product.monitoring.demo_cadence = demo
        product.workbench.research = research
        product.workbench.dev_owners = frozenset({owner})
        api = RuntimeAPI(app, Authentication(), product=product, monitoring_interval_seconds=1)
        task = asyncio.create_task(api.reconcile_monitoring())
        try:

            async def wait_for_briefs(count):
                async with asyncio.timeout(180):
                    while True:
                        current = await PostgresCapabilities(db).current()
                        assert current.enable_recurring_monitoring, "Recurring Admin capability OFF"
                        assert current.enable_brief_composition, "Composition Admin capability OFF"
                        briefs = await research.briefs.list(owner, record.id)
                        if len(briefs["briefs"]) >= count:
                            return briefs
                        latest = await research.current(owner, record.id)
                        monitoring_state = await product.monitoring.read(
                            owner, record.id, diagnostics=True
                        )
                        if monitoring_state["status"] in {"BLOCKED", "UNSUPPORTED", "EXPIRED"}:
                            pytest.fail("Recurring planning stopped: " + str(monitoring_state))
                        if (
                            latest["run"]
                            and latest["run"]["status"] == "COMPLETED"
                            and latest["run"].get("purpose") != "fulfilment"
                        ):
                            assert latest["run"].get("final_brief_status") == "PUBLISHED", (
                                "Completed scheduled research without required publication: "
                                + str(latest["run"].get("final_brief_status"))
                            )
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
            monitoring = product.monitoring
            async with asyncio.timeout(30):
                while True:
                    if (await monitoring.read(owner, record.id))["history"][0][
                        "status"
                    ] == "COMPLETED":
                        break
                    await asyncio.sleep(0.5)
            schedule = await monitoring.repository.current(owner, record.id)
            plan = await monitoring.repository.accepted_plan(owner, schedule)
            assert plan is not None
            assert schedule.version == (DEMO_FULFILMENT_VERSION if demo else FULFILMENT_VERSION)
            assert plan.recurrence.interval_minutes == interval
            async with db.transaction() as cx:
                before = await (
                    await cx.execute(
                        "SELECT * FROM pii.research_budget_operations "
                        "WHERE owner_scope=%s ORDER BY operation_ref",
                        (owner_scope(owner),),
                    )
                ).fetchall()
            await monitoring.control(owner, record.id, record.edit_token, "pause")
            # A paused schedule cannot execute, but retained published history is readable.
            run_ref = (await research.current(owner, record.id))["run"]["run_id"]
            selected = await product.workbench.read(
                owner, record.id, record.edit_token, run_ref=run_ref
            )
            assert selected.research["status"] == "COMPLETED"
            assert selected.research["evaluation"]["verdict"] == "ACCEPT"
            assert selected.research["composition"]["disposition"] == "PUBLISHED"
            assert selected.research["events"] and selected.research["observations"]
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=api), base_url="http://test"
            ) as client:
                response = await client.get(
                    f"/api/v1/tracking/{record.id}/workbench?run_id={run_ref}",
                    headers={
                        "Authorization": "Bearer " + owner.user_id.removeprefix("runtime-test:"),
                        "If-Match": '"' + record.edit_token + '"',
                    },
                )
                assert response.status_code == 200, response.text
                assert response.json()["research"]["evaluation"]["verdict"] == "ACCEPT"
            assert (await monitoring.read(owner, record.id))["status"] == "PAUSED"
            with pytest.raises(PortError):
                await research.sessions.live_record(owner, run_ref)
            launch = await research.sessions.launch(owner, run_ref)
            with pytest.raises(PortError):
                await research.sessions.reserve(
                    owner, launch, "paused-history-cannot-charge", 0.001, "f" * 64
                )
            # Exercise the actual production retention path, not a mock deletion.
            await PostgresResearchLifecycle(db, app.runtime, RetentionPolicy()).expire(
                owner, "paused-plan:" + uuid4().hex
            )
            async with db.transaction() as cx:
                assert not await (
                    await cx.execute(
                        "SELECT 1 FROM pii.research_events WHERE owner_scope=%s AND run_ref=%s",
                        (owner_scope(owner), plan.planning_run_ref),
                    )
                ).fetchall()
                assert not await (
                    await cx.execute(
                        "SELECT 1 FROM pii.operations WHERE run_id=(SELECT runtime_run_ref "
                        "FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s)",
                        (owner_scope(owner), plan.planning_run_ref),
                    )
                ).fetchall()
                after = await (
                    await cx.execute(
                        "SELECT * FROM pii.research_budget_operations "
                        "WHERE owner_scope=%s ORDER BY operation_ref",
                        (owner_scope(owner),),
                    )
                ).fetchall()
            assert before == after
            paused = await monitoring.repository.current(owner, record.id)
            assert await monitoring.repository.accepted_plan(owner, paused) == plan
            view = await monitoring.read(owner, record.id, diagnostics=True)
            assert view["accepted_plan"]["plan_ref"] == plan.plan_ref and view["plan"] == []
            assert "strategy" not in view["accepted_plan"]
            await monitoring.control(owner, record.id, record.edit_token, "resume")
            assert (await monitoring.repository.current(owner, record.id)).plan_ref == plan.plan_ref
            # Advance only the deterministic scheduler's clock. Real evidence times
            # and provider calls remain synthetic. No manual research start is invoked.
            future = plan.recurrence.starts_at + timedelta(minutes=interval + 1)
            monkeypatch.setattr("pib.application.fulfilment.utc_now", lambda: future)
            second = await wait_for_briefs(2)
            assert len({b["brief_id"] for b in second["briefs"]}) == 2
            if mode == "brief-world-recurring":
                latest = (await research.current(owner, record.id))["run"]
                assert latest["knowledge_commit"] == "COMMITTED"
                assert latest["developments"][0]["changes"] == ["REPEATED_INFORMATION", "NO_CHANGE"]
                assert latest["developments"][0]["previous"] == "Measured result 42."
            async with asyncio.timeout(30):
                while True:
                    diagnostic = await product.monitoring.read(owner, record.id, diagnostics=True)
                    done = [v for v in diagnostic["history"] if v["status"] == "COMPLETED"]
                    if len(done) >= 2:
                        break
                    await asyncio.sleep(0.5)
            assert diagnostic["schedule"]["plan_run_ref"]
            due_times = sorted(datetime.fromisoformat(item["due_at"]) for item in done)
            assert due_times[1] - due_times[0] == timedelta(minutes=interval)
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
            # Terminal lifecycle changes fence the independent accepted authority too.
            if ending == "remove":
                await tracking.remove(owner, record.id)
            elif ending == "edit":
                await tracking.change(
                    owner,
                    ChangeCommand(
                        tracking_id=record.id,
                        expected_token=record.edit_token,
                        message_fingerprint="fixture-edit",
                        record=research.orchestrator.change_record(record, "Changed owned fixture"),
                    ),
                )
            else:
                monkeypatch.setattr(
                    "pib.application.fulfilment.utc_now",
                    lambda: plan.recurrence.expires_at + timedelta(seconds=1),
                )
                async with asyncio.timeout(30):
                    while (await monitoring.read(owner, record.id))["status"] != "EXPIRED":
                        await asyncio.sleep(0.5)
            assert await monitoring.repository.accepted_plan(owner, schedule) is None
            with pytest.raises(ProductError):
                await monitoring.control(owner, record.id, record.edit_token, "resume")
            await PostgresResearchLifecycle(db, app.runtime, RetentionPolicy()).expire(
                owner, "end:" + uuid4().hex
            )
            async with db.transaction() as cx:
                revoked = await (
                    await cx.execute(
                        "SELECT revoked_at FROM pii.fulfilment_plans "
                        "WHERE owner_scope=%s AND plan_ref=%s",
                        (owner_scope(owner), plan.plan_ref),
                    )
                ).fetchone()
                assert revoked["revoked_at"] is not None
                assert (
                    len(
                        await (
                            await cx.execute(
                                "SELECT 1 FROM pii.test_integrated_research_calls "
                                "WHERE kind='FulfilmentProposal' AND run_ref=%s",
                                (plan.planning_run_ref,),
                            )
                        ).fetchall()
                    )
                    == 1
                )
                for old in before:
                    assert (
                        old
                        in await (
                            await cx.execute(
                                "SELECT * FROM pii.research_budget_operations WHERE owner_scope=%s",
                                (owner_scope(owner),),
                            )
                        ).fetchall()
                    )
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    run(exercise())
