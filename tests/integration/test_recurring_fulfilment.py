"""Real PostgreSQL concurrency/lifecycle checks with synthetic owners and no paid calls."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.fulfilment import PostgresMonitoring
from pib.application.fulfilment import MonitoringSchedule
from pib.application.models import ProductError
from pib.core.fulfilment import AcceptedFulfilmentPlan
from pib.identity.models import Principal
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import program
from tests.integration.test_research_storage import DSN, run, setup
from tests.unit.test_fulfilment import recurrence

pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


async def save_fixture_plan(repo, owner, schedule, *, valid_for=None, invalid_fingerprint=False):
    """Synthetic accepted authority for storage tests only; not a semantic acceptance."""
    from pib.adapters.postgres.capabilities import PostgresCapabilities
    from pib.application.capabilities import CapabilityPatch
    from pib.bootstrap.research_execution import research_versions

    controls = PostgresCapabilities(repo.database)
    current = await controls.current()
    await controls.update(
        Principal(user_id="synthetic-admin", roles=("ADMIN",)),
        CapabilityPatch(expected_version=current.version, enable_recurring_monitoring=True),
    )
    approved = program()
    now = datetime.now(UTC)
    deadline = min(
        approved.expires_at,
        schedule.recurrence.expires_at or approved.expires_at,
        now + valid_for if valid_for is not None else approved.expires_at,
    )
    ref = "pln_" + schedule.schedule_ref[4:]
    schedule = schedule.model_copy(
        update={
            "plan_ref": ref,
            "plan_run_ref": "fixture:plan",
            "plan_fingerprint": fingerprint({"fixture": "not source content"}),
        }
    )
    plan = AcceptedFulfilmentPlan(
        plan_ref=ref,
        schedule_ref=schedule.schedule_ref,
        configuration_ref=schedule.configuration_ref or schedule.schedule_ref,
        tracking_ref=schedule.tracking_ref,
        canonical_ref=schedule.canonical_ref,
        canonical_version=schedule.canonical_version,
        edit_token=schedule.edit_token,
        planning_run_ref=schedule.plan_run_ref,
        proposal_fingerprint=schedule.plan_fingerprint,
        program_ref=approved.program_ref,
        program_fingerprint=fingerprint(approved.model_dump(mode="json")),
        research_versions_fingerprint=fingerprint(
            research_versions(approved).model_dump(mode="json")
        ),
        recurrence=schedule.recurrence,
        required_capabilities=("research",),
        basis_refs=("turn:current",),
        accepted_at=now,
        valid_until=deadline,
    )
    await repo.save(owner, schedule.model_copy(update={"status": "ASSESSING", "recurrence": None}))
    async with repo.database.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.research_programs(program_ref,fingerprint,body) VALUES(%s,%s,%s)",
            (
                approved.program_ref,
                plan.program_fingerprint,
                Jsonb(approved.model_dump(mode="json")),
            ),
        )
        await cx.execute(
            "INSERT INTO pii.fulfilment_plans(owner_scope,schedule_ref,plan_ref,body,fingerprint) "
            "VALUES(%s,%s,%s,%s,%s)",
            (
                owner_scope(owner),
                plan.schedule_ref,
                plan.plan_ref,
                Jsonb(plan.model_dump(mode="json")),
                "0" * 64 if invalid_fingerprint else fingerprint(plan.model_dump(mode="json")),
            ),
        )
    await repo.save(owner, schedule)
    return schedule


async def prepared(*, valid_for=None, invalid_fingerprint=False):
    values = await setup()
    db, owner, _, _, record, *_ = values
    repository = PostgresMonitoring(db)
    now = datetime.now(UTC)
    cadence = recurrence(
        kind="INTERVAL",
        interval_minutes=60,
        local_hour=None,
        local_minute=None,
        weekdays=[],
        starts_at=now - timedelta(hours=5),
    )
    schedule = MonitoringSchedule(
        schedule_ref="sch_" + record.id[4:],
        tracking_ref=record.id,
        edit_token=record.edit_token,
        canonical_ref=record.canonical_ref,
        canonical_version=1,
        status="ACTIVE",
        reason="Synthetic accepted recurrence",
        recurrence=cadence,
        next_due=cadence.starts_at,
        created_at=now - timedelta(hours=5),
    )
    schedule = await save_fixture_plan(
        repository, owner, schedule, valid_for=valid_for, invalid_fingerprint=invalid_fingerprint
    )
    return values, repository, schedule, now


def test_duplicate_ticks_catch_up_only_latest_and_keep_occurrence_identity():
    async def exercise():
        values, repo, schedule, now = await prepared()
        owner, record = values[1], values[4]
        claimed = await asyncio.gather(*(repo.due(owner, schedule, now) for _ in range(5)))
        assert len({v["occurrence_ref"] for v in claimed}) == 1
        history = (await repo.history(owner, record.id))["occurrences"]
        assert len(history) == 6
        assert sum(v["status"] == "MISSED" for v in history) == 5
        assert sum(v["status"] == "DISPATCHING" for v in history) == 1
        ref = claimed[0]["occurrence_ref"]
        assert sum(await asyncio.gather(*(repo.attempt(owner, ref) for _ in range(6)))) == 1
        await repo.outcome(owner, ref, "COMPLETED", "Synthetic completion")
        assert await repo.due(owner, schedule, now) is None
        assert (await repo.history(owner, record.id))["occurrences"][0][
            "decision"
        ] == "Synthetic completion"

    run(exercise())


def test_pause_resume_completion_edit_and_owner_fences():
    async def exercise():
        values, repo, schedule, now = await prepared()
        db, owner, tracking, _, record, *_ = values
        await repo.due(owner, schedule, now)
        current = await repo.current(owner, record.id)
        paused = await repo.transition(owner, current, "PAUSED", "Owner paused")
        assert await repo.due(owner, paused, now) is None
        assert (await repo.history(owner, record.id))["occurrences"][0]["status"] == "CANCELLED"
        # A stale completion cannot undo pause or rewind the due cursor.
        assert (await repo.save(owner, schedule)).status == "PAUSED"
        with pytest.raises(ProductError):
            await repo.transition(owner, current, "ACTIVE", "Stale write")
        resumed = await repo.transition(owner, paused, "ACTIVE", "Owner resumed")
        assert resumed.next_due > now
        completed = await repo.transition(owner, resumed, "COMPLETED", "Owner completed")
        assert await repo.due(owner, completed, now + timedelta(days=1)) is None
        other = Principal(user_id=owner.user_id, tenant_id="foreign-tenant")
        assert await repo.current(other, record.id) is None
        assert (await repo.history(other, record.id))["occurrences"] == []
        with pytest.raises(ProductError):
            await repo.transition(other, completed, "ACTIVE", "Foreign write")
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,"
                "'{edit_token}','\"edited\"') WHERE owner_scope=%s AND id=%s",
                (owner_scope(owner), record.id),
            )
        assert await repo.current(owner, record.id) is None
        with pytest.raises(ProductError):
            await repo.save(owner, schedule)
        assert await tracking.get(owner, record.id) is not None

    run(exercise())


def test_expiry_records_missed_without_research_and_retains_history_after_removal():
    async def exercise():
        values, repo, schedule, now = await prepared()
        db, owner, _, _, record, *_ = values
        expired = schedule.model_copy(
            update={
                "recurrence": schedule.recurrence.model_copy(
                    update={"expires_at": now - timedelta(hours=1)}
                )
            }
        )
        # Use a new version to install the expired fixture without overwriting active progress.
        expired = expired.model_copy(
            update={
                "schedule_ref": schedule.schedule_ref + "v2",
                "status": "EXPIRED",
                "plan_ref": None,
            }
        )
        await repo.save(owner, expired)
        assert await repo.due(owner, expired, now) is None
        assert (await repo.current(owner, record.id)).status == "EXPIRED"
        assert all(
            v["status"] == "MISSED" for v in (await repo.history(owner, record.id))["occurrences"]
        )
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.tracking SET removed_at=clock_timestamp() "
                "WHERE owner_scope=%s AND id=%s",
                (owner_scope(owner), record.id),
            )
        assert await repo.current(owner, record.id) is None

    run(exercise())


def test_monitoring_http_authorization_controls_and_pause_survives_reassessment():
    async def exercise():
        from types import SimpleNamespace

        import httpx

        from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
        from pib.api.product_api import ProductAPI
        from pib.application.fulfilment import FulfilmentService
        from tests.integration.test_research_storage import RetentionPolicy

        meaning = {
            "text": "Monitor hourly UTC until December",
            "authority": "CURRENT_USER",
            "evidence_refs": ["turn:current"],
        }
        values = await setup(
            semantic_payload={
                "lifecycle": "BOUNDED",
                "lifecycle_basis": meaning,
                "cadence": meaning,
                "goal": meaning,
            }
        )
        db, owner, tracking, _, record, *_ = values
        repo = PostgresMonitoring(db)
        from pib.adapters.postgres.capabilities import PostgresCapabilities
        from pib.application.capabilities import CapabilityPatch

        controls = PostgresCapabilities(db)
        settings = await controls.current()
        await controls.update(
            Principal(user_id="synthetic-admin", roles=("ADMIN",)),
            CapabilityPatch(expected_version=settings.version, enable_recurring_monitoring=True),
        )
        service = FulfilmentService(
            repo,
            tracking,
            PostgresCanonicalIntentRepository(db),
            RetentionPolicy(),
            None,
            capabilities=controls,
        )
        one_shot = await setup()
        candidates = await repo.records("")
        assert any(r.id == record.id for r in candidates)
        assert all(r.id != one_shot[4].id for r in candidates)
        await service.reconcile(record)
        assert (await service.read(owner, record.id))["status"] == "BLOCKED"

        class Auth:
            async def authenticate(self, token):
                return (
                    owner
                    if token == "owner"
                    else Principal(user_id=owner.user_id, tenant_id="foreign")
                )

        api = ProductAPI(SimpleNamespace(owned=service.owned), Auth(), monitoring=service)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            path = "/api/v1/tracking/" + record.id + "/monitoring"
            headers = {"Authorization": "Bearer owner"}
            assert (await client.get(path)).status_code == 401
            assert (
                await client.get(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            read = await client.get(path, headers=headers)
            assert read.status_code == 200 and "schedule" not in read.json()
            assert (await client.post(path + "/pause", headers=headers, json={})).status_code == 400
            write = {**headers, "If-Match": '"' + record.edit_token + '"'}
            assert (
                await client.post(path + "/pause", headers=write, json={"unexpected": True})
            ).status_code == 400
            assert (await client.post(path + "/pause", headers=write, json={})).json()[
                "status"
            ] == "PAUSED"
            # Capability changes must retain an explicit pause.
            paused = await repo.current(owner, record.id)
            replaced = paused.model_copy(update={"schedule_ref": "old-programme-version"})
            await repo.save(owner, replaced)
            await service.reconcile(record)
            assert (await service.read(owner, record.id))["status"] == "PAUSED"
            assert (await client.post(path + "/resume", headers=write, json={})).json()[
                "status"
            ] == "ASSESSING"
            await service.reconcile(record)
            assert (await service.read(owner, record.id))["status"] == "BLOCKED"

    run(exercise())


def test_occurrence_identity_and_terminal_decisions_cannot_be_rewritten():
    async def exercise():
        from pib.core.errors import PortError

        values, repo, schedule, now = await prepared()
        db, owner, *_ = values
        occurrence = await repo.due(owner, schedule, now)
        await repo.outcome(owner, occurrence["occurrence_ref"], "FAILED", "Synthetic failure")
        for sql in [
            "UPDATE pii.fulfilment_occurrences SET status='DISPATCHING' WHERE owner_scope=%s",
            "UPDATE pii.fulfilment_occurrences SET "
            "due_at=due_at+interval '1 hour' WHERE owner_scope=%s",
            "DELETE FROM pii.fulfilment_occurrences WHERE owner_scope=%s",
        ]:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(sql, (owner_scope(owner),))

    run(exercise())


def test_history_pages_are_stable_and_expired_recovery_is_bounded_without_dispatch():
    async def exercise():
        values, repo, schedule, now = await prepared()
        _, owner, _, _, record, *_ = values
        cadence = schedule.recurrence.model_copy(
            update={"starts_at": now - timedelta(hours=800), "expires_at": now - timedelta(hours=1)}
        )
        version = schedule.model_copy(
            update={
                "schedule_ref": schedule.schedule_ref + "expired",
                "recurrence": cadence,
                "next_due": cadence.starts_at,
                "status": "EXPIRED",
                "plan_ref": None,
            }
        )
        await repo.save(owner, version)
        assert await repo.due(owner, version, now) is None
        current = await repo.current(owner, record.id)
        assert current.status == "EXPIRED" and current.next_due is not None
        assert await repo.due(owner, current, now) is None
        first = await repo.history(owner, record.id)
        assert len(first["occurrences"]) == 100 and first["next_cursor"]
        second = await repo.history(owner, record.id, before=first["next_cursor"])
        assert len(second["occurrences"]) == 100
        assert not (
            {v["occurrence_ref"] for v in first["occurrences"]}
            & {v["occurrence_ref"] for v in second["occurrences"]}
        )
        assert all(v["status"] == "MISSED" for v in first["occurrences"] + second["occurrences"])
        assert (await repo.current(owner, record.id)).next_due is None

    run(exercise())


@pytest.mark.parametrize(
    "function",
    [
        "fence_fulfilment_tracking",
        "fence_fulfilment_schedule",
        "record_fulfilment_transition",
        "revoke_accepted_fulfilment_plan",
    ],
)
def test_definer_triggers_reject_unprivileged_temporary_table_attachment(function):
    async def exercise():
        from uuid import uuid4

        from psycopg import sql
        from psycopg.errors import RaiseException
        from psycopg.types.json import Jsonb

        values, repo, schedule, _ = await prepared()
        db, owner, *_ = values
        role = "pii_c2_probe_" + uuid4().hex[:16]
        role_sql = sql.Identifier(role)
        async with db.transaction() as cx:
            await cx.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(role_sql))
            await cx.execute(sql.SQL("GRANT USAGE ON SCHEMA pii TO {}").format(role_sql))
        try:
            async with db.transaction() as cx:
                await cx.execute(sql.SQL("SET LOCAL ROLE {}").format(role_sql))
                await cx.execute(
                    "CREATE TEMP TABLE probe (owner_scope text,id text,tracking_ref text,"
                    "schedule_ref text,record jsonb,body jsonb,removed_at timestamptz)"
                )
                await cx.execute(
                    "INSERT INTO probe VALUES(%s,%s,%s,%s,%s,%s,NULL)",
                    (
                        owner_scope(owner),
                        schedule.tracking_ref,
                        schedule.tracking_ref,
                        schedule.schedule_ref,
                        Jsonb({"edit_token": "old"}),
                        Jsonb({"status": "ACTIVE"}),
                    ),
                )
                await cx.execute(
                    sql.SQL(
                        "CREATE TRIGGER attack AFTER UPDATE ON probe "
                        "FOR EACH ROW EXECUTE FUNCTION pii.{}()"
                    ).format(sql.Identifier(function))
                )
                # Setup must succeed. A savepoint isolates the expected target-guard
                # exception, rather than treating a missing privilege as proof.
                with pytest.raises(RaiseException, match="invalid .* trigger target"):
                    async with cx.transaction():
                        await cx.execute(
                            "UPDATE probe SET removed_at=clock_timestamp(),body=%s,record=%s",
                            (
                                Jsonb({"status": "PAUSED", "reason": "forged"}),
                                Jsonb({"edit_token": "new"}),
                            ),
                        )
            assert (await repo.current(owner, schedule.tracking_ref)).status == "ACTIVE"
        finally:
            async with db.transaction() as cx:
                await cx.execute(sql.SQL("REVOKE USAGE ON SCHEMA pii FROM {}").format(role_sql))
                await cx.execute(sql.SQL("DROP ROLE {}").format(role_sql))

    run(exercise())
