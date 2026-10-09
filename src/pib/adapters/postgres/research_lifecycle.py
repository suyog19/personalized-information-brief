"""Authorized research cancellation and purge on the shared Runtime and lifecycle role."""

from dataclasses import dataclass

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.identity.ports import AuthorizationPort
from pib.runtime.models import CancelRequest, RunRequest, RunStatus
from pib.runtime.policy import fingerprint
from pib.runtime.ports import AgentRuntimePort

TERMINAL = {RunStatus.CANCELLED, RunStatus.COMPLETED, RunStatus.FAILED}


@dataclass(frozen=True)
class ResearchRetentionResult:
    purged_records: int
    active_runs_remaining: int
    backup_status: str = "UNVERIFIED"


class PostgresResearchLifecycle:
    def __init__(
        self, database: Database, runtime: AgentRuntimePort, authorization: AuthorizationPort
    ) -> None:
        self.database, self.runtime = database, runtime
        self.retention = PostgresResearchRetention(database, authorization)
        self.cursor = ("", "")

    async def _cancel(self, principal: Principal, runtime_run_ref: str) -> None:
        # Status and cancel independently authorize their existing Runtime actions.
        # Use the newest revision; a concurrent checkpoint leaves work for the next pass.
        snapshot = await self.runtime.status(
            RunRequest(principal=principal, agent_run_id=runtime_run_ref)
        )
        if snapshot.status in TERMINAL:
            return
        await self.runtime.cancel(
            CancelRequest(
                principal=principal,
                agent_run_id=runtime_run_ref,
                expected_revision=snapshot.revision,
                idempotency_key="research-revoke:"
                + fingerprint([runtime_run_ref, snapshot.revision]),
            )
        )

    async def reconcile(self) -> None:
        """Bounded background cancellation after committed edit/delete revocation.

        Principals come from authenticated tracking admissions. No workflow status
        mutation or authorization override is used. Pagination avoids denied-owner starvation.
        """
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT s.owner_scope,s.run_ref,s.runtime_run_ref,"
                    "t.record->'start'->'principal' AS principal "
                    "FROM pii.research_runs s JOIN pii.tracking t "
                    "ON t.owner_scope=s.owner_scope AND t.id=s.tracking_ref "
                    "JOIN pii.runs r ON r.owner_scope=s.owner_scope AND r.run_id=s.runtime_run_ref "
                    "WHERE s.revoked_at IS NOT NULL "
                    "AND r.status IN ('CREATED','RUNNING','WAITING_FOR_USER') "
                    "AND (s.owner_scope,s.run_ref)>(%s,%s) "
                    "ORDER BY s.owner_scope,s.run_ref LIMIT 100",
                    self.cursor,
                )
            ).fetchall()
        self.cursor = (rows[-1]["owner_scope"], rows[-1]["run_ref"]) if rows else ("", "")
        for row in rows:
            try:
                principal = Principal.model_validate(row["principal"])
                if owner_scope(principal) != row["owner_scope"]:
                    continue
                await self._cancel(principal, row["runtime_run_ref"])
            except (PortError, ValueError):
                # Revocation persists; status/CAS/policy/outbox failure remains retryable.
                continue

    async def expire(self, principal: Principal, operation_ref: str) -> ResearchRetentionResult:
        if not operation_ref.strip() or len(operation_ref) > 240:
            raise ValueError("bounded lifecycle operation required")
        # Authorized narrow purge first installs deadline revocations and reports active
        # dependencies without deleting their artifacts. Receipts have separate identities.
        fenced, _ = await self.retention.expire(principal, operation_ref + ":fence")
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT s.runtime_run_ref FROM pii.research_runs s JOIN pii.runs r "
                    "ON r.owner_scope=s.owner_scope AND r.run_id=s.runtime_run_ref "
                    "WHERE s.owner_scope=%s AND s.revoked_at IS NOT NULL "
                    "AND r.status IN ('CREATED','RUNNING','WAITING_FOR_USER') "
                    "ORDER BY s.run_ref LIMIT 100",
                    (owner_scope(principal),),
                )
            ).fetchall()
        for row in rows:
            try:
                await self._cancel(principal, row["runtime_run_ref"])
            except PortError:
                continue
        settled, pending = await self.retention.expire(principal, operation_ref + ":settle")
        return ResearchRetentionResult(fenced + settled, pending)
