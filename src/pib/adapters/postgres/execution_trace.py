"""Private DEV diagnostic sink. Never participates in model accounting transactions."""

import base64
import json
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.models import ProductError
from pib.application.provider_administration import is_admin
from pib.application.run_outcomes import project_run, summarize
from pib.identity.models import Principal
from pib.model.execution_trace import Invocation
from pib.runtime.policy import fingerprint


class PostgresExecutionTrace:
    def __init__(self, database: Database) -> None:
        self.database = database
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

    async def prepare_context(self, invocation: Invocation) -> bool:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT s.enabled,COALESCE(e.epoch,0) AS epoch,"
                    "COALESCE(g.trace_erasure_generation,0) AS owner_epoch,"
                    "COALESCE(c.trace_withdrawal_epoch,0) AS consent_epoch "
                    "FROM pii.llm_trace_settings s "
                    "LEFT JOIN pii.llm_trace_erasure e ON e.owner_scope=%s "
                    "LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=%s "
                    "LEFT JOIN pii.user_knowledge_controls c ON c.owner_scope=%s",
                    (owner_scope(invocation.principal),) * 3,
                )
            ).fetchone()
            if row is None:
                raise ProductError("UNAVAILABLE")
            invocation.retention_epoch = row["epoch"]
            invocation.owner_erasure_generation = row["owner_epoch"]
            invocation.consent_erasure_epoch = row["consent_epoch"]
            return bool(row["enabled"])

    async def _allowed(self, cx: Any, row: dict[str, Any], *, restored: bool) -> bool:
        if not restored:
            return False
        live = await (
            await cx.execute("SELECT pii.llm_trace_live(%s) AS live", (row["trace_id"],))
        ).fetchone()
        return bool(live and live["live"])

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
                "restore_epoch,versions,execution_kind,retention_epoch,"
                "owner_erasure_generation,consent_erasure_epoch) "
                "SELECT %s,%s,%s,%s,%s,COALESCE(r.tracking_ref,"
                "pii.llm_trace_tracking(%s,%s),k.id),r.run_ref,%s,%s,%s,%s,"
                "g.generation,c.revision,(SELECT epoch FROM pii.knowledge_restore_gate),%s,%s,"
                "COALESCE(%s,(SELECT epoch FROM pii.llm_trace_erasure WHERE owner_scope=%s),0),"
                "COALESCE(%s,g.trace_erasure_generation,0),COALESCE(%s,c.trace_withdrawal_epoch,0) "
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
                    invocation.retention_epoch,
                    scope,
                    invocation.owner_erasure_generation,
                    invocation.consent_erasure_epoch,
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
        restored = row["generation"] is None or (
            self.restore_check is not None and await self.restore_check()
        )
        async with self.database.transaction() as cx:
            await cx.execute("SET LOCAL statement_timeout='750ms'")
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))", (scope,)
            )
            await cx.execute("SELECT pii.lock_llm_trace_restore()")
            await self._lock_lifecycle(cx, row)
            metadata = {k: v for k, v in event.items() if k != "artifact"}
            raw = event.get("artifact")
            if (
                raw is not None
                and invocation.tracking_ref is not None
                and invocation.tracking_ref != row["tracking_ref"]
            ):
                metadata["correlation_status"] = "CONFLICT"
            if raw is not None:
                setting = await (
                    await cx.execute("SELECT enabled FROM pii.llm_trace_settings FOR SHARE")
                ).fetchone()
                if not setting or not setting["enabled"]:
                    metadata["capture_status"] = "DISABLED"
                    raw = None
            if raw is not None and not await self._allowed(cx, row, restored=restored):
                metadata["capture_status"] = "WITHHELD_BY_POLICY"
                metadata["capture_reason"] = "RETENTION_OR_RESTORE_DENIED"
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

    @staticmethod
    def _selection(principal: Principal, filters: dict[str, str]) -> tuple[str, tuple[Any, ...]]:
        """Trusted stored identities, exact tenant, no impersonation or directory lookup."""
        user = filters.get("user", "")
        if user and (
            len(user) > 240
            or not user.isprintable()
            or any(c.isspace() for c in user)
            or "@" in user
            or re.fullmatch(r"[0-9a-fA-F]{64}", user)
        ):
            raise ProductError("INVALID_REQUEST")
        selected_owner = fingerprint([principal.tenant_id, user]) if user else ""
        query = """
        WITH identities AS (
            SELECT r.owner_scope,r.run_id AS runtime_run_ref,
                COALESCE(s.tracking_ref,pii.llm_trace_tracking(r.owner_scope,r.run_id))
                    AS tracking_ref,r.record->'principal' AS principal,s.run_ref AS research_run_ref
            FROM pii.runs r LEFT JOIN pii.research_runs s
                ON s.owner_scope=r.owner_scope AND s.runtime_run_ref=r.run_id
            UNION
            SELECT owner_scope,runtime_run_ref,tracking_ref,principal,research_run_ref
                FROM pii.llm_trace_invocations
        ), selected_records AS (
            SELECT DISTINCT i.*,p.title FROM identities i
            LEFT JOIN pii.tracking k ON k.owner_scope=i.owner_scope AND k.id=i.tracking_ref
                AND k.removed_at IS NULL
            LEFT JOIN LATERAL (
                SELECT body->'representation'->>'title' AS title
                FROM pii.intent_presentations p WHERE p.owner_scope=k.owner_scope
                    AND p.key_metadata->>'canonical_ref'=k.record->>'canonical_ref'
                    AND p.key_metadata->>'canonical_version'=k.record->>'canonical_version'
                    AND p.body IS NOT NULL
                ORDER BY p.updated_at DESC,p.presentation_key LIMIT 1
            ) p ON true
            WHERE i.principal->>'tenant_id' IS NOT DISTINCT FROM %s
                AND (%s='' OR i.owner_scope=%s)
                AND (%s='' OR i.runtime_run_ref=%s OR i.research_run_ref=%s)
                AND (%s='' OR i.tracking_ref=%s OR (%s='unbound' AND i.tracking_ref IS NULL))
                AND (%s='' OR strpos(lower(COALESCE(p.title,'')),lower(%s))>0
                    OR strpos(lower(COALESCE(i.tracking_ref,'')),lower(%s))>0)
        ), selected_runs AS (
            SELECT DISTINCT owner_scope,runtime_run_ref FROM selected_records
        ), selected_traces AS (
            SELECT DISTINCT t.*,s.title FROM pii.llm_trace_invocations t
            JOIN selected_records s ON s.owner_scope=t.owner_scope
                AND s.runtime_run_ref=t.runtime_run_ref
                AND s.tracking_ref IS NOT DISTINCT FROM t.tracking_ref
                AND s.principal=t.principal
        )
        """
        run, tracking, search = (filters.get(k, "") for k in ("run", "tracking", "q"))
        return query, (
            principal.tenant_id,
            selected_owner,
            selected_owner,
            run,
            run,
            run,
            tracking,
            tracking,
            tracking,
            search,
            search,
            search,
        )

    async def _browse(
        self,
        cx: Any,
        principal: Principal,
        filters: dict[str, str],
        selection: str,
        params: tuple[Any, ...],
    ) -> dict[str, Any]:
        view = filters["view"]
        binding = fingerprint(
            [principal.tenant_id, {k: v for k, v in filters.items() if k != "after"}]
        )
        cursor = filters.get("after", "")
        timestamp, owner, ref = None, "", ""
        if cursor:
            try:
                bound, timestamp, owner, ref = json.loads(base64.urlsafe_b64decode(cursor))
                if bound != binding or not isinstance(owner, str) or not isinstance(ref, str):
                    raise ValueError()
                if datetime.fromisoformat(timestamp).tzinfo is None:
                    raise ValueError()
            except (ValueError, TypeError, UnicodeError):
                raise ProductError("INVALID_REQUEST") from None
        # Rank recorded attempts; fallbacks never use ingestion time.
        group = "COALESCE(tracking_ref,'unbound')" if view == "needs" else "runtime_run_ref"
        rows = await (
            await cx.execute(
                selection
                + f""",
            attempts AS (
                SELECT t.owner_scope,t.principal,t.tracking_ref,t.runtime_run_ref,t.title,
                    COALESCE(max(e.occurred_at) FILTER(WHERE e.event->>'event'='ATTEMPT_STARTED'),
                        min(e.occurred_at) FILTER(WHERE e.event->>'event'='REQUEST'),
                        min(e.occurred_at)) AS attempted_at,
                    CASE WHEN count(*) FILTER(WHERE e.event->>'event'='ATTEMPT_STARTED')>0
                        THEN 'ATTEMPT_STARTED'
                        WHEN count(*) FILTER(WHERE e.event->>'event'='REQUEST')>0
                        THEN 'FIRST_REQUEST' ELSE 'FIRST_RECORDED_EVENT' END AS time_basis,
                    bool_or(e.event->>'event'<>'REPLAYED') AS has_attempt
                FROM selected_traces t JOIN pii.llm_trace_events e USING(trace_id)
                GROUP BY t.owner_scope,t.principal,t.tracking_ref,
                    t.runtime_run_ref,t.title,t.trace_id,e.attempt
            ), groups AS (
                SELECT owner_scope,{group} AS ref,max(title) AS title,
                    max(principal->>'user_id') AS user_id,
                    COALESCE(max(attempted_at) FILTER(WHERE has_attempt),max(attempted_at))
                        AS attempted_at,
                    (array_agg(time_basis ORDER BY has_attempt DESC,
                        attempted_at DESC,time_basis))[1] AS time_basis,
                    count(DISTINCT runtime_run_ref) AS journeys
                FROM attempts GROUP BY owner_scope,{group}
            ) SELECT * FROM groups WHERE (%s::timestamptz IS NULL OR attempted_at<%s
                OR (attempted_at=%s AND (owner_scope,ref)>(%s,%s)))
            ORDER BY attempted_at DESC,owner_scope,ref LIMIT 101
        """,
                params + (timestamp, timestamp, timestamp, owner, ref),
            )
        ).fetchall()
        next_cursor = None
        if len(rows) > 100:
            row = rows[99]
            next_cursor = base64.urlsafe_b64encode(
                json.dumps(
                    [binding, row["attempted_at"].isoformat(), row["owner_scope"], row["ref"]]
                ).encode()
            ).decode()
        return {
            "items": [],
            "cards": [
                {**row, "attempted_at": row["attempted_at"].isoformat()} for row in rows[:100]
            ],
            "next": next_cursor,
            "view": view,
        }

    async def _financial(
        self, cx: Any, selection: str, selection_params: tuple[Any, ...]
    ) -> dict[str, Any]:
        """Read current authoritative receipts/ledger; never settle or release money."""
        query = (
            selection + ", receipts AS (SELECT r.run_id,o.operation_ref,o.fingerprint,"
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
            "WHERE (r.owner_scope,r.run_id) IN (SELECT * FROM selected_runs) "
            "AND o.record->>'kind'='MODEL' "
            "), financial AS (SELECT *,"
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
        params = selection_params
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
                selection + " SELECT count(*) AS model_and_tool_reservations,"
                "sum(b.actual_usd)::double precision AS known_settled_accounting_usd,"
                "sum(b.reserved_usd) FILTER(WHERE b.actual_usd IS NULL)::double precision "
                "AS held_reservation_ceiling_usd,"
                "count(*) FILTER(WHERE b.actual_usd IS NULL) AS unsettled_reservations "
                "FROM pii.research_budget_operations b JOIN pii.research_runs r "
                "ON r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref "
                "JOIN pii.research_launches l ON l.owner_scope=r.owner_scope AND "
                "l.run_ref=r.run_ref "
                "AND l.program_ref=b.program_ref WHERE (r.owner_scope,r.runtime_run_ref) "
                "IN (SELECT * FROM selected_runs) ",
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
        if (
            set(filters) - {"run", "tracking", "after", "user", "q", "view"}
            or any(
                "\x00" in v or len(v) > (2048 if k == "after" else 240) for k, v in filters.items()
            )
            or filters.get("view", "events") not in {"events", "needs", "journeys"}
        ):
            raise ProductError("INVALID_REQUEST")
        selection, selection_params = self._selection(principal, filters)
        browse = filters.get("view", "events") != "events"
        try:
            cursor = "" if browse else filters.get("after", "")
            after_time, after = datetime(1970, 1, 1, tzinfo=UTC), 0
            if cursor:
                timestamp, identity = cursor.rsplit("|", 1)
                after_time, after = datetime.fromisoformat(timestamp), int(identity)
                if after_time.tzinfo is None or not 0 <= after < 2**63:
                    raise ValueError()
        except ValueError:
            raise ProductError("INVALID_REQUEST") from None
        async with self.database.transaction() as cx:
            await cx.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            await cx.execute(
                "INSERT INTO pii.audit(run_id,event) VALUES(%s,%s)",
                (
                    "diagnostic:llm-trace-index",
                    Jsonb(
                        {
                            "event": "llm_trace.index_read",
                            "actor": principal.user_id,
                            "tenant_id": principal.tenant_id,
                            "selection_fingerprint": fingerprint(
                                {k: v for k, v in filters.items() if k != "after"}
                            ),
                        }
                    ),
                ),
            )
            discovery = (
                await self._browse(cx, principal, filters, selection, selection_params)
                if browse
                else None
            )
            ambiguous_owner = False
            if filters.get("tracking") and not filters.get("user"):
                owners = await (
                    await cx.execute(
                        selection + " SELECT count(DISTINCT owner_scope)>1 AS ambiguous_owner "
                        "FROM selected_records",
                        selection_params,
                    )
                ).fetchone()
                ambiguous_owner = bool(owners and owners["ambiguous_owner"])
            rows = await (
                await cx.execute(
                    selection + " SELECT e.id,e.attempt,e.event,t.trace_id,t.runtime_run_ref,"
                    "t.research_run_ref,"
                    "t.tracking_ref,t.operation_ref,t.prompt_version,t.schema_version,"
                    "t.request_fingerprint,t.versions,t.execution_kind,t.conversation_id,t.title "
                    "FROM pii.llm_trace_events e "
                    "JOIN selected_traces t USING(trace_id) "
                    "WHERE true AND (e.occurred_at,e.id)>(%s,%s) "
                    "ORDER BY e.occurred_at,e.id LIMIT 101",
                    (
                        *selection_params,
                        after_time,
                        after,
                    ),
                )
            ).fetchall()
            totals = await (
                await cx.execute(
                    selection + " SELECT count(*) FILTER(WHERE e.event->>'event'='REQUEST') "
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
                    "FROM pii.llm_trace_events e JOIN selected_traces t USING(trace_id) ",
                    (*selection_params,),
                )
            ).fetchone()
            gaps = await (
                await cx.execute(
                    selection + " SELECT r.run_id AS runtime_run_ref,o.operation_ref,"
                    "'RAW_CAPTURE_UNAVAILABLE' AS status FROM pii.operations o "
                    "JOIN pii.runs r ON r.run_id=o.run_id "
                    "LEFT JOIN pii.research_runs s ON s.runtime_run_ref=r.run_id "
                    "AND s.owner_scope=r.owner_scope "
                    "WHERE (r.owner_scope,r.run_id) IN (SELECT * FROM selected_runs) "
                    "AND o.record->>'kind'='MODEL' "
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
                    (*selection_params,),
                )
            ).fetchall()
            financial = await self._financial(cx, selection, selection_params)
            telemetry_rows = await (
                await cx.execute(
                    selection + " SELECT coalesce(a.event->>'name', a.event->>'event', 'unknown')"
                    " AS event_name,"
                    "count(*) AS count, max(a.id) AS latest_id "
                    "FROM pii.audit a "
                    "WHERE (%s='' AND %s='' AND %s='' AND %s='') "
                    "OR a.run_id IN (SELECT runtime_run_ref FROM selected_runs) "
                    "GROUP BY 1 ORDER BY count DESC, event_name ASC LIMIT 50",
                    (
                        *selection_params,
                        filters.get("run", ""),
                        filters.get("tracking", ""),
                        filters.get("user", ""),
                        filters.get("q", ""),
                    ),
                )
            ).fetchall()
            recent_telemetry = await (
                await cx.execute(
                    selection + " SELECT a.id, a.run_id,"
                    " coalesce(a.event->>'name', a.event->>'event', 'unknown') AS event_name,"
                    "a.event->>'occurred_at' AS occurred_at, a.event->'attributes' AS attributes "
                    "FROM pii.audit a "
                    "WHERE (%s='' AND %s='' AND %s='' AND %s='') "
                    "OR a.run_id IN (SELECT runtime_run_ref FROM selected_runs) "
                    "ORDER BY a.id DESC LIMIT 25",
                    (
                        *selection_params,
                        filters.get("run", ""),
                        filters.get("tracking", ""),
                        filters.get("user", ""),
                        filters.get("q", ""),
                    ),
                )
            ).fetchall()
        return {
            **(
                discovery
                or {
                    "items": rows[:100],
                    "next": f"{rows[99]['event']['at']}|{rows[99]['id']}"
                    if len(rows) > 100
                    else None,
                }
            ),
            "settings": await self.settings(principal),
            "ambiguous_owner": ambiguous_owner,
            "totals": {
                k: int(v) if isinstance(v, Decimal) else v for k, v in (totals or {}).items()
            },
            "gaps": gaps[:100],
            "more_gaps": len(gaps) > 100,
            "completeness": "GAPS_PRESENT" if gaps else "KNOWN_INDEX_ONLY",
            "financial": financial,
            "operational_telemetry": {
                "counts": [
                    {
                        "event_name": r["event_name"],
                        "count": int(r["count"]),
                        "otel_span_name": (
                            "gen_ai.chat"
                            if r["event_name"].startswith("model.")
                            else "gen_ai.agent.invoke"
                            if r["event_name"].startswith("run.")
                            else "pib." + r["event_name"]
                        ),
                    }
                    for r in telemetry_rows
                ],
                "recent": [
                    {
                        "id": int(r["id"]),
                        "run_id": r["run_id"],
                        "event_name": r["event_name"],
                        "occurred_at": r["occurred_at"],
                        "attributes": r["attributes"] or {},
                    }
                    for r in recent_telemetry
                ],
            },
        }

    async def outcomes(self, principal: Principal, filters: dict[str, str]) -> dict[str, Any]:
        """Read-only per-research-run outcome, failure stage and trace coverage.

        Uses the same tenant-scoped selection as the index. Returns codes, counts and
        categories only: no review text, prompts or responses.
        """
        self.authorize(principal)
        if set(filters) - {"run", "tracking", "user", "q"} or any(
            "\x00" in v or len(v) > 240 for v in filters.values()
        ):
            raise ProductError("INVALID_REQUEST")
        selection, selection_params = self._selection(principal, filters)

        def latest(kinds: str, value: str) -> str:
            return (
                f"(SELECT {value} FROM pii.research_events e WHERE e.owner_scope=s.owner_scope "
                f"AND e.run_ref=s.run_ref AND e.body->>'kind' IN ({kinds}) "
                "ORDER BY e.sequence DESC LIMIT 1)"
            )

        query = (
            selection + " SELECT s.run_ref AS research_run_ref,s.runtime_run_ref,s.tracking_ref,"
            "s.created_at,r.updated_at,r.status,r.record->'snapshot'->'error' AS error,"
            "r.record->'snapshot'->'usage' AS usage,"
            "(SELECT max(sr.title) FROM selected_records sr WHERE sr.owner_scope=s.owner_scope "
            "AND sr.runtime_run_ref=s.runtime_run_ref) AS title,"
            + latest("'brief.publication.completed'", "e.body->'data'")
            + " AS publication,"
            + latest(
                "'publication.decision','publication.withheld'", "e.body->'data'->>'disposition'"
            )
            + " AS decision,"
            + latest(
                "'evaluation.completed'",
                "jsonb_build_object('verdict',e.body->'data'->>'verdict','issues',"
                "COALESCE((SELECT jsonb_agg(jsonb_build_object('category',i->>'category',"
                "'severity',i->>'severity')) FROM jsonb_array_elements("
                "CASE WHEN jsonb_typeof(e.body->'data'->'issues')='array' "
                "THEN e.body->'data'->'issues' ELSE '[]'::jsonb END) i),'[]'::jsonb))",
            )
            + " AS review,"
            + latest(
                "'brief.composition.completed'",
                "jsonb_build_object('disposition',e.body->'data'->>'disposition',"
                "'withholding_reason',e.body->'data'->>'withholding_reason')",
            )
            + " AS composition,"
            "(SELECT jsonb_build_object('kind',e.body->>'kind','operation_ref',"
            "e.body->'data'->>'operation_ref') FROM pii.research_events e "
            "WHERE e.owner_scope=s.owner_scope AND e.run_ref=s.run_ref "
            "AND e.body->>'kind'<>'research.output_rejected' "
            "ORDER BY e.sequence DESC LIMIT 1) AS last_event,"
            + latest("'research.output_rejected'", "e.body->'data'->>'reason'")
            + " AS rejection,"
            "(SELECT COALESCE(jsonb_agg(jsonb_build_object('operation_ref',o.operation_ref,"
            "'status',o.record->>'status','error_code',o.record->>'error_code',"
            "'attempt_count',(o.record->>'attempt_count')::integer,"
            "'input_tokens',(o.record->'usage'->>'input_tokens')::bigint,"
            "'output_tokens',(o.record->'usage'->>'output_tokens')::bigint,"
            "'latency_ms',(o.record->'usage'->>'latency_ms')::bigint,"
            "'cost_usd',(o.record->'usage'->>'cost_usd')::double precision)),'[]'::jsonb) "
            "FROM pii.operations o WHERE o.run_id=s.runtime_run_ref "
            "AND o.record->>'kind'='MODEL') AS operations,"
            "(SELECT count(DISTINCT (t.trace_id,e.attempt)) FROM pii.llm_trace_invocations t "
            "JOIN pii.llm_trace_events e USING(trace_id) WHERE t.owner_scope=s.owner_scope "
            "AND t.runtime_run_ref=s.runtime_run_ref AND e.event->>'event'='REQUEST') "
            "AS captured_attempts,"
            "(SELECT sum((e.event->'provider_usage'->>'input_tokens')::bigint) "
            "FROM pii.llm_trace_invocations t JOIN pii.llm_trace_events e USING(trace_id) "
            "WHERE t.owner_scope=s.owner_scope AND t.runtime_run_ref=s.runtime_run_ref "
            "AND e.event->>'event'='RESPONSE') AS captured_input_tokens,"
            "(SELECT COALESCE(jsonb_agg(DISTINCT t.operation_ref),'[]'::jsonb) "
            "FROM pii.llm_trace_invocations t JOIN pii.llm_trace_events e USING(trace_id) "
            "WHERE t.owner_scope=s.owner_scope AND t.runtime_run_ref=s.runtime_run_ref "
            "AND e.event->>'event'='REQUEST') AS captured_operation_refs,"
            "(SELECT COALESCE(jsonb_agg(DISTINCT t.prompt_version ORDER BY t.prompt_version),"
            "'[]'::jsonb) FROM pii.llm_trace_invocations t WHERE t.owner_scope=s.owner_scope "
            "AND t.runtime_run_ref=s.runtime_run_ref AND t.prompt_version IS NOT NULL) "
            "AS captured_prompt_versions,"
            "s.admission->'source_binding'->>'mode' AS source_mode,"
            "(SELECT jsonb_build_object('model_usd',sum((o.record->'usage'->>'cost_usd')"
            "::double precision) FILTER(WHERE o.record->>'kind'='MODEL'),'tool_usd',"
            "sum((o.record->'usage'->>'cost_usd')::double precision) "
            "FILTER(WHERE o.record->>'kind'='TOOL')) FROM pii.operations o "
            "WHERE o.run_id=s.runtime_run_ref) AS costs,"
            "(SELECT jsonb_build_object("
            "'searches',count(*) FILTER(WHERE e.body->>'kind' LIKE 'research.%%search%%'),"
            "'search_failures',count(*) FILTER(WHERE e.body->>'kind' LIKE 'research.%%search%%' "
            "AND COALESCE(e.body->'data'->>'status','OK')<>'OK'),"
            "'inspections',count(*) FILTER(WHERE e.body->>'kind'='research.inspect'),"
            "'inspections_blocked',count(*) FILTER(WHERE e.body->>'kind'='research.inspect' "
            "AND e.body->'data'->>'status' IN ('DENIED','UNAVAILABLE'))) "
            "FROM pii.research_events e WHERE e.owner_scope=s.owner_scope "
            "AND e.run_ref=s.run_ref) AS tools,"
            "(SELECT jsonb_build_object("
            "'findings',jsonb_array_length(CASE WHEN jsonb_typeof(c.body->'proposal'->'outcome'"
            "->'findings')='array' THEN c.body->'proposal'->'outcome'->'findings' "
            "ELSE '[]'::jsonb END),"
            "'requirements',(SELECT count(*) FROM jsonb_array_elements(CASE WHEN jsonb_typeof("
            "c.body->'review'->'sufficiency'->'requirements')='array' THEN "
            "c.body->'review'->'sufficiency'->'requirements' ELSE '[]'::jsonb END)),"
            "'established',(SELECT count(*) FROM jsonb_array_elements(CASE WHEN jsonb_typeof("
            "c.body->'review'->'sufficiency'->'requirements')='array' THEN "
            "c.body->'review'->'sufficiency'->'requirements' ELSE '[]'::jsonb END) q "
            "WHERE q->>'status'='ESTABLISHED')) "
            "FROM pii.research_completions c WHERE c.owner_scope=s.owner_scope "
            "AND c.run_ref=s.run_ref) AS evidence "
            "FROM pii.research_runs s JOIN pii.runs r ON r.run_id=s.runtime_run_ref "
            "AND r.owner_scope=s.owner_scope "
            "WHERE (s.owner_scope,s.runtime_run_ref) IN (SELECT * FROM selected_runs) "
            "ORDER BY s.created_at DESC,s.run_ref LIMIT 501"
        )
        async with self.database.transaction() as cx:
            await cx.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            await cx.execute(
                "INSERT INTO pii.audit(run_id,event) VALUES(%s,%s)",
                (
                    "diagnostic:llm-trace-outcomes",
                    Jsonb(
                        {
                            "event": "llm_trace.outcomes_read",
                            "actor": principal.user_id,
                            "tenant_id": principal.tenant_id,
                            "selection_fingerprint": fingerprint(filters),
                        }
                    ),
                ),
            )
            rows = await (await cx.execute(query, selection_params)).fetchall()
        items = [
            project_run(
                {
                    **row,
                    "captured_input_tokens": int(row["captured_input_tokens"])
                    if row["captured_input_tokens"] is not None
                    else None,
                    "created_at": row["created_at"].isoformat(),
                    "updated_at": row["updated_at"].isoformat(),
                }
            )
            for row in rows[:500]
        ]
        return {
            "items": items,
            "more": len(rows) > 500,
            "summary": summarize(items),
            "basis": "RUNTIME_RUN_SNAPSHOT_AND_OPERATION_RECEIPTS",
        }

    async def artifact(self, principal: Principal, event_id: int) -> dict[str, Any]:
        self.authorize(principal)
        async with self.database.transaction() as cx:
            initial = await (
                await cx.execute(
                    "SELECT t.* FROM pii.llm_trace_events e "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE e.id=%s AND t.principal->>'tenant_id' IS NOT DISTINCT FROM %s",
                    (event_id, principal.tenant_id),
                )
            ).fetchone()
        if initial is None:
            raise ProductError("NOT_FOUND")
        restored = initial["generation"] is None or (
            self.restore_check is not None and await self.restore_check()
        )
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
                (initial["owner_scope"],),
            )
            await cx.execute("SELECT pii.lock_llm_trace_restore()")
            row = await (
                await cx.execute(
                    "SELECT t.*,e.event FROM pii.llm_trace_events e "
                    "JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE e.id=%s AND t.principal->>'tenant_id' IS NOT DISTINCT FROM %s",
                    (event_id, principal.tenant_id),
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
            if not await self._allowed(cx, row, restored=restored):
                return {
                    "capture_status": "WITHHELD_BY_POLICY",
                    "capture_reason": "RETENTION_OR_RESTORE_DENIED",
                }
            payload = await (
                await cx.execute(
                    "SELECT body FROM pii.llm_trace_payloads WHERE event_id=%s", (event_id,)
                )
            ).fetchone()
            if payload is None:
                return {"capture_status": "PURGED_OR_MISSING"}
            return {
                "capture_status": "COMPLETE",
                "base64": base64.b64encode(payload["body"]).decode(),
                "representation": row["event"].get("representation"),
                "sha256": row["event"].get("sha256"),
                "byte_length": len(payload["body"]),
            }
