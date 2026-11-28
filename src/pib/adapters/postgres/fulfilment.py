"""Serialized schedule transitions and stable occurrence outbox on PostgreSQL."""

from datetime import datetime
from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.application.fulfilment import MonitoringSchedule
from pib.application.models import ProductError, TrackingRecord
from pib.core.fulfilment import (
    DEMO_FULFILMENT_VERSION,
    AcceptedFulfilmentPlan,
    fulfilment_proposal_type,
    occurrence_ref,
)
from pib.identity.models import Principal
from pib.runtime.policy import fingerprint


class PostgresMonitoring:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def accepted_plan(
        self, principal: Principal, schedule: MonitoringSchedule
    ) -> AcceptedFulfilmentPlan | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT p.body,p.fingerprint FROM pii.fulfilment_plans p "
                    "JOIN pii.fulfilment_schedules s USING(owner_scope,schedule_ref) "
                    "JOIN pii.tracking t ON t.owner_scope=s.owner_scope AND t.id=s.tracking_ref "
                    "WHERE p.owner_scope=%s AND p.plan_ref=%s AND s.schedule_ref=%s "
                    "AND t.removed_at IS NULL AND t.record->>'state'='saved' "
                    "AND s.body->>'edit_token'=t.record->>'edit_token' "
                    "AND pii.fulfilment_plan_valid(s.owner_scope,s.body)",
                    (owner_scope(principal), schedule.plan_ref, schedule.schedule_ref),
                )
            ).fetchone()
        if row is None:
            return None
        try:
            plan = AcceptedFulfilmentPlan.model_validate(row["body"])
        except ValueError:
            return None
        if fingerprint(plan.model_dump(mode="json")) != row["fingerprint"] or (
            schedule.recurrence is None
            or plan.recurrence.model_dump() != schedule.recurrence.model_dump()
            or plan.tracking_ref != schedule.tracking_ref
            or plan.proposal_fingerprint != schedule.plan_fingerprint
            or plan.planning_run_ref != schedule.plan_run_ref
            or plan.canonical_ref != schedule.canonical_ref
            or plan.canonical_version != schedule.canonical_version
            or plan.edit_token != schedule.edit_token
            or plan.configuration_ref != (schedule.configuration_ref or schedule.schedule_ref)
        ):
            return None
        return plan

    async def accept_plan(
        self, principal: Principal, schedule: MonitoringSchedule, plan: AcceptedFulfilmentPlan
    ) -> MonitoringSchedule:
        plan = AcceptedFulfilmentPlan.model_validate_json(plan.model_dump_json())
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            if (
                schedule.status in {"ACTIVE", "ASSESSING"}
                and not (
                    await PostgresCapabilities.in_transaction(cx, fence=True)
                ).enable_recurring_monitoring
            ):
                raise ProductError("RECURRING_MONITORING_DISABLED")
            await self._lock(cx, scope, schedule.tracking_ref, schedule.edit_token)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.fulfilment_schedules WHERE owner_scope=%s "
                    "AND schedule_ref=%s FOR UPDATE",
                    (scope, schedule.schedule_ref),
                )
            ).fetchone()
            if row is None:
                raise ProductError("CONFLICT")
            current = MonitoringSchedule.model_validate(row["body"])
            if current.status not in {"ASSESSING", "BLOCKED"}:
                return current
            event = await (
                await cx.execute(
                    "SELECT e.body,l.body->'start'->'versions' AS versions "
                    "FROM pii.research_events e JOIN pii.research_launches l "
                    "USING(owner_scope,run_ref) JOIN pii.research_runs r "
                    "USING(owner_scope,run_ref) "
                    "JOIN pii.runs x ON x.run_id=r.runtime_run_ref AND x.owner_scope=r.owner_scope "
                    "WHERE e.owner_scope=%s AND e.run_ref=%s AND r.tracking_ref=%s "
                    "AND l.program_ref=%s AND r.revoked_at IS NULL "
                    "AND r.expires_at>clock_timestamp() "
                    "AND x.status='COMPLETED' AND e.body->>'kind'='fulfilment.assessed' "
                    "AND l.body->'start'->'input'->>'execution_key'=%s",
                    (
                        scope,
                        plan.planning_run_ref,
                        schedule.tracking_ref,
                        plan.program_ref,
                        schedule.schedule_ref + ":plan:" + str(current.assessment_generation),
                    ),
                )
            ).fetchone()
            if (
                event is None
                or fingerprint(event["body"]["data"]["proposal"]) != plan.proposal_fingerprint
                or fingerprint(event["versions"]) != plan.research_versions_fingerprint
                or plan.proposal_fingerprint != schedule.plan_fingerprint
                or plan.plan_ref != schedule.plan_ref
                or plan.schedule_ref != schedule.schedule_ref
                or plan.tracking_ref != schedule.tracking_ref
                or schedule.version != current.version
            ):
                raise ProductError("CONFLICT")
            data = event["body"]["data"]
            if (
                current.version == DEMO_FULFILMENT_VERSION
                and data.get("version") != current.version
            ):
                raise ProductError("CONFLICT")
            proposal = fulfilment_proposal_type(current.version).model_validate(data["proposal"])
            if (
                proposal.assessment != "FEASIBLE"
                or proposal.recurrence is None
                or proposal.recurrence.model_dump() != plan.recurrence.model_dump()
                or proposal.required_capabilities != plan.required_capabilities
                or proposal.basis_refs != plan.basis_refs
            ):
                raise ProductError("CONFLICT")
            await cx.execute(
                "INSERT INTO pii.fulfilment_plans"
                "(owner_scope,schedule_ref,plan_ref,body,fingerprint) "
                "VALUES(%s,%s,%s,%s,%s)",
                (
                    scope,
                    plan.schedule_ref,
                    plan.plan_ref,
                    Jsonb(plan.model_dump(mode="json")),
                    fingerprint(plan.model_dump(mode="json")),
                ),
            )
            await self._write(cx, scope, schedule)
        return schedule

    async def attempt(
        self,
        principal: Principal,
        occurrence: str,
        expected_run_ref: str | None = None,
        expected_runtime_ref: str | None = None,
    ) -> bool:
        async with self.database.transaction() as cx:
            if not (
                await PostgresCapabilities.in_transaction(cx, fence=True)
            ).enable_recurring_monitoring:
                return False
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
            if (
                schedule.status in {"ACTIVE", "ASSESSING"}
                and not (
                    await PostgresCapabilities.in_transaction(cx, fence=True)
                ).enable_recurring_monitoring
            ):
                raise ProductError("RECURRING_MONITORING_DISABLED")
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
        if status == "ACTIVE" and await self.accepted_plan(principal, schedule) is None:
            raise ProductError("CONFLICT")
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            if (
                status in {"ACTIVE", "ASSESSING"}
                and not (
                    await PostgresCapabilities.in_transaction(cx, fence=True)
                ).enable_recurring_monitoring
            ):
                raise ProductError("RECURRING_MONITORING_DISABLED")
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
            if not (
                await PostgresCapabilities.in_transaction(cx, fence=True)
            ).enable_recurring_monitoring:
                return None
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
            if current.status == "ACTIVE" and await self.accepted_plan(principal, current) is None:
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
                    "SELECT p.body,p.revoked_at FROM pii.fulfilment_plans p "
                    "JOIN pii.fulfilment_schedules s USING(owner_scope,schedule_ref) "
                    "WHERE p.owner_scope=%s AND s.tracking_ref=%s "
                    "ORDER BY p.body->>'accepted_at' DESC LIMIT 20",
                    (scope, identity),
                )
            ).fetchall()
        return {
            "occurrences": [{**r, "due_at": r["due_at"].isoformat()} for r in occurrences[:100]],
            "next_cursor": occurrences[99]["occurrence_ref"] if len(occurrences) > 100 else None,
            "versions": [r["body"] for r in versions],
            "plans": [
                {
                    "run_ref": r["body"]["planning_run_ref"],
                    "data": {"version": r["body"]["version"], "accepted_plan": r["body"]},
                    "revoked_at": r["revoked_at"].isoformat() if r["revoked_at"] else None,
                }
                for r in plans
            ],
            "transitions": [
                {**r, "occurred_at": r["occurred_at"].isoformat()} for r in transitions
            ],
        }
