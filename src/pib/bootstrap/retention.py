"""Bounded retention reconciliation in the existing application process."""

from datetime import UTC, datetime

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort


class RetentionHousekeeper:
    def __init__(
        self,
        database: Database,
        lifecycle: PostgresEvidenceLifecycle,
        telemetry: TelemetryPort,
        research: PostgresResearchLifecycle | None = None,
    ) -> None:
        self.database = database
        self.lifecycle = lifecycle
        self.telemetry = telemetry
        self.cursor = ""
        self.research = research

    async def sweep(self) -> None:
        # Identities come from authenticated stored attribution, never narratives.
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT owner_scope,principal FROM ("
                    "SELECT owner_scope,record->'principal' AS principal FROM pii.runs UNION "
                    "SELECT owner_scope,record->'start'->'principal' FROM pii.tracking UNION "
                    "SELECT owner_scope,principal FROM pii.user_knowledge_generations "
                    "WHERE principal IS NOT NULL UNION "
                    "SELECT owner_scope,jsonb_build_object('user_id',metadata->>'owner_user_id',"
                    "'tenant_id',metadata->'tenant_id') FROM pii.evidence UNION "
                    "SELECT owner_scope,jsonb_build_object('user_id',metadata->>'owner_user_id',"
                    "'tenant_id',metadata->'tenant_id') FROM pii.context_evidence) owners "
                    "WHERE owner_scope>%s ORDER BY owner_scope LIMIT 100",
                    (self.cursor,),
                )
            ).fetchall()
        if not rows:
            self.cursor = ""
            return
        for row in rows:
            self.cursor = row["owner_scope"]
            try:
                principal = Principal.model_validate(row["principal"])
                if owner_scope(principal) != row["owner_scope"]:
                    raise KnowledgeDenied("Owner attribution invalid")
                operation = "retention:" + datetime.now(UTC).strftime("%Y%m%d%H%M")
                research = (
                    await self.research.expire(principal, operation)
                    if self.research is not None
                    else None
                )
                result = await self.lifecycle.expire(principal, operation)
                if research is not None and research.active_runs_remaining:
                    outcome = "PENDING"
                else:
                    outcome = (
                        "PURGED"
                        if result.purged_records
                        or (research is not None and research.purged_records)
                        else "CHECKED"
                    )
            except (PortError, KnowledgeDenied, ValueError):
                outcome = "PENDING"
            self.telemetry.emit(
                TelemetryEvent(
                    name="privacy.retention",
                    agent_run_id="retention:" + row["owner_scope"],
                    trace_ref="retention:" + row["owner_scope"],
                    attributes={"outcome": outcome},
                )
            )
