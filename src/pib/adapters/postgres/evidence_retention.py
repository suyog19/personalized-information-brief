"""Read-only evidence-retention eligibility inspection.

No purge is performed until dependent active executions and provenance retention
have been audited. This intentionally does not bypass immutable-evidence triggers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import Principal


@dataclass(frozen=True)
class EvidenceRetentionReport:
    expired_candidates: int
    blocked_by_active_runs: int
    eligible_for_further_review: int


class PostgresEvidenceRetentionInspector:
    def __init__(self, database: Database, retention_days: int = 30) -> None:
        if retention_days < 1:
            raise ValueError("retention_days must be positive")
        self.database = database
        self.retention_days = retention_days

    async def inspect(self, principal: Principal, *, now: datetime) -> EvidenceRetentionReport:
        """Fail conservatively; absence of a run is NOT evidence of purge safety.

        Owner scope is always platform-derived. Historical pii.evidence currently
        lacks a created_at column; migration 0008 adds a conservatively nullable
        timestamp to avoid backdating existing evidence.
        """
        if now.tzinfo is None:
            raise ValueError("now must be timezone aware")
        cutoff = now.astimezone(UTC) - timedelta(days=self.retention_days)
        scope = owner_scope(principal)
        async with self.database.transaction() as connection:
            row = await (
                await connection.execute(
                    "SELECT count(*) AS total, "
                    "count(*) FILTER (WHERE EXISTS ("
                    "SELECT 1 FROM pii.runs r WHERE r.owner_scope=e.owner_scope "
                    "AND r.conversation_id=e.conversation_id "
                    "AND r.status IN ('CREATED','RUNNING','WAITING_FOR_USER')"
                    ")) AS blocked "
                    "FROM pii.evidence e "
                    "WHERE e.owner_scope=%s AND e.created_at IS NOT NULL "
                    "AND e.created_at < %s",
                    (scope, cutoff),
                )
            ).fetchone()
        assert row is not None
        total = int(row["total"])
        blocked = int(row["blocked"])
        return EvidenceRetentionReport(
            expired_candidates=total,
            blocked_by_active_runs=blocked,
            eligible_for_further_review=total - blocked,
        )
