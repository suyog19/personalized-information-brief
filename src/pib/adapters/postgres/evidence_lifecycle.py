"""Authorized controlled expiry, cancellation and narrow PostgreSQL purge."""

from dataclasses import dataclass

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.user_knowledge import KnowledgeDenied
from pib.runtime.models import CancelRequest, RunStatus
from pib.runtime.ports import AgentRuntimePort


@dataclass(frozen=True)
class RetentionResult:
    purged_records: int
    unknown_age_records: int
    active_runs_remaining: int
    backup_status: str = "UNVERIFIED"


class PostgresEvidenceLifecycle:
    def __init__(
        self,
        database: Database,
        runtime: AgentRuntimePort,
        authorization: AuthorizationPort,
    ) -> None:
        self.database = database
        self.runtime = runtime
        self.authorization = authorization

    async def expire(self, principal: Principal, operation_ref: str) -> RetentionResult:
        if not operation_ref.strip():
            raise ValueError("Operation reference required")
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.evidence.expire",
                resource_ref="evidence:owner",
            )
        )
        if not decision.allowed:
            raise KnowledgeDenied("Evidence lifecycle denied")
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT r.run_id,r.revision FROM pii.runs r WHERE r.owner_scope=%s "
                    "AND r.status IN ('CREATED','RUNNING','WAITING_FOR_USER') AND ("
                    "EXISTS(SELECT 1 FROM pii.evidence e WHERE e.owner_scope=r.owner_scope "
                    "AND e.conversation_id=r.conversation_id AND "
                    "e.created_at<=now()-interval '30 days') "
                    "OR EXISTS(SELECT 1 FROM pii.context_evidence e "
                    "WHERE e.owner_scope=r.owner_scope "
                    "AND e.created_at<=now()-interval '30 days') "
                    "OR (r.record->>'agent_definition'='knowledge-learning-v0.1' AND "
                    "EXISTS(SELECT 1 FROM pii.learning_evidence e JOIN "
                    "pii.learning_evidence_admission a "
                    "USING(owner_scope,evidence_ref) WHERE e.owner_scope=r.owner_scope "
                    "AND (e.expires_at<=now() OR a.revoked))))",
                    (scope,),
                )
            ).fetchall()
            for row in rows:
                await cx.execute(
                    "INSERT INTO pii.retention_run_revocations VALUES (%s,%s) ON "
                    "CONFLICT DO NOTHING",
                    (scope, row["run_id"]),
                )
        # An authorized cancellation is the bounded fallback for expired recovery
        # evidence. We do not change evidence required by a live workflow.
        for row in rows:
            snapshot = await self.runtime.cancel(
                CancelRequest(
                    principal=principal,
                    agent_run_id=row["run_id"],
                    expected_revision=row["revision"],
                    idempotency_key="retention:" + operation_ref + ":" + row["run_id"],
                )
            )
            if snapshot.status not in {RunStatus.CANCELLED, RunStatus.COMPLETED, RunStatus.FAILED}:
                raise KnowledgeDenied("Active run cannot be purged")
        async with self.database.transaction() as cx:
            result = await (
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s) AS purged",
                    (scope, operation_ref),
                )
            ).fetchone()
            assert result is not None
            unknown = await (
                await cx.execute(
                    "SELECT (SELECT count(*) FROM pii.evidence WHERE owner_scope=%s "
                    "AND created_at IS NULL) "
                    "+ (SELECT count(*) FROM pii.context_evidence WHERE "
                    "owner_scope=%s AND created_at IS NULL) AS total",
                    (scope, scope),
                )
            ).fetchone()
            active = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.runs WHERE owner_scope=%s "
                    "AND status IN ('CREATED','RUNNING','WAITING_FOR_USER')",
                    (scope,),
                )
            ).fetchone()
            assert unknown is not None and active is not None
            return RetentionResult(result["purged"], unknown["total"], active["total"])
