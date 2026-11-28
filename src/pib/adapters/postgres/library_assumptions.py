"""Owner-scoped Assumption Watch persistence: extractions, statements, watches, checks."""

import json
from typing import Any

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary, _scope
from pib.identity.models import Principal
from pib.library.models import LibraryLimit

ASSUMPTION_COLUMNS = (
    "a.assumption_id, a.document_id, a.version, a.chunk_no, a.kind, a.statement, a.quote, "
    "a.locator, a.proposed_queries, a.status, a.approved_queries, a.tracking_id, "
    "a.watched_at, a.created_at, a.updated_at, a.search_cadence, a.compare_cadence, "
    "a.paused, a.watch_until, a.last_compared_at, a.origin"
)
# The most recent check of each statement that found something to say.
LATEST_CHECK = (
    "LEFT JOIN LATERAL (SELECT c.brief_ref, c.verdict, c.finding_ref, c.finding_quote, "
    "c.assumption_quote, c.explanation, c.checked_at FROM pii.library_assumption_checks c "
    "WHERE c.tenant_scope=a.tenant_scope AND c.owner_scope=a.owner_scope AND "
    "c.assumption_id=a.assumption_id AND c.verdict IN ('SUPPORTS','CONTRADICTS','CHANGES') "
    "ORDER BY c.checked_at DESC LIMIT 1) lc ON true"
)
CHECK_COLUMNS = (
    "lc.brief_ref AS check_brief_ref, lc.verdict AS check_verdict, "
    "lc.finding_quote AS check_finding_quote, lc.assumption_quote AS check_statement_quote, "
    "lc.explanation AS check_explanation, lc.checked_at AS checked_at, "
    "(SELECT count(*) FROM pii.library_assumption_checks c WHERE "
    "c.tenant_scope=a.tenant_scope AND c.owner_scope=a.owner_scope AND "
    "c.assumption_id=a.assumption_id)::integer AS checks"
)


