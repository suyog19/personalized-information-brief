"""Private DEV diagnostic sink. Never participates in model accounting transactions."""

import base64
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research_content import (
    SourceCheck,
    inspection_permit,
    require_source_storage,
)
from pib.application.models import ProductError
from pib.application.provider_administration import is_admin
from pib.core.errors import PortError
from pib.core.research import SourceObservation
from pib.identity.models import Principal
from pib.memory.source_passages import contains_source_passage, restricted_passages
from pib.model.execution_trace import Invocation
from pib.persistence.research_execution import SourcePermit
from pib.tools.research import InspectionResult


class PostgresExecutionTrace:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.source_check: SourceCheck | None = None
        self.private_check: Callable[[Principal, str], Awaitable[None]] | None = None
        self.restore_check: Callable[[], Awaitable[bool]] | None = None
        self.on_toggle: Callable[[bool], None] | None = None

    async def enabled(self) -> bool:
        async with self.database.transaction() as cx:
            row = await (await cx.execute("SELECT enabled FROM pii.llm_trace_settings")).fetchone()
            if row is None:
                raise ProductError("UNAVAILABLE")
            return bool(row["enabled"])

    async def settings(self, principal: Principal, patch: dict[str, Any] | None = None) -> Any:
        self.authorize(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute("SELECT enabled,version FROM pii.llm_trace_settings FOR UPDATE")
            ).fetchone()
            if row is None:
                raise ProductError("UNAVAILABLE")
            if patch is not None:
                if (
                    set(patch) != {"enabled", "expected_version"}
                    or type(patch["enabled"]) is not bool
                ):
                    raise ProductError("INVALID_REQUEST")
                if type(patch["expected_version"]) is not int:
                    raise ProductError("INVALID_REQUEST")
                if patch["expected_version"] != row["version"]:
                    raise ProductError("CONFLICT")
                row = {"enabled": patch["enabled"], "version": row["version"] + 1}
                await cx.execute(
                    "UPDATE pii.llm_trace_settings SET enabled=%s,version=%s",
                    (row["enabled"], row["version"]),
                )
                await cx.execute(
                    "INSERT INTO pii.llm_trace_setting_audit(version,actor,tenant_id,enabled) "
                    "VALUES(%s,%s,%s,%s)",
                    (row["version"], principal.user_id, principal.tenant_id, row["enabled"]),
                )
        if patch is not None and self.on_toggle is not None:
            self.on_toggle(bool(row["enabled"]))
        return row

    @staticmethod
    def authorize(principal: Principal) -> None:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")

    async def _private_preflight(self, row: dict[str, Any]) -> set[str]:
        # Platform authorization may perform network I/O. Never hold lifecycle
        # locks while waiting; the locked fence below rechecks the dependency set.
        async with self.database.transaction() as cx:
            bindings = await (
                await cx.execute(
                    "SELECT b.run_ref FROM pii.personal_research_bindings b "
                    "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) "
                    "WHERE b.owner_scope=%s",
                    (row["trace_id"], row["owner_scope"]),
                )
            ).fetchall()
        authorized: set[str] = set()
        if self.private_check is not None:
            for binding in bindings:
                try:
                    await self.private_check(
                        Principal.model_validate(row["principal"]), binding["run_ref"]
                    )
                    authorized.add(binding["run_ref"])
                except PortError:
                    pass
        return authorized

    async def _allowed(
        self,
        cx: Any,
        row: dict[str, Any],
        *,
        historical: bool,
        private_refs: set[str],
        restored: bool,
    ) -> bool:
        if not restored:
            return False
        live = await (
            await cx.execute("SELECT pii.llm_trace_live(%s) AS live", (row["trace_id"],))
        ).fetchone()
        if not live or not live["live"]:
            return False
        dependencies = await (
            await cx.execute(
                "SELECT run_ref FROM pii.llm_trace_dependencies(%s)", (row["trace_id"],)
            )
        ).fetchall()
        for dependency in dependencies:
            run_ref = dependency["run_ref"]
            principal = Principal.model_validate(row["principal"])
            try:
                await require_source_storage(
                    cx,
                    principal,
                    run_ref=run_ref,
                    source_check=self.source_check,
                    historical=historical,
                )
                personal = await (
                    await cx.execute(
                        "SELECT EXISTS(SELECT 1 FROM pii.personal_research_bindings "
                        "WHERE owner_scope=%s AND run_ref=%s) AS present",
                        (row["owner_scope"], run_ref),
                    )
                ).fetchone()
                if personal and personal["present"]:
                    if run_ref not in private_refs:
                        return False
            except PortError:
                return False
        return True

    async def _lock_lifecycle(self, cx: Any, row: dict[str, Any]) -> None:
        scope, identity = row["owner_scope"], row["trace_id"]
        await cx.execute(
            "SELECT k.id FROM pii.tracking k WHERE k.owner_scope=%s AND "
            "(k.id=%s OR k.id IN (SELECT r.tracking_ref FROM pii.research_runs r "
            "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) WHERE r.owner_scope=%s)) "
            "ORDER BY k.id FOR SHARE",
            (scope, row["tracking_ref"], identity, scope),
        )
        await cx.execute(
            "SELECT r.run_ref FROM pii.research_runs r WHERE r.owner_scope=%s "
            "AND r.run_ref IN (SELECT run_ref FROM pii.llm_trace_dependencies(%s)) "
            "ORDER BY r.run_ref FOR SHARE",
            (scope, identity),
        )
        await cx.execute(
            "SELECT r.run_id FROM pii.runs r WHERE r.owner_scope=%s AND (r.run_id=%s "
            "OR r.run_id IN (SELECT s.runtime_run_ref FROM pii.research_runs s "
            "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) WHERE s.owner_scope=%s)) "
            "ORDER BY r.run_id FOR SHARE",
            (scope, row["runtime_run_ref"], identity, scope),
        )
        await cx.execute(
            "SELECT 1 FROM pii.user_knowledge_generations WHERE owner_scope=%s FOR SHARE",
            (scope,),
        )
        await cx.execute(
            "SELECT 1 FROM pii.user_knowledge_controls WHERE owner_scope=%s FOR SHARE",
            (scope,),
        )

    async def record(self, invocation: Invocation, event: dict[str, Any]) -> None:
        scope = owner_scope(invocation.principal)
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout='750ms'")
            await cx.execute(
                "INSERT INTO pii.llm_trace_invocations(trace_id,owner_scope,principal,"
                "runtime_run_ref,conversation_id,tracking_ref,research_run_ref,operation_ref,"
                "prompt_version,schema_version,request_fingerprint,generation,controls_revision,"
                "restore_epoch,versions,execution_kind) "
                "SELECT %s,%s,%s,%s,%s,COALESCE(r.tracking_ref,"
                "pii.llm_trace_tracking(%s,%s),k.id),r.run_ref,%s,%s,%s,%s,"
                "g.generation,c.revision,(SELECT epoch FROM pii.knowledge_restore_gate),%s,%s "
                "FROM (SELECT 1) seed "
                "LEFT JOIN pii.research_runs r ON r.owner_scope=%s AND r.runtime_run_ref=%s "
                "LEFT JOIN pii.tracking k ON k.owner_scope=%s AND "
                "k.id=%s "
                "LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=%s "
                "LEFT JOIN pii.user_knowledge_controls c ON c.owner_scope=%s "
                "ON CONFLICT DO NOTHING",
                (
                    invocation.trace_id,
                    scope,
                    Jsonb(invocation.principal.model_dump(mode="json")),
                    invocation.run_id,
                    invocation.conversation_id,
                    scope,
                    invocation.run_id,
                    invocation.operation_ref,
                    invocation.prompt_version,
                    invocation.schema_version,
                    invocation.fingerprint,
                    Jsonb(invocation.versions),
                    invocation.execution_kind,
                    scope,
                    invocation.run_id,
                    scope,
                    invocation.tracking_ref,
                    scope,
                    scope,
                ),
            )
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.llm_trace_invocations WHERE trace_id=%s",
                    (invocation.trace_id,),
                )
            ).fetchone()
            assert row is not None
            await cx.execute(
                "INSERT INTO pii.llm_trace_dependency_refs(trace_id,run_ref) "
                "SELECT %s,run_ref FROM pii.llm_trace_dependencies(%s) ON CONFLICT DO NOTHING",
                (invocation.trace_id, invocation.trace_id),
            )
            await cx.execute(
                "INSERT INTO pii.llm_trace_evidence_refs(trace_id,kind,evidence_ref) "
                "SELECT %s,kind,evidence_ref FROM pii.llm_trace_evidence_dependencies(%s) "
                "ON CONFLICT DO NOTHING",
                (invocation.trace_id, invocation.trace_id),
            )
        private_refs = await self._private_preflight(row) if event.get("artifact") else set()
        restored = row["generation"] is None or (
            self.restore_check is not None and await self.restore_check()
        )
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout='750ms'")
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))", (scope,)
            )
            await cx.execute("SELECT 1 FROM pii.knowledge_restore_gate FOR SHARE")
            await self._lock_lifecycle(cx, row)
            metadata = {k: v for k, v in event.items() if k != "artifact"}
            raw = event.get("artifact")
            if (
                raw is not None
                and invocation.tracking_ref is not None
                and invocation.tracking_ref != row["tracking_ref"]
            ):
                metadata["capture_status"] = "WITHHELD_BY_POLICY"
                metadata["capture_reason"] = "CORRELATION_DENIED"
                raw = None
            if raw is not None and any(
                expected != row["generation"] for expected in invocation.expected_generations
            ):
                metadata["capture_status"] = "WITHHELD_BY_POLICY"
                metadata["capture_reason"] = "STALE_GENERATION"
                raw = None
            if raw is not None:
                setting = await (
                    await cx.execute("SELECT enabled FROM pii.llm_trace_settings FOR SHARE")
                ).fetchone()
                if not setting or not setting["enabled"]:
                    metadata["capture_status"] = "DISABLED"
                    raw = None
            if raw is not None and not await self._allowed(
                cx, row, historical=False, private_refs=private_refs, restored=restored
            ):
                metadata["capture_status"] = "WITHHELD_BY_POLICY"
                metadata["capture_reason"] = "RETENTION_AUTHORITY_UNAVAILABLE"
                raw = None
            inserted = await (
                await cx.execute(
                    "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                    "VALUES(%s,%s,%s,%s) RETURNING id",
                    (invocation.trace_id, invocation.attempt, Jsonb(metadata), event["at"]),
                )
            ).fetchone()
            if raw is not None:
                assert inserted is not None
                await cx.execute(
                    "INSERT INTO pii.llm_trace_payloads(event_id,body) VALUES(%s,%s)",
                    (inserted["id"], raw),
                )

    async def _financial(self, cx: Any, scope: str, filters: dict[str, str]) -> dict[str, Any]:
        """Read current authoritative receipts/ledger; never settle or release money."""
        query = (
            "WITH receipts AS (SELECT r.run_id,o.operation_ref,o.fingerprint,"
            "o.record->>'status' AS status,(o.record->>'attempt_count')::integer AS attempts,"
            "o.record->'attribution'->>'financial_outcome' AS financial_outcome,"
            "o.record->'attribution'->>'model_execution_phase' AS execution_phase,"
            "(o.record->'attribution'->>'cost_reservation')::double precision AS "
            "reservation_ceiling_usd,"
            "(o.record->'usage'->>'cost_usd')::double precision AS "
            "latest_attempt_settled_accounting_usd,"
            "b.operation_ref IS NOT NULL AS has_research_ledger,"
            "s.run_ref IS NOT NULL AS research_funding_expected,"
            "b.fingerprint=o.fingerprint AS funding_receipt_matches,"
            "b.reserved_usd::double precision AS research_reserved_ceiling_usd,"
            "b.actual_usd::double precision AS research_settled_accounting_usd "
            "FROM pii.operations o JOIN pii.runs r ON r.run_id=o.run_id "
            "LEFT JOIN pii.research_runs s ON s.runtime_run_ref=r.run_id AND "
            "s.owner_scope=r.owner_scope "
            "LEFT JOIN pii.research_launches l ON l.owner_scope=s.owner_scope AND "
            "l.run_ref=s.run_ref "
            "LEFT JOIN pii.research_budget_operations b ON b.owner_scope=s.owner_scope "
            "AND b.run_ref=s.run_ref AND b.operation_ref=o.operation_ref AND "
            "b.program_ref=l.program_ref "
            "WHERE r.owner_scope=%s AND o.record->>'kind'='MODEL' "
            "AND (%s='' OR r.run_id=%s OR s.run_ref=%s) "
            "AND (%s='' OR COALESCE(s.tracking_ref,"
            "pii.llm_trace_tracking(r.owner_scope,r.run_id))=%s)), financial AS (SELECT *,"
            "CASE WHEN research_funding_expected AND (NOT has_research_ledger "
            "OR funding_receipt_matches IS NOT TRUE) THEN NULL "
            "WHEN has_research_ledger AND funding_receipt_matches THEN "
            "CASE WHEN research_settled_accounting_usd IS NULL THEN research_reserved_ceiling_usd "
            "ELSE 0.0 END WHEN status IN ('STARTED','DEFERRED') OR financial_outcome='UNRESOLVED' "
            "THEN reservation_ceiling_usd WHEN latest_attempt_settled_accounting_usd IS NOT NULL "
            "OR status='SUCCEEDED' OR financial_outcome IN ('RECORDED','NOT_DISPATCHED') THEN 0.0 "
            "ELSE NULL END AS currently_reserved_usd,"
            "CASE WHEN research_funding_expected AND (NOT has_research_ledger "
            "OR funding_receipt_matches IS NOT TRUE) THEN NULL "
            "WHEN financial_outcome='NOT_DISPATCHED' THEN 0.0 "
            "WHEN has_research_ledger AND funding_receipt_matches THEN "
            "CASE WHEN research_settled_accounting_usd IS NULL THEN research_reserved_ceiling_usd "
            "ELSE 0.0 END WHEN status='STARTED' OR financial_outcome='UNRESOLVED' "
            "OR (status='FAILED' AND latest_attempt_settled_accounting_usd IS NULL) "
            "THEN reservation_ceiling_usd ELSE 0.0 END AS unresolved_reservation_ceiling_usd "
            "FROM receipts) "
        )
        params = (
            scope,
            filters.get("run", ""),
            filters.get("run", ""),
            filters.get("run", ""),
            filters.get("tracking", ""),
            filters.get("tracking", ""),
        )
        operations = await (
            await cx.execute(
                query + "SELECT * FROM financial ORDER BY run_id,operation_ref LIMIT 101",
                params,
            )
        ).fetchall()
        summary = await (
            await cx.execute(
                query + "SELECT count(*) AS logical_model_operations,"
                "sum(currently_reserved_usd) AS known_currently_reserved_usd,"
                "count(*) FILTER(WHERE currently_reserved_usd IS NULL) AS "
                "unknown_reserved_operations,"
                "sum(unresolved_reservation_ceiling_usd) AS "
                "known_unresolved_reservation_ceiling_usd,"
                "count(*) FILTER(WHERE unresolved_reservation_ceiling_usd IS NULL) "
                "AS unknown_unresolved_ceiling_operations,"
                "sum(research_settled_accounting_usd) AS research_ledger_settled_accounting_usd "
                "FROM financial",
                params,
            )
        ).fetchone()
        research_ledger = await (
            await cx.execute(
                "SELECT count(*) AS model_and_tool_reservations,"
                "sum(b.actual_usd)::double precision AS known_settled_accounting_usd,"
                "sum(b.reserved_usd) FILTER(WHERE b.actual_usd IS NULL)::double precision "
                "AS held_reservation_ceiling_usd,"
                "count(*) FILTER(WHERE b.actual_usd IS NULL) AS unsettled_reservations "
                "FROM pii.research_budget_operations b JOIN pii.research_runs r "
                "ON r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref "
                "JOIN pii.research_launches l ON l.owner_scope=r.owner_scope AND "
                "l.run_ref=r.run_ref "
                "AND l.program_ref=b.program_ref WHERE b.owner_scope=%s "
                "AND (%s='' OR r.runtime_run_ref=%s OR r.run_ref=%s) AND (%s='' OR "
                "r.tracking_ref=%s)",
                params,
            )
        ).fetchone()
        return {
            "operations": operations[:100],
            "more_operations": len(operations) > 100,
            "summary": summary,
            "basis": "CURRENT_RUNTIME_AND_RESEARCH_LEDGER",
            "actual_provider_billed_usd": None,
            "research_run_ledger_including_tools": research_ledger,
        }

    async def index(self, principal: Principal, filters: dict[str, str]) -> dict[str, Any]:
        self.authorize(principal)
        if set(filters) - {"run", "tracking", "after"} or any(
            len(v) > 240 for v in filters.values()
        ):
            raise ProductError("INVALID_REQUEST")
        try:
            cursor = filters.get("after", "")
            after_time, after = datetime(1970, 1, 1, tzinfo=UTC), 0
            if cursor:
                timestamp, identity = cursor.rsplit("|", 1)
                after_time, after = datetime.fromisoformat(timestamp), int(identity)
                if after_time.tzinfo is None or not 0 <= after < 2**63:
                    raise ValueError()
        except ValueError:
            raise ProductError("INVALID_REQUEST") from None
        async with self.database.transaction() as cx:
            await cx.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            rows = await (
                await cx.execute(
                    "SELECT e.id,e.attempt,e.event,t.trace_id,t.runtime_run_ref,t.research_run_ref,"
                    "t.tracking_ref,t.operation_ref,t.prompt_version,t.schema_version,"
                    "t.request_fingerprint,t.versions,t.execution_kind,t.conversation_id "
                    "FROM pii.llm_trace_events e "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE t.owner_scope=%s AND (e.occurred_at,e.id)>(%s,%s) "
                    "AND (%s='' OR t.runtime_run_ref=%s OR t.research_run_ref=%s) "
                    "AND (%s='' OR t.tracking_ref=%s) ORDER BY e.occurred_at,e.id LIMIT 101",
                    (
                        owner_scope(principal),
                        after_time,
                        after,
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("tracking", ""),
                        filters.get("tracking", ""),
                    ),
                )
            ).fetchall()
            totals = await (
                await cx.execute(
                    "SELECT count(*) FILTER(WHERE e.event->>'event'='REQUEST') "
                    "AS provider_attempts, "
                    "count(*) FILTER(WHERE e.event->>'event'='REPLAYED') AS receipt_reuses, "
                    "sum((e.event->'provider_usage'->>'input_tokens')::bigint) "
                    "FILTER(WHERE e.event->>'event'='RESPONSE') AS known_provider_input_tokens, "
                    "sum((e.event->'provider_usage'->>'output_tokens')::bigint) "
                    "FILTER(WHERE e.event->>'event'='RESPONSE') AS known_provider_output_tokens, "
                    "sum((e.event->'provider_usage'->>'reasoning_tokens')::bigint) "
                    "FILTER(WHERE e.event->>'event'='RESPONSE') AS known_reasoning_tokens, "
                    "sum(COALESCE((e.event->'provider_usage'->>'cache_read_input_tokens')::bigint,"
                    "(e.event->'provider_usage'->>'cached_tokens')::bigint)) "
                    "FILTER(WHERE e.event->>'event'='RESPONSE') AS known_cache_read_tokens, "
                    "sum((e.event->'provider_usage'->>'cache_creation_input_tokens')::bigint) "
                    "FILTER(WHERE e.event->>'event'='RESPONSE') AS known_cache_write_tokens, "
                    "sum((e.event->>'reserved_usd')::double precision) "
                    "FILTER(WHERE e.event->>'event'='ATTEMPT_STARTED') "
                    "AS admitted_reservations_usd, "
                    "sum((e.event->'usage'->>'cost_usd')::double precision) "
                    "FILTER(WHERE e.event->>'event'='PROVIDER_RETURNED') "
                    "AS known_tariff_estimates_usd, "
                    "sum((e.event->>'settled_accounting_usd')::double precision) "
                    "FILTER(WHERE e.event->>'event'='ACCOUNTED') AS known_settled_accounting_usd, "
                    "NULL::double precision AS actual_provider_billed_usd, "
                    "count(*) FILTER(WHERE e.event->>'financial_outcome'='UNRESOLVED' "
                    "OR e.event->>'financial_exposure'='UNKNOWN') AS unknown_exposure_events "
                    "FROM pii.llm_trace_events e JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE t.owner_scope=%s AND (%s='' OR t.runtime_run_ref=%s "
                    "OR t.research_run_ref=%s) AND (%s='' OR t.tracking_ref=%s)",
                    (
                        owner_scope(principal),
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("tracking", ""),
                        filters.get("tracking", ""),
                    ),
                )
            ).fetchone()
            gaps = await (
                await cx.execute(
                    "SELECT r.run_id AS runtime_run_ref,o.operation_ref,"
                    "'RAW_CAPTURE_UNAVAILABLE' AS status FROM pii.operations o "
                    "JOIN pii.runs r ON r.run_id=o.run_id "
                    "LEFT JOIN pii.research_runs s ON s.runtime_run_ref=r.run_id "
                    "AND s.owner_scope=r.owner_scope "
                    "WHERE r.owner_scope=%s AND o.record->>'kind'='MODEL' "
                    "AND (%s='' OR r.run_id=%s OR s.run_ref=%s) "
                    "AND (%s='' OR COALESCE(s.tracking_ref,"
                    "pii.llm_trace_tracking(r.owner_scope,r.run_id))=%s) "
                    "AND NOT EXISTS(SELECT 1 FROM pii.llm_trace_invocations t "
                    "WHERE t.owner_scope=r.owner_scope AND t.runtime_run_ref=r.run_id "
                    "AND t.operation_ref=o.operation_ref AND (EXISTS("
                    "SELECT 1 FROM pii.llm_trace_events denied WHERE denied.trace_id=t.trace_id "
                    "AND denied.attempt=(o.record->>'attempt_count')::integer "
                    "AND denied.event->>'execution_phase'='BEFORE_DISPATCH') OR (EXISTS("
                    "SELECT 1 FROM pii.llm_trace_events sent WHERE sent.trace_id=t.trace_id "
                    "AND sent.attempt=(o.record->>'attempt_count')::integer "
                    "AND sent.event->>'event'='REQUEST') "
                    "AND EXISTS(SELECT 1 FROM pii.llm_trace_events received "
                    "WHERE received.trace_id=t.trace_id "
                    "AND received.attempt=(o.record->>'attempt_count')::integer "
                    "AND received.event->>'event' IN ('RESPONSE','NO_RESPONSE_RECEIVED'))))) "
                    "ORDER BY r.run_id,o.operation_ref LIMIT 101",
                    (
                        owner_scope(principal),
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("run", ""),
                        filters.get("tracking", ""),
                        filters.get("tracking", ""),
                    ),
                )
            ).fetchall()
            financial = await self._financial(cx, owner_scope(principal), filters)
        return {
            "items": rows[:100],
            "next": f"{rows[99]['event']['at']}|{rows[99]['id']}" if len(rows) > 100 else None,
            "settings": await self.settings(principal),
            "totals": {
                k: int(v) if isinstance(v, Decimal) else v for k, v in (totals or {}).items()
            },
            "gaps": gaps[:100],
            "more_gaps": len(gaps) > 100,
            "completeness": "GAPS_PRESENT" if gaps else "KNOWN_INDEX_ONLY",
            "financial": financial,
        }

    async def artifact(self, principal: Principal, event_id: int) -> dict[str, Any]:
        self.authorize(principal)
        async with self.database.transaction() as cx:
            initial = await (
                await cx.execute(
                    "SELECT t.* FROM pii.llm_trace_events e "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE e.id=%s AND t.owner_scope=%s",
                    (event_id, owner_scope(principal)),
                )
            ).fetchone()
        if initial is None:
            raise ProductError("NOT_FOUND")
        private_refs = await self._private_preflight(initial)
        restored = initial["generation"] is None or (
            self.restore_check is not None and await self.restore_check()
        )
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
                (owner_scope(principal),),
            )
            await cx.execute("SELECT 1 FROM pii.knowledge_restore_gate FOR SHARE")
            row = await (
                await cx.execute(
                    "SELECT t.*,e.event FROM pii.llm_trace_events e "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE e.id=%s AND t.owner_scope=%s",
                    (event_id, owner_scope(principal)),
                )
            ).fetchone()
            if row is None:
                raise ProductError("NOT_FOUND")
            await self._lock_lifecycle(cx, row)
            await cx.execute(
                "INSERT INTO pii.audit(run_id,event) VALUES(%s,%s)",
                (
                    row["runtime_run_ref"],
                    Jsonb(
                        {
                            "event": "llm_trace.read",
                            "event_id": event_id,
                            "actor": principal.user_id,
                        }
                    ),
                ),
            )
            status = row["event"].get("capture_status", "NOT_APPLICABLE")
            if status != "COMPLETE":
                return {
                    "capture_status": status,
                    "capture_reason": row["event"].get("capture_reason"),
                }
            if not await self._allowed(
                cx, row, historical=True, private_refs=private_refs, restored=restored
            ):
                return {"capture_status": "WITHHELD_BY_POLICY"}
            payload = await (
                await cx.execute(
                    "SELECT body FROM pii.llm_trace_payloads WHERE event_id=%s", (event_id,)
                )
            ).fetchone()
            if payload is None:
                return {"capture_status": "PURGED_OR_MISSING"}
            if not await self._passage_release_allowed(cx, row, payload["body"]):
                return {
                    "capture_status": "WITHHELD_BY_POLICY",
                    "capture_reason": "SOURCE_PASSAGE_RELEASE_DENIED",
                }
            return {
                "capture_status": "COMPLETE",
                "base64": base64.b64encode(payload["body"]).decode(),
                "representation": row["event"].get("representation"),
                "sha256": row["event"].get("sha256"),
                "byte_length": len(payload["body"]),
            }

    async def _passage_release_allowed(self, cx: Any, row: dict[str, Any], raw: bytes) -> bool:
        """Storage rights do not grant diagnostic passage display/copy/download."""
        observations = await (
            await cx.execute(
                "SELECT o.body FROM pii.research_observations o "
                "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) WHERE o.owner_scope=%s",
                (row["trace_id"], row["owner_scope"]),
            )
        ).fetchall()
        permits = await (
            await cx.execute(
                "SELECT p.body FROM pii.research_source_permits p "
                "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) WHERE p.owner_scope=%s",
                (row["trace_id"], row["owner_scope"]),
            )
        ).fetchall()
        receipts = await (
            await cx.execute(
                "SELECT o.record->'result'->'content' AS content FROM pii.operations o "
                "JOIN pii.research_runs r ON r.runtime_run_ref=o.run_id "
                "JOIN pii.llm_trace_dependencies(%s) d USING(run_ref) WHERE r.owner_scope=%s "
                "AND o.record->>'kind'='TOOL' AND o.record->>'status'='SUCCEEDED' "
                "AND o.record->'attribution'->>'tool'='research.inspect'",
                (row["trace_id"], row["owner_scope"]),
            )
        ).fetchall()
        originals = [SourceObservation.model_validate(item["body"]) for item in observations]
        rights = [SourcePermit.model_validate(item["body"]) for item in permits]
        for receipt in receipts:
            inspected = InspectionResult.model_validate(receipt["content"])
            if inspected.observation is not None:
                originals.append(inspected.observation)
                rights.append(inspection_permit(inspected))
        if any(p.observation_ref not in {o.observation_ref for o in originals} for p in rights):
            return False
        passages = restricted_passages(originals, rights)
        if not passages:
            return True
        try:
            try:
                value = json.loads(raw)
            except ValueError:
                value = raw.decode("utf-8")
            leaves: list[str] = []
            keys: list[str] = []
            pending = [value]
            while pending:
                item = pending.pop()
                if isinstance(item, str):
                    if item.lstrip().startswith(("{", "[")):
                        try:
                            pending.append(json.loads(item))
                            continue
                        except ValueError:
                            pass
                    leaves.append(item)
                elif isinstance(item, dict):
                    keys.extend(str(k) for k in item)
                    pending.extend(reversed(list(item.values())))
                elif isinstance(item, (list, tuple)):
                    pending.extend(reversed(item))
            return not contains_source_passage(leaves, passages) and not any(
                contains_source_passage(key, passages) for key in keys
            )
        except (UnicodeError, RecursionError):
            return False
