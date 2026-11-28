"""Accepted plan authority/authorization on real PostgreSQL; synthetic data only."""

import asyncio
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.fulfilment import PostgresMonitoring
from pib.application.fulfilment import FulfilmentService, MonitoringSchedule
from pib.application.models import ProductError
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from pib.core.fulfilment import AcceptedFulfilmentPlan
from pib.identity.models import Principal
from pib.persistence.research_execution import ResearchProgram
from tests.integration.test_recurring_fulfilment import prepared
from tests.integration.test_research_migration_compatibility import isolated_database
from tests.integration.test_research_storage import DSN, RetentionPolicy, run
from tests.unit.test_fulfilment import recurrence

pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


def test_additive_upgrade_blocks_legacy_active_without_adopting_purged_plans(monkeypatch):
    from tests.integration import test_research_storage as storage

    class LegacyDatabase(Database):
        async def migrate_all(self, directory):
            for path in sorted(directory.glob("*.sql")):
                if int(path.name.split("_", 1)[0]) <= 20:
                    await self.migrate(path)

    async def exercise(dsn):
        monkeypatch.setattr(storage, "Database", LegacyDatabase)
        monkeypatch.setattr(storage, "DSN", dsn)
        db = Database(dsn)
        repo = PostgresMonitoring(db)
        saved = []
        for status in ("ACTIVE", "PAUSED"):
            values = await storage.setup()
            _, owner, _, _, record, *_ = values
            cadence = recurrence(
                kind="INTERVAL",
                interval_minutes=60,
                local_hour=None,
                local_minute=None,
                weekdays=[],
            )
            schedule = MonitoringSchedule(
                schedule_ref="sch_" + record.id[4:],
                tracking_ref=record.id,
                edit_token=record.edit_token,
                canonical_ref=record.canonical_ref,
                canonical_version=1,
                status=status,
                reason="Legacy fixture",
                recurrence=cadence,
                next_due=cadence.starts_at,
                created_at=cadence.starts_at,
            )
            # Seed the historical schema using its original storage shape. The
            # current adapter correctly requires capability tables absent in v20.
            from psycopg.types.json import Jsonb

            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.fulfilment_schedules"
                    "(owner_scope,tracking_ref,schedule_ref,body) VALUES(%s,%s,%s,%s)",
                    (
                        owner_scope(owner),
                        record.id,
                        schedule.schedule_ref,
                        Jsonb(schedule.model_dump(mode="json")),
                    ),
                )
            saved.append((owner, record, status))
        await db.migrate(Path("migrations/0021_accepted_fulfilment_plans.sql"))
        for owner, record, prior in saved:
            current = await repo.current(owner, record.id)
            assert current.status == ("BLOCKED" if prior == "ACTIVE" else "PAUSED")
            assert await repo.accepted_plan(owner, current) is None
        async with db.transaction() as cx:
            assert (
                await (
                    await cx.execute("SELECT count(*) AS n FROM pii.fulfilment_plans")
                ).fetchone()
            )["n"] == 0

    run(isolated_database(exercise))


async def service_fixture(*, valid_for=None, invalid_fingerprint=False):
    values, repo, schedule, now = await prepared(
        valid_for=valid_for, invalid_fingerprint=invalid_fingerprint
    )
    db, owner, tracking, _, record, *_ = values
    plan = AcceptedFulfilmentPlan.model_validate(
        (await repo.history(owner, record.id))["plans"][0]["data"]["accepted_plan"]
    )
    async with db.transaction() as cx:
        row = await (
            await cx.execute(
                "SELECT body FROM pii.research_programs WHERE program_ref=%s",
                (plan.program_ref,),
            )
        ).fetchone()
    program = ResearchProgram.model_validate(row["body"])

    async def available(principal, identity):
        return True

    research = SimpleNamespace(
        program=program, versions=research_versions(program), available=available, briefs=None
    )

    async def current_versions():
        return research.versions

    research.current_versions = current_versions
    from pib.adapters.postgres.capabilities import PostgresCapabilities

    service = FulfilmentService(
        repo,
        tracking,
        PostgresCanonicalIntentRepository(db),
        RetentionPolicy(),
        research,
        capabilities=PostgresCapabilities(db),
    )
    return values, repo, schedule, plan, service


@pytest.mark.parametrize(
    "damage", ["missing", "revoked", "expired", "invalid", "programme", "rights", "model"]
)
def test_resume_fails_closed_without_current_valid_accepted_authority(damage):
    async def exercise():
        values, repo, schedule, plan, service = await service_fixture(
            valid_for=timedelta(seconds=2) if damage == "expired" else None,
            invalid_fingerprint=damage == "invalid",
        )
        db, owner, _, _, record, *_ = values
        await service.control(owner, record.id, record.edit_token, "pause")
        paused = await repo.current(owner, record.id)
        if damage == "missing":
            # A legacy paused schedule has execution metadata but no accepted authority.
            paused = paused.model_copy(
                update={"schedule_ref": paused.schedule_ref + "legacy", "plan_ref": None}
            )
            await repo.save(owner, paused)
        elif damage == "revoked":
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.fulfilment_plans SET revoked_at=clock_timestamp() "
                    "WHERE owner_scope=%s AND plan_ref=%s",
                    (owner_scope(owner), plan.plan_ref),
                )
        elif damage == "expired":
            await asyncio.sleep(2.1)
        elif damage == "programme":
            service.research.program = service.research.program.model_copy(
                update={"approval_ref": "different"}
            )
        elif damage == "model":
            service.research.versions = service.research.versions.model_copy(
                update={"model": "gpt-6.2-sol"}
            )
        elif damage == "rights":

            async def denied(*args):
                return False

            service.research.available = denied
        with pytest.raises(ProductError):
            await service.control(owner, record.id, record.edit_token, "resume")
        assert (await repo.current(owner, record.id)).status == "PAUSED"
        assert await repo.due(owner, paused, plan.recurrence.starts_at) is None
        if damage not in {"programme", "rights", "model"}:
            with pytest.raises(ProductError):
                await repo.transition(owner, paused, "ACTIVE", "Invalid direct activation")

    run(exercise())


def test_plan_is_immutable_owner_scoped_and_does_not_store_semantic_or_source_prose():
    async def exercise():
        values, repo, schedule, plan, service = await service_fixture()
        db, owner, _, _, record, *_ = values
        other = Principal(user_id=owner.user_id, tenant_id="foreign")
        assert await repo.accepted_plan(other, schedule) is None
        assert (await repo.history(other, record.id))["plans"] == []
        with pytest.raises(ProductError):
            await service.control(other, record.id, record.edit_token, "resume")
        body = plan.model_dump(mode="json")
        assert (
            not {"strategy", "explanation", "limitations", "observations", "published_briefs"}
            & body.keys()
        )
        for statement in [
            'UPDATE pii.fulfilment_plans SET body=body||\'{"source_passage":"forbidden"}\'::jsonb '
            "WHERE owner_scope=%s AND plan_ref=%s",
            "DELETE FROM pii.fulfilment_plans WHERE owner_scope=%s AND plan_ref=%s",
        ]:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(statement, (owner_scope(owner), plan.plan_ref))
        await service.control(owner, record.id, record.edit_token, "pause")
        resumed = await service.control(owner, record.id, record.edit_token, "resume")
        assert resumed["status"] == "ACTIVE"

    run(exercise())
