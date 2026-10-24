"""Current recurring admission, preserved owner state and settings-update fencing."""

import asyncio
from datetime import timedelta

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.application.capabilities import CapabilityPatch
from pib.identity.models import Principal
from tests.integration.test_recurring_fulfilment import prepared
from tests.integration.test_research_storage import DSN, run

pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")
ADMIN = Principal(user_id="synthetic-capability-admin", roles=("ADMIN",))


async def recurring(controls, enabled):
    value = await controls.current()
    return await controls.update(
        ADMIN, CapabilityPatch(expected_version=value.version, enable_recurring_monitoring=enabled)
    )


def test_off_blocks_existing_schedule_without_rewriting_plan_or_owner_state():
    async def scenario():
        values, repo, schedule, now = await prepared()
        db, owner = values[:2]
        controls = PostgresCapabilities(db)
        original_plan = await repo.accepted_plan(owner, schedule)
        before = await repo.current(owner, schedule.tracking_ref)
        await recurring(controls, False)
        assert await repo.due(owner, before, now) is None
        assert await repo.current(owner, schedule.tracking_ref) == before
        assert await repo.accepted_plan(owner, schedule) == original_plan
        assert (await repo.history(owner, schedule.tracking_ref))["occurrences"] == []
        await recurring(controls, True)
        occurrence = await repo.due(owner, before, now)
        assert occurrence is not None
        history = (await repo.history(owner, schedule.tracking_ref))["occurrences"]
        assert sum(row["status"] == "DISPATCHING" for row in history) == 1
        assert sum(row["status"] == "MISSED" for row in history) == len(history) - 1
        current = await repo.current(owner, schedule.tracking_ref)
        paused = await repo.transition(owner, current, "PAUSED", "Owner paused")
        await recurring(controls, False)
        await recurring(controls, True)
        assert await repo.current(owner, schedule.tracking_ref) == paused
        assert await repo.due(owner, paused, now + timedelta(hours=1)) is None

    run(scenario())


def test_settings_disable_waits_for_short_database_admission_fence():
    async def scenario():
        values, repo, schedule, now = await prepared()
        controls = PostgresCapabilities(values[0])
        pending = None
        async with values[0].transaction() as cx:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
            pending = asyncio.create_task(
                controls.update(
                    ADMIN,
                    CapabilityPatch(
                        expected_version=settings.version, enable_recurring_monitoring=False
                    ),
                )
            )
            # The database update waits for the already-admitted transaction.
            await asyncio.sleep(0.1)
            assert not pending.done()
        await asyncio.wait_for(pending, timeout=5)
        assert await repo.due(values[1], schedule, now) is None

    run(scenario())


def test_owner_pause_and_complete_while_off_do_not_wait_on_admin_settings_lock():
    async def scenario():
        values, repo, schedule, _ = await prepared()
        db, owner = values[:2]
        controls = PostgresCapabilities(db)
        await recurring(controls, False)
        async with db.transaction() as cx:
            await cx.execute("SELECT * FROM pii.admin_capabilities FOR UPDATE")
            paused = await asyncio.wait_for(
                repo.transition(owner, schedule, "PAUSED", "Owner paused while operator disabled"),
                timeout=3,
            )
            completed = await asyncio.wait_for(
                repo.transition(
                    owner, paused, "COMPLETED", "Owner completed while operator disabled"
                ),
                timeout=3,
            )
        await recurring(controls, True)
        assert await repo.current(owner, schedule.tracking_ref) == completed

    run(scenario())


def test_composition_disable_at_persistence_keeps_research_and_prevents_later_backfill():
    from pib.core.errors import PortError
    from tests.integration.test_final_briefs import prepared as prepared_brief

    async def scenario():
        values, sessions, intent, completion, composition, briefs = await prepared_brief()
        db, owner, _, _, record, admission, *_ = values
        controls = PostgresCapabilities(db)
        settings = await controls.current()
        await controls.update(
            ADMIN,
            CapabilityPatch(expected_version=settings.version, enable_brief_composition=False),
        )
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await sessions.completion(owner, admission.run_ref) == completion
        assert await briefs.list(owner, record.id) == ()
        settings = await controls.current()
        await controls.update(
            ADMIN, CapabilityPatch(expected_version=settings.version, enable_brief_composition=True)
        )
        assert await briefs.list(owner, record.id) == ()
        with pytest.raises(PortError, match="COMPLETED_RESEARCH_NOT_COMPOSABLE"):
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await sessions.completion(owner, admission.run_ref) == completion

    run(scenario())


def test_retry_with_new_settings_recovers_original_admission_without_rebinding():
    from pib.core.errors import PortError
    from tests.integration.test_integrated_research_storage import integrated_fixture

    async def scenario():
        values, sessions, launch, _, _ = await integrated_fixture()
        original = launch.start.input["admin_capabilities"]
        retry = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "admin_capabilities": {
                                **original,
                                "version": original["version"] + 1,
                                "enable_brief_composition": not original[
                                    "enable_brief_composition"
                                ],
                            },
                        }
                    }
                )
            }
        )
        assert await sessions.admit(values[1], retry) == launch
        assert await sessions.launch(values[1], launch.admission.run_ref) == launch
        changed = retry.model_copy(
            update={
                "program": retry.program.model_copy(
                    update={
                        "approval_ref": "different-task-authority",
                    }
                )
            }
        )
        with pytest.raises(PortError, match="RESEARCH_PROGRAM_NOT_APPROVED"):
            await sessions.admit(values[1], changed)
        changed_command = retry.model_copy(
            update={
                "start": retry.start.model_copy(
                    update={
                        "input": {**retry.start.input, "purpose": "fulfilment"},
                    }
                )
            }
        )
        with pytest.raises(PortError, match="RESEARCH_LAUNCH_CONFLICT"):
            await sessions.admit(values[1], changed_command)

    run(scenario())
