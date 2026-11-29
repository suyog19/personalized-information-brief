"""Owner-scoped history of brief quality checks (migration 0078)."""

import json
from typing import Any

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import _scope
from pib.identity.models import Principal

COLUMNS = (
    "judgment_id,tracking_id,brief_ref,status,failure_code,rubric_version,prompt_version,"
    "model_provider,model_id,assessment,validation_errors,reserved_usd,model_calls,"
    "cost_status,cost_usd,started_at,completed_at"
)


class PostgresBriefJudgments:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def admit(
        self,
        principal: Principal,
        record: dict[str, Any],
        *,
        abandon_after_seconds: int | None = None,
    ) -> bool:
        """Record a RUNNING check; False when this brief already has one in flight.

        The database wrapper maps driver errors to PortError, so the single-flight
        index is honoured with ON CONFLICT DO NOTHING rather than a caught violation.

        With ``abandon_after_seconds``, a RUNNING row of this brief older than that is
        first settled as FAILED / JUDGE_ABANDONED with an UNKNOWN cost: no live check
        can last that long, so the row was left behind by a restart or crash. The row
        stays in history (the app role cannot delete), and the database clock decides
        age. A concurrent admission waits on the row lock and then sees it settled.
        """
        async with self.database.transaction() as cx:
            if abandon_after_seconds is not None:
                await cx.execute(
                    "UPDATE pii.brief_judgments SET status='FAILED',"
                    " failure_code='JUDGE_ABANDONED', model_calls=1, cost_status='UNKNOWN',"
                    " cost_usd=NULL, completed_at=now() WHERE tenant_scope=%s"
                    " AND owner_scope=%s AND brief_ref=%s AND status='RUNNING'"
                    " AND started_at < now() - make_interval(secs => %s)",
                    (*_scope(principal), record["brief_ref"], abandon_after_seconds),
                )
            result = await cx.execute(
                "INSERT INTO pii.brief_judgments(tenant_scope,owner_scope,judgment_id,"
                "tracking_id,brief_ref,run_ref,status,rubric_version,prompt_version,"
                "model_provider,model_id,input_sha256,reserved_usd) "
                "VALUES (%s,%s,%s,%s,%s,%s,'RUNNING',%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (tenant_scope, owner_scope, brief_ref) WHERE status = 'RUNNING' "
                "DO NOTHING",
                (
                    *_scope(principal),
                    record["judgment_id"],
                    record["tracking_id"],
                    record["brief_ref"],
                    record["run_ref"],
                    record["rubric_version"],
                    record["prompt_version"],
                    record["model_provider"],
                    record["model_id"],
                    record["input_sha256"],
                    record["reserved_usd"],
                ),
            )
        return result.rowcount == 1

    async def complete(
        self, principal: Principal, judgment_id: str, result: dict[str, Any]
    ) -> None:
        """Settle a RUNNING check exactly once; a settled row is never rewritten."""
        assessment = result.get("assessment")
        async with self.database.transaction() as cx:
            await cx.execute(
                "UPDATE pii.brief_judgments SET status=%s, failure_code=%s, assessment=%s::jsonb,"
                " validation_errors=%s::jsonb, model_calls=%s, cost_status=%s, cost_usd=%s,"
                " completed_at=now() WHERE tenant_scope=%s AND owner_scope=%s"
                " AND judgment_id=%s AND status='RUNNING'",
                (
                    result["status"],
                    result.get("failure_code"),
                    json.dumps(assessment) if assessment is not None else None,
                    json.dumps(result.get("validation_errors") or []),
                    result.get("model_calls", 0),
                    result.get("cost_status", "NONE"),
                    result.get("cost_usd"),
                    *_scope(principal),
                    judgment_id,
                ),
            )

    async def list(
        self, principal: Principal, tracking_id: str, brief_ref: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    f"SELECT {COLUMNS} FROM pii.brief_judgments WHERE tenant_scope=%s"
                    " AND owner_scope=%s AND tracking_id=%s AND brief_ref=%s"
                    " ORDER BY started_at DESC, judgment_id LIMIT %s",
                    (*_scope(principal), tracking_id, brief_ref, limit),
                )
            ).fetchall()
        return [dict(r) for r in rows]
