"""Serialized schedule transitions and stable occurrence outbox on PostgreSQL."""

from datetime import datetime
from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.fulfilment import MonitoringSchedule
from pib.application.models import ProductError, TrackingRecord
from pib.core.fulfilment import occurrence_ref
from pib.identity.models import Principal


class PostgresMonitoring:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def attempt(
        self,
        principal: Principal,
        occurrence: str,
        expected_run_ref: str | None = None,
        expected_runtime_ref: str | None = None,
    ) -> bool:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "UPDATE pii.fulfilment_occurrences SET "
                    "attempts=attempts+1,updated_at=clock_timestamp(), "
                    "expected_run_ref=COALESCE(expected_run_ref,%s), "
                    "expected_runtime_ref=COALESCE(expected_runtime_ref,%s) "
                    "WHERE owner_scope=%s AND occurrence_ref=%s AND attempts<3 "
                    "AND status='DISPATCHING' AND (attempts=0 OR "
                    "updated_at<clock_timestamp()-interval '60 seconds') "
                    "RETURNING attempts",
                    (expected_run_ref, expected_runtime_ref, owner_scope(principal), occurrence),
                )
            ).fetchone()
        return row is not None

    async def records(self, after: str) -> tuple[TrackingRecord, ...]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT t.record FROM pii.tracking t JOIN pii.canonical_versions c "
                    "ON c.owner_scope=t.owner_scope "
                    "AND c.conversation_id=t.record->'start'->'input'->>'conversation_id' "
                    "AND c.version=(t.record->>'canonical_version')::int "
                    "WHERE t.removed_at IS NULL AND t.record->>'state'='saved' AND t.id>%s "
                    "AND c.body->'semantic_payload'->>'lifecycle' IN ('BOUNDED','RECURRING') "
                    "ORDER BY t.id LIMIT 25",
                    (after,),
                )
            ).fetchall()
        return tuple(TrackingRecord.model_validate(row["record"]) for row in rows)

    async def _lock(self, cx: Any, scope: str, identity: str, token: str) -> None:
        row = await (
            await cx.execute(
                "SELECT record FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (scope, identity),
            )
        ).fetchone()
        if row is None or row["record"]["edit_token"] != token or row["record"]["state"] != "saved":
            raise ProductError("CONFLICT")

    async def current(self, principal: Principal, identity: str) -> MonitoringSchedule | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT s.body FROM pii.fulfilment_schedules s JOIN pii.tracking t "
                    "ON t.owner_scope=s.owner_scope AND t.id=s.tracking_ref "
                    "WHERE s.owner_scope=%s AND s.tracking_ref=%s AND t.removed_at IS NULL "
                    "AND s.body->>'edit_token'=t.record->>'edit_token' "
                    "ORDER BY s.updated_at DESC,s.schedule_ref DESC LIMIT 1",
                    (owner_scope(principal), identity),
                )
            ).fetchone()
        return MonitoringSchedule.model_validate(row["body"]) if row else None

    async def _write(self, cx: Any, scope: str, schedule: MonitoringSchedule) -> None:
        await cx.execute(
            "INSERT INTO pii.fulfilment_schedules(owner_scope,tracking_ref,schedule_ref,body) "
            "VALUES(%s,%s,%s,%s) ON CONFLICT(owner_scope,schedule_ref) "
            "DO UPDATE SET body=EXCLUDED.body,updated_at=clock_timestamp()",
            (
                scope,
                schedule.tracking_ref,
                schedule.schedule_ref,
                Jsonb(schedule.model_dump(mode="json")),
            ),
        )

    async def save(self, principal: Principal, schedule: MonitoringSchedule) -> MonitoringSchedule:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            await self._lock(cx, scope, schedule.tracking_ref, schedule.edit_token)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.fulfilment_schedules WHERE owner_scope=%s "
                    "AND schedule_ref=%s FOR UPDATE",
                    (scope, schedule.schedule_ref),
                )
            ).fetchone()
            if row:
                current = MonitoringSchedule.model_validate(row["body"])
                # Assessment completion must never undo a concurrent lifecycle control.
                if current.status in {"PAUSED", "COMPLETED", "SUPERSEDED", "EXPIRED"}:
                    return current
                if current.status == "ACTIVE":
                    return current
                if current == schedule:
                    return current
            else:
                await cx.execute(
                    "UPDATE pii.fulfilment_schedules SET "
                    "body=jsonb_set(jsonb_set(body,'{status}','\"SUPERSEDED\"'), "
                    "'{reason}','\"A newer plan replaced this schedule.\"') "
                    "WHERE owner_scope=%s AND tracking_ref=%s AND body->>'status'<>'SUPERSEDED'",
                    (scope, schedule.tracking_ref),
                )
            await self._write(cx, scope, schedule)
        return schedule

    async def transition(
        self, principal: Principal, schedule: MonitoringSchedule, status: str, reason: str
    ) -> MonitoringSchedule:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            await self._lock(cx, scope, schedule.tracking_ref, schedule.edit_token)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.fulfilment_schedules WHERE owner_scope=%s "
                    "AND schedule_ref=%s FOR UPDATE",
                    (scope, schedule.schedule_ref),
                )
            ).fetchone()
            if row is None or MonitoringSchedule.model_validate(row["body"]) != schedule:
                raise ProductError("CONFLICT")
            changed = MonitoringSchedule.model_validate(
                {**schedule.model_dump(), "status": status, "reason": reason}
            )
            if status == "ASSESSING" and schedule.status in {"PAUSED", "COMPLETED", "BLOCKED"}:
                changed = changed.model_copy(
                    update={
                        "assessment_generation": schedule.assessment_generation + 1,
                        "plan_run_ref": None,
                    }
                )
            if changed == schedule:
                return schedule
            await self._write(cx, scope, changed)
        return changed

    async def due(
        self, principal: Principal, schedule: MonitoringSchedule, now: datetime
    ) -> dict[str, Any] | None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            await self._lock(cx, scope, schedule.tracking_ref, schedule.edit_token)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.fulfilment_schedules WHERE owner_scope=%s "
                    "AND schedule_ref=%s FOR UPDATE",
                    (scope, schedule.schedule_ref),
                )
            ).fetchone()
            current = MonitoringSchedule.model_validate(row["body"]) if row else None
            if (
                current is None
                or current.status not in {"ACTIVE", "EXPIRED"}
                or current.recurrence is None
            ):
                return None
            # Recover unfinished acknowledgements and observe actual Runtime completion.
            pending = await (
                await cx.execute(
                    "SELECT * FROM pii.fulfilment_occurrences WHERE owner_scope=%s "
                    "AND schedule_ref=%s "
                    "AND status IN ('DISPATCHING','RUNNING') ORDER BY due_at LIMIT 1 FOR UPDATE",
                    (scope, current.schedule_ref),
                )
            ).fetchone()
            if pending:
                return dict(pending)
            due, recurrence = current.next_due, current.recurrence
            if due is None:
                if (
                    current.recurrence.expires_at is not None
                    and current.recurrence.expires_at <= now
                ):
                    await self._write(cx, scope, current.model_copy(update={"status": "EXPIRED"}))
                return None
            # Bounded catch-up records; no expensive backlog. Next sweep continues if necessary.
            for _ in range(512):
                if due > now:
                    break
                following = recurrence.next_after(due)
                missed = following is not None and following <= now
                expired = recurrence.expires_at is not None and now >= recurrence.expires_at
                ref = occurrence_ref(current.schedule_ref, due)
                status = "MISSED" if missed or expired else "DISPATCHING"
                await cx.execute(
                    "INSERT INTO "
                    "pii.fulfilment_occurrences(owner_scope,schedule_ref,occurrence_ref,"
                    "due_at,status,decision) "
                    "VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (
                        scope,
                        current.schedule_ref,
                        ref,
                        due,
                        status,
                        "Older missed occurrence; no backlog execution."
                        if status == "MISSED"
                        else "Latest eligible occurrence.",
                    ),
                )
                current = current.model_copy(
                    update={"next_due": following, "status": "EXPIRED" if expired else "ACTIVE"}
                )
                await self._write(cx, scope, current)
                if status == "DISPATCHING":
                    return {"occurrence_ref": ref, "due_at": due, "status": status}
                if following is None:
                    break
                due = following
        return None

    async def outcome(
        self,
        principal: Principal,
        occurrence: str,
        status: str,
        decision: str,
        run_ref: str | None = None,
    ) -> None:
        async with self.database.transaction() as cx:
            await cx.execute(
                "UPDATE pii.fulfilment_occurrences SET "
                "status=%s,decision=%s,run_ref=COALESCE(run_ref,%s),updated_at=clock_timestamp() "
                "WHERE owner_scope=%s AND occurrence_ref=%s AND status IN "
                "('DISPATCHING','RUNNING')",
                (status, decision, run_ref, owner_scope(principal), occurrence),
            )

    async def history(
        self, principal: Principal, identity: str, *, before: str | None = None
    ) -> dict[str, Any]:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            occurrences = await (
                await cx.execute(
                    "SELECT "
                    "o.occurrence_ref,o.schedule_ref,o.due_at,o.status,"
                    "COALESCE(o.run_ref,r.run_ref) AS run_ref,o.expected_run_ref, "
                    "o.expected_runtime_ref, "
                    "o.decision,o.attempts,b.brief_ref "
                    "FROM pii.fulfilment_occurrences o JOIN "
                    "pii.fulfilment_schedules s USING(owner_scope,schedule_ref) "
                    "LEFT JOIN pii.research_runs r ON r.owner_scope=o.owner_scope "
                    "AND r.run_ref=o.expected_run_ref AND r.tracking_ref=s.tracking_ref "
                    "LEFT JOIN pii.final_briefs b ON b.owner_scope=o.owner_scope "
                    "AND b.run_ref=COALESCE(o.run_ref,r.run_ref) AND b.tracking_ref=s.tracking_ref "
                    "WHERE s.owner_scope=%s AND s.tracking_ref=%s "
                    "AND (%s::text IS NULL OR (o.due_at,o.occurrence_ref)<("
                    "SELECT c.due_at,c.occurrence_ref FROM pii.fulfilment_occurrences c "
                    "JOIN pii.fulfilment_schedules v USING(owner_scope,schedule_ref) "
                    "WHERE c.owner_scope=%s AND v.tracking_ref=%s AND c.occurrence_ref=%s)) "
                    "ORDER BY o.due_at DESC,o.occurrence_ref DESC LIMIT 101",
                    (scope, identity, before, scope, identity, before),
                )
            ).fetchall()
            versions = await (
                await cx.execute(
                    "SELECT body FROM pii.fulfilment_schedules WHERE owner_scope=%s "
                    "AND tracking_ref=%s "
                    "ORDER BY updated_at DESC LIMIT 20",
                    (scope, identity),
                )
            ).fetchall()
            transitions = await (
                await cx.execute(
                    "SELECT h.status,h.reason,h.occurred_at,h.schedule_ref FROM "
                    "pii.fulfilment_transitions h "
                    "JOIN pii.fulfilment_schedules s USING(owner_scope,schedule_ref) "
                    "WHERE s.owner_scope=%s AND s.tracking_ref=%s ORDER BY "
                    "h.sequence DESC LIMIT 100",
                    (scope, identity),
                )
            ).fetchall()
            plans = await (
                await cx.execute(
                    "SELECT e.run_ref,e.body FROM pii.research_events e "
                    "JOIN pii.research_runs r USING(owner_scope,run_ref) "
                    "WHERE r.owner_scope=%s AND r.tracking_ref=%s "
                    "AND r.expires_at>clock_timestamp() AND e.body->>'kind'='fulfilment.assessed' "
                    "ORDER BY e.sequence DESC LIMIT 20",
                    (scope, identity),
                )
            ).fetchall()
        return {
            "occurrences": [{**r, "due_at": r["due_at"].isoformat()} for r in occurrences[:100]],
            "next_cursor": occurrences[99]["occurrence_ref"] if len(occurrences) > 100 else None,
            "versions": [r["body"] for r in versions],
            "plans": [{"run_ref": r["run_ref"], **r["body"]} for r in plans],
            "transitions": [
                {**r, "occurred_at": r["occurred_at"].isoformat()} for r in transitions
            ],
        }
