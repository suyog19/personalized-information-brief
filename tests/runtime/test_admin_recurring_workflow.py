"""Current Admin controls across real Dapr dispatch/restart, with unpaid models."""

import asyncio
import os
from datetime import timedelta

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.application.capabilities import CapabilityPatch
from pib.bootstrap.runtime_server import product_api
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from tests.integration.test_research_storage import setup
from tests.runtime.integrated_research_support import application, install
from tests.runtime.test_integrated_research_workflow import (
    Authentication,
    run,
    stop_process,
)
from tests.runtime.test_integrated_research_workflow import research_worker as _research_worker

research_worker = _research_worker

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="Explicit isolated PostgreSQL and Dapr required",
)


def test_admin_recurring_off_restart_on_no_duplicate_or_backlog(research_worker, monkeypatch):
    monkeypatch.setenv("PIB_TEST_ADMIN_CAPABILITIES", "1")

    async def scenario():
        from uuid import uuid4

        owner = Principal(user_id="runtime-test:admin-recurring:" + uuid4().hex)
        meaning = {
            "text": "Monitor hourly in UTC",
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
        controls = PostgresCapabilities(db)
        admin = Principal(user_id="synthetic-admin", roles=("ADMIN",))

        async def enabled(value):
            before = await controls.current()
            return await controls.update(
                admin,
                CapabilityPatch(
                    expected_version=before.version,
                    enable_recurring_monitoring=value,
                    enable_brief_composition=True,
                ),
            )

        await enabled(False)
        app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], "brief-recurring")
        await install(app, program)
        await app.repository.create(
            record.start,
            str(record.start.input["conversation_id"]),
            ConversationEvidence(
                evidence_ref="turn:current",
                conversation_id=str(record.start.input["conversation_id"]),
                role="user",
                original_expression="Monitor the measurement hourly in UTC.",
            ),
            {},
        )
        product = product_api(app, Authentication())
        monitor = product.monitoring
        monitor.research = research
        await monitor.reconcile(record)
        assert await monitor.repository.current(owner, record.id) is None
        worker = research_worker("brief-recurring")
        await enabled(True)

        async def completed(count):
            async with asyncio.timeout(180):
                while True:
                    await monitor.reconcile(record)
                    view = await monitor.read(owner, record.id)
                    assert view["status"] not in {"BLOCKED", "UNSUPPORTED", "EXPIRED"}, view
                    history = view["history"]
                    done = [h for h in history if h["status"] == "COMPLETED"]
                    if len(done) == count:
                        return history
                    assert not any(h["status"] in {"FAILED", "BLOCKED"} for h in history), history
                    await asyncio.sleep(0.5)

        first = await completed(1)
        assert len(first) == 1  # New admission does not manufacture a historical backlog.
        schedule = await monitor.repository.current(owner, record.id)
        plan = await monitor.repository.accepted_plan(owner, schedule)
        assert plan is not None
        advanced = schedule.next_due + timedelta(hours=1, seconds=5)
        # Advance only the application scheduler clock. DB, IAM, funding and Dapr
        # execution remain real; the hourly contract and stored plan stay unchanged.
        monkeypatch.setattr("pib.application.fulfilment.utc_now", lambda: advanced)
        await enabled(False)
        async with db.transaction() as cx:
            original_accounting = await (
                await cx.execute(
                    "SELECT * FROM pii.research_budget_operations "
                    "WHERE owner_scope=%s ORDER BY operation_ref",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert all(v["actual_usd"] is not None for v in original_accounting)
        # A future due request is blocked before claiming any new occurrence.
        assert await monitor.repository.due(owner, schedule, advanced) is None
        assert await monitor.repository.current(owner, record.id) == schedule
        assert await monitor.repository.accepted_plan(owner, schedule) == plan
        stop_process(worker)
        research_worker("brief-recurring")
        await monitor.reconcile(record)
        assert (await monitor.read(owner, record.id))["history"] == first
        await monitor.reconcile(record)
        assert (await monitor.read(owner, record.id))["history"] == first
        async with db.transaction() as cx:
            after = await (
                await cx.execute(
                    "SELECT * FROM pii.research_budget_operations "
                    "WHERE owner_scope=%s ORDER BY operation_ref",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert after == original_accounting
        # Settings alone create neither an occurrence nor a charge.
        await enabled(True)
        assert (await monitor.read(owner, record.id))["history"] == first
        second = await completed(2)
        assert sum(h["status"] == "MISSED" for h in second) == 1
        await monitor.reconcile(record)
        assert (await monitor.read(owner, record.id))["history"] == second
        assert len({h["investigation_id"] for h in second}) == len(second)
        async with db.transaction() as cx:
            attempts = await (
                await cx.execute(
                    "SELECT attempts FROM pii.fulfilment_occurrences "
                    "WHERE owner_scope=%s AND status='COMPLETED'",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert len(attempts) == 2 and all(row["attempts"] == 1 for row in attempts)
        await monitor.control(owner, record.id, record.edit_token, "pause")
        await enabled(False)
        await enabled(True)
        await monitor.reconcile(record)
        assert (await monitor.read(owner, record.id))["status"] == "PAUSED"
        assert (
            await monitor.repository.accepted_plan(
                owner, await monitor.repository.current(owner, record.id)
            )
            == plan
        )

    run(scenario())