class PostgresAssumptions:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def source(self, principal: Principal, document_id: str) -> dict[str, Any] | None:
        """The current version's passages, in order, with title and file name."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            document = await (
                await cx.execute(
                    "SELECT d.document_id, d.title, d.current_version AS version, "
                    "v.original_filename AS filename "
                    "FROM pii.library_documents d JOIN pii.library_document_versions v ON "
                    "v.tenant_scope=d.tenant_scope AND v.owner_scope=d.owner_scope AND "
                    "v.document_id=d.document_id AND v.version=d.current_version WHERE "
                    "d.tenant_scope=%s AND d.owner_scope=%s AND d.document_id=%s",
                    (tenant, owner, document_id),
                )
            ).fetchone()
            if document is None:
                return None
            chunks = await (
                await cx.execute(
                    "SELECT chunk_no, body, locator FROM pii.library_chunks WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND document_id=%s AND version=%s "
                    "ORDER BY chunk_no",
                    (tenant, owner, document_id, document["version"]),
                )
            ).fetchall()
        return {**dict(document), "chunks": [dict(c) for c in chunks]}

    async def save_extraction(
        self, principal: Principal, record: dict[str, Any], items: list[dict[str, Any]]
    ) -> None:
        """Store an extraction; its items replace the document's still-proposed ones.

        Watched and dismissed statements are kept, and an item repeating one of them is
        not added again."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.library_assumption_extractions(tenant_scope,owner_scope,"
                "extraction_id,document_id,version,outcome,failure_code,extractor_version,"
                "model_provider,model_id,passages_read,passages_total,proposed,rejected,"
                "model_calls,cost_status,cost_usd) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
                "%s,%s,%s,%s,%s,%s)",
                (
                    tenant,
                    owner,
                    record["extraction_id"],
                    record["document_id"],
                    record["version"],
                    record["outcome"],
                    record["failure_code"],
                    record["extractor_version"],
                    record["model_provider"],
                    record["model_id"],
                    record["passages_read"],
                    record["passages_total"],
                    len(items),
                    record["rejected"],
                    record["model_calls"],
                    record["cost_status"],
                    record["cost_usd"],
                ),
            )
            if record["outcome"] == "FAILED":
                return
            await cx.execute(
                "DELETE FROM pii.library_assumptions WHERE tenant_scope=%s AND owner_scope=%s "
                "AND document_id=%s AND status='PROPOSED' AND origin='EXTRACTED'",
                (tenant, owner, record["document_id"]),
            )
            kept = await (
                await cx.execute(
                    "SELECT lower(statement) AS s FROM pii.library_assumptions WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND document_id=%s",
                    (tenant, owner, record["document_id"]),
                )
            ).fetchall()
            existing = {r["s"] for r in kept}
            for item in items:
                if item["statement"].lower() in existing:
                    continue
                await cx.execute(
                    "INSERT INTO pii.library_assumptions(tenant_scope,owner_scope,"
                    "assumption_id,document_id,version,chunk_no,extraction_id,kind,statement,"
                    "quote,locator,proposed_queries) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
                    "%s::jsonb,%s::jsonb)",
                    (
                        tenant,
                        owner,
                        item["assumption_id"],
                        record["document_id"],
                        record["version"],
                        item["chunk_no"],
                        record["extraction_id"],
                        item["kind"],
                        item["statement"],
                        item["quote"],
                        json.dumps(item["locator"]),
                        json.dumps(item["queries"]),
                    ),
                )

    async def add_own(self, principal: Principal, item: dict[str, Any], maximum: int) -> str:
        """Store an owner-typed statement; ADDED, DUPLICATE or LIMIT."""
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(710077, hashtext(%s))", (item["document_id"],)
            )
            row = await (
                await cx.execute(
                    "SELECT count(*) FILTER (WHERE origin='OWNER') AS own, "
                    "count(*) FILTER (WHERE lower(statement)=lower(%s)) AS same "
                    "FROM pii.library_assumptions WHERE tenant_scope=%s AND owner_scope=%s "
                    "AND document_id=%s",
                    (item["statement"], tenant, owner, item["document_id"]),
                )
            ).fetchone()
            assert row is not None
            if row["same"]:
                return "DUPLICATE"
            if row["own"] >= maximum:
                return "LIMIT"
            await cx.execute(
                "INSERT INTO pii.library_assumptions(tenant_scope,owner_scope,assumption_id,"
                "document_id,version,chunk_no,extraction_id,kind,statement,quote,locator,"
                "proposed_queries,origin) VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s::jsonb,"
                "%s::jsonb,'OWNER')",
                (
                    tenant,
                    owner,
                    item["assumption_id"],
                    item["document_id"],
                    item["version"],
                    item["chunk_no"],
                    item["kind"],
                    item["statement"],
                    item["quote"],
                    None if item["locator"] is None else json.dumps(item["locator"]),
                    json.dumps(item["queries"]),
                ),
            )
        return "ADDED"

    async def latest_extraction(
        self, principal: Principal, document_id: str
    ) -> dict[str, Any] | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.library_assumption_extractions WHERE tenant_scope=%s AND "
                    "owner_scope=%s AND document_id=%s ORDER BY created_at DESC LIMIT 1",
                    (*_scope(principal), document_id),
                )
            ).fetchone()
        return dict(row) if row else None

    async def assumptions(
        self,
        principal: Principal,
        *,
        document_id: str | None = None,
        tracking_id: str | None = None,
        watched_only: bool = False,
    ) -> list[dict[str, Any]]:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    f"SELECT {ASSUMPTION_COLUMNS}, d.title, {CHECK_COLUMNS} FROM "
                    "pii.library_assumptions a JOIN pii.library_documents d ON "
                    "d.tenant_scope=a.tenant_scope AND d.owner_scope=a.owner_scope AND "
                    f"d.document_id=a.document_id {LATEST_CHECK} WHERE a.tenant_scope=%(t)s "
                    "AND a.owner_scope=%(o)s AND (%(d)s::text IS NULL OR a.document_id=%(d)s) "
                    "AND (%(k)s::text IS NULL OR a.tracking_id=%(k)s) AND (NOT %(w)s OR "
                    "a.status='WATCHED') ORDER BY a.document_id, a.chunk_no, a.created_at, "
                    "a.assumption_id",
                    {
                        "t": tenant,
                        "o": owner,
                        "d": document_id,
                        "k": tracking_id,
                        "w": watched_only,
                    },  # fmt: skip
                )
            ).fetchall()
        return [dict(r) for r in rows]

    async def assumption(self, principal: Principal, assumption_id: str) -> dict[str, Any] | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    f"SELECT {ASSUMPTION_COLUMNS}, a.tenant_scope, a.owner_scope, d.title, "
                    "v.original_filename AS filename FROM "
                    "pii.library_assumptions a JOIN pii.library_documents d ON "
                    "d.tenant_scope=a.tenant_scope AND d.owner_scope=a.owner_scope AND "
                    "d.document_id=a.document_id JOIN pii.library_document_versions v ON "
                    "v.tenant_scope=a.tenant_scope AND v.owner_scope=a.owner_scope AND "
                    "v.document_id=a.document_id AND v.version=a.version WHERE "
                    "a.tenant_scope=%s AND a.owner_scope=%s AND a.assumption_id=%s",
                    (*_scope(principal), assumption_id),
                )
            ).fetchone()
        return dict(row) if row else None

    async def set_status(self, principal: Principal, assumption_id: str, status: str) -> bool:
        """PROPOSED <-> DISMISSED only; watching has its own steps."""
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "UPDATE pii.library_assumptions SET status=%s, updated_at=now() WHERE "
                "tenant_scope=%s AND owner_scope=%s AND assumption_id=%s AND status IN "
                "('PROPOSED','DISMISSED')",
                (status, *_scope(principal), assumption_id),
            )
        return result.rowcount == 1

    async def watch(
        self,
        principal: Principal,
        assumption_id: str,
        queries: list[str],
        tracking_id: str,
        identity: dict[str, Any],
        maximum: int,
        settings: dict[str, Any],
    ) -> bool:
        tenant, owner = _scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute("SELECT pg_advisory_xact_lock(710074, hashtext(%s))", (owner,))
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.library_assumptions WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND status='WATCHED'",
                    (tenant, owner),
                )
            ).fetchone()
            assert row is not None
            if row["n"] >= maximum:
                raise LibraryLimit("ASSUMPTION_WATCH_LIMIT")
            result = await cx.execute(
                "UPDATE pii.library_assumptions SET status='WATCHED', approved_queries=%s::jsonb,"
                " tracking_id=%s, principal=%s::jsonb, watched_at=now(), updated_at=now(), "
                "search_cadence=%s, compare_cadence=%s, watch_until=%s, paused=false, "
                "resume_pending=false, briefs_after=NULL, last_compared_at=NULL "
                "WHERE tenant_scope=%s AND owner_scope=%s AND assumption_id=%s AND "
                "status='PROPOSED'",
                (
                    json.dumps(queries),
                    tracking_id,
                    json.dumps(identity),
                    settings["search_cadence"],
                    settings["compare_cadence"],
                    settings["watch_until"],
                    tenant,
                    owner,
                    assumption_id,
                ),  # fmt: skip
            )
        return result.rowcount == 1

    async def unwatch(self, principal: Principal, assumption_id: str) -> bool:
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "UPDATE pii.library_assumptions SET status='PROPOSED', approved_queries=NULL, "
                "tracking_id=NULL, principal=NULL, watched_at=NULL, updated_at=now(), "
                "search_cadence=NULL, compare_cadence='IMMEDIATE', watch_until=NULL, "
                "paused=false, resume_pending=false, briefs_after=NULL, last_compared_at=NULL "
                "WHERE "
                "tenant_scope=%s AND owner_scope=%s AND assumption_id=%s AND status='WATCHED'",
                (*_scope(principal), assumption_id),
            )
        return result.rowcount == 1

    async def update_settings(
        self, principal: Principal, assumption_id: str, changes: dict[str, Any]
    ) -> bool:
        """Change a watched statement's comparison timing, pause or end date.

        Resuming marks it so only the newest brief published meanwhile is compared."""
        sets, values = [], []
        for column in ("compare_cadence", "watch_until"):
            if column in changes:
                sets.append(f"{column}=%s")
                values.append(changes[column])
        if "paused" in changes:
            sets.append("resume_pending=(resume_pending OR (paused AND NOT %s))")
            sets.append("paused=%s")
            values += [changes["paused"], changes["paused"]]
        if not sets:
            return True
        async with self.database.transaction() as cx:
            result = await cx.execute(
                f"UPDATE pii.library_assumptions SET {', '.join(sets)}, updated_at=now() "
                "WHERE tenant_scope=%s AND owner_scope=%s AND assumption_id=%s AND "
                "status='WATCHED'",
                (*values, *_scope(principal), assumption_id),
            )
        return result.rowcount == 1

    async def preferences(self, principal: Principal) -> dict[str, Any]:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT paused_all, alert_only_challenged FROM "
                    "pii.library_assumption_preferences WHERE tenant_scope=%s AND owner_scope=%s",
                    _scope(principal),
                )
            ).fetchone()
        return dict(row) if row else {"paused_all": False, "alert_only_challenged": True}

    async def set_preferences(self, principal: Principal, changes: dict[str, bool]) -> None:
        tenant, owner = _scope(principal)
        current = await self.preferences(principal)
        merged = {**current, **changes}
        async with self.database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.library_assumption_preferences(tenant_scope,owner_scope,"
                "paused_all,alert_only_challenged) VALUES (%s,%s,%s,%s) ON CONFLICT "
                "(tenant_scope,owner_scope) DO UPDATE SET paused_all=EXCLUDED.paused_all, "
                "alert_only_challenged=EXCLUDED.alert_only_challenged, updated_at=now()",
                (tenant, owner, merged["paused_all"], merged["alert_only_challenged"]),
            )
            if current["paused_all"] and not merged["paused_all"]:
                await cx.execute(
                    "UPDATE pii.library_assumptions SET resume_pending=true WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND status='WATCHED' AND NOT paused",
                    (tenant, owner),
                )

    # ---- background checks (any owner) ------------------------------------------
    async def watched(self, limit: int) -> list[dict[str, Any]]:
        """Watched statements due for checking: not paused, not ended, owner not paused."""
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT a.tenant_scope, a.owner_scope, a.assumption_id, a.statement, "
                    "a.quote, a.tracking_id, a.principal, a.watched_at, a.compare_cadence, "
                    "a.resume_pending, a.briefs_after, a.last_compared_at FROM "
                    "pii.library_assumptions a LEFT JOIN pii.library_assumption_preferences p "
                    "ON p.tenant_scope=a.tenant_scope AND p.owner_scope=a.owner_scope WHERE "
                    "a.status='WATCHED' AND NOT a.paused AND NOT COALESCE(p.paused_all,false) "
                    "AND (a.watch_until IS NULL OR a.watch_until >= (now() AT TIME ZONE 'UTC')"
                    "::date) ORDER BY a.last_compared_at NULLS FIRST, a.watched_at, "
                    "a.assumption_id LIMIT %s",
                    (limit,),
                )
            ).fetchall()
        return [dict(r) for r in rows]

    async def mark_compared(
        self,
        tenant: str,
        owner: str,
        assumption_id: str,
        *,
        compared: bool,
        briefs_after: Any = None,
    ) -> None:
        """Record a comparison, and finish a resume by fixing the brief boundary."""
        async with self.database.transaction() as cx:
            await cx.execute(
                "UPDATE pii.library_assumptions SET last_compared_at=CASE WHEN %s THEN now() "
                "ELSE last_compared_at END, briefs_after=COALESCE(%s, briefs_after), "
                "resume_pending=CASE WHEN %s::timestamptz IS NULL THEN resume_pending ELSE "
                "false END WHERE tenant_scope=%s AND owner_scope=%s AND assumption_id=%s",
                (compared, briefs_after, briefs_after, tenant, owner, assumption_id),
            )

    # ---- monthly comparison cap (installation-wide, inside the answer limit) -----
    MONTH = (
        "SELECT COALESCE(sum(CASE WHEN status='SETTLED' THEN settled_usd ELSE reserved_usd "
        "END),0) AS usd FROM pii.library_answer_admissions WHERE answer_id LIKE 'asc\\_%%' "
        "AND admitted_at >= date_trunc('month', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'"
    )

    async def admit_comparison(self, check_id: str, usd: Any) -> str | None:
        """Reserve one comparison under both limits; the refusal code otherwise."""
        async with self.database.transaction() as cx:
            limit = await (
                await cx.execute(
                    "SELECT max_calls, max_usd FROM pii.library_answer_limit FOR UPDATE"
                )
            ).fetchone()
            cap = await (
                await cx.execute(
                    "SELECT max_usd_month FROM pii.library_assumption_limit FOR UPDATE"
                )
            ).fetchone()
            usage = await (await cx.execute(PostgresLibrary.USAGE)).fetchone()
            month = await (await cx.execute(self.MONTH)).fetchone()
            assert limit and cap and usage and month
            if usage["calls"] + 1 > limit["max_calls"] or usage["usd"] + usd > limit["max_usd"]:
                return "ANSWER_LIMIT_REACHED"
            if month["usd"] + usd > cap["max_usd_month"]:
                return "WATCH_MONTHLY_LIMIT"
            await cx.execute(
                "INSERT INTO pii.library_answer_admissions(answer_id,reserved_calls,reserved_usd) "
                "VALUES (%s,1,%s)",
                (check_id, usd),
            )
        return None

    async def comparison_limit(self) -> dict[str, Any]:
        async with self.database.transaction() as cx:
            cap = await (await cx.execute("SELECT * FROM pii.library_assumption_limit")).fetchone()
            month = await (await cx.execute(self.MONTH)).fetchone()
            history = await (
                await cx.execute(
                    "SELECT changed_at, changed_by, old_max_usd_month, new_max_usd_month, "
                    "new_version FROM pii.library_assumption_limit_changes ORDER BY change_no "
                    "DESC LIMIT 20"
                )
            ).fetchall()
        assert cap and month
        return {**dict(cap), "used_usd_month": month["usd"], "history": [dict(h) for h in history]}

    async def set_comparison_limit(
        self, principal: Principal, max_usd_month: Any, expected_version: int
    ) -> bool:
        async with self.database.transaction() as cx:
            before = await (
                await cx.execute("SELECT * FROM pii.library_assumption_limit FOR UPDATE")
            ).fetchone()
            if before is None or before["version"] != expected_version:
                return False
            await cx.execute(
                "UPDATE pii.library_assumption_limit SET max_usd_month=%s, version=version+1, "
                "updated_at=clock_timestamp(), updated_by=%s",
                (max_usd_month, principal.user_id),
            )
            await cx.execute(
                "INSERT INTO pii.library_assumption_limit_changes(changed_by,old_max_usd_month,"
                "new_max_usd_month,new_version) VALUES (%s,%s,%s,%s)",
                (principal.user_id, before["max_usd_month"], max_usd_month, before["version"] + 1),
            )
        return True

    async def checked_briefs(self, tenant: str, owner: str, assumption_id: str) -> set[str]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT brief_ref FROM pii.library_assumption_checks WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND assumption_id=%s",
                    (tenant, owner, assumption_id),
                )
            ).fetchall()
        return {r["brief_ref"] for r in rows}

    async def save_check(
        self, tenant: str, owner: str, assumption_id: str, brief_ref: str, record: dict[str, Any]
    ) -> bool:
        """Store one check; False when the statement was unwatched or deleted meanwhile."""
        async with self.database.transaction() as cx:
            result = await cx.execute(
                "INSERT INTO pii.library_assumption_checks(tenant_scope,owner_scope,"
                "assumption_id,brief_ref,check_id,verdict,failure_code,finding_ref,"
                "finding_quote,assumption_quote,explanation,check_version,model_provider,"
                "model_id,model_calls,cost_status,cost_usd) SELECT a.tenant_scope, "
                "a.owner_scope, a.assumption_id, %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s "
                "FROM pii.library_assumptions a WHERE a.tenant_scope=%s AND a.owner_scope=%s "
                "AND a.assumption_id=%s ON CONFLICT DO NOTHING",
                (
                    brief_ref,
                    record["check_id"],
                    record["verdict"],
                    record["failure_code"],
                    record["finding_ref"],
                    record["finding_quote"],
                    record["statement_quote"],
                    record["explanation"],
                    record["check_version"],
                    record["model_provider"],
                    record["model_id"],
                    record["model_calls"],
                    record["cost_status"],
                    record["cost_usd"],
                    tenant,
                    owner,
                    assumption_id,
                ),
            )
        return result.rowcount == 1

    async def checks_for_brief(
        self, principal: Principal, tracking_id: str, brief_ref: str
    ) -> list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT a.assumption_id, a.document_id, d.title, a.statement, a.quote, "
                    "a.locator, c.verdict, c.finding_ref, c.finding_quote, c.assumption_quote, "
                    "c.explanation, c.checked_at FROM pii.library_assumption_checks c JOIN "
                    "pii.library_assumptions a ON a.tenant_scope=c.tenant_scope AND "
                    "a.owner_scope=c.owner_scope AND a.assumption_id=c.assumption_id JOIN "
                    "pii.library_documents d ON d.tenant_scope=a.tenant_scope AND "
                    "d.owner_scope=a.owner_scope AND d.document_id=a.document_id WHERE "
                    "c.tenant_scope=%s AND c.owner_scope=%s AND c.brief_ref=%s AND "
                    "a.tracking_id=%s ORDER BY a.document_id, a.chunk_no",
                    (*_scope(principal), brief_ref, tracking_id),
                )
            ).fetchall()
        return [dict(r) for r in rows]

    async def freshness(self, principal: Principal) -> dict[str, dict[str, int]]:
        """Per document: statements watched, and how many a check found challenged."""
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT a.document_id, count(*) FILTER (WHERE a.status='WATCHED')::integer "
                    "AS watched, count(*) FILTER (WHERE a.status='WATCHED' AND EXISTS (SELECT 1 "
                    "FROM pii.library_assumption_checks c WHERE c.tenant_scope=a.tenant_scope "
                    "AND c.owner_scope=a.owner_scope AND c.assumption_id=a.assumption_id AND "
                    "c.verdict IN ('CONTRADICTS','CHANGES')))::integer AS challenged, "
                    "count(*) FILTER (WHERE a.status='PROPOSED')::integer AS proposed "
                    "FROM pii.library_assumptions a WHERE a.tenant_scope=%s AND "
                    "a.owner_scope=%s GROUP BY a.document_id",
                    _scope(principal),
                )
            ).fetchall()
        return {
            r["document_id"]: {k: r[k] for k in ("watched", "challenged", "proposed")} for r in rows
        }
