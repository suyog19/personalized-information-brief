"""Current adaptation fences over the shared Runtime's existing persistence hooks."""

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import Connection, PostgresRuntimeRepository
from pib.application.models import ProductError
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord, OperationStatus, RuntimeOperationRecord

DENIED = "FEEDBACK_ADAPTATION_DISABLED"


class PostgresFeedbackRuntimeRepository(PostgresRuntimeRepository):
    async def _require(
        self, cx: Connection, principal: Principal, run_id: str, refs: tuple[str, ...] = ()
    ) -> None:
        try:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
        except ProductError:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, DENIED) from None
        rows = await (
            await cx.execute(
                "SELECT feedback_ref FROM pii.feedback_private_dependencies "
                "WHERE owner_scope=%s AND run_id=%s UNION "
                "SELECT feedback_ref FROM pii.feedback_dispatches WHERE owner_scope=%s "
                "AND request->>'agent_run_id'=%s UNION "
                "SELECT e.feedback_ref FROM pii.feedback_learning_evidence e "
                "WHERE e.owner_scope=%s AND (e.evidence_ref=ANY(%s) OR EXISTS("
                "SELECT 1 FROM pii.runs r WHERE r.owner_scope=e.owner_scope AND r.run_id=%s "
                "AND r.record->'working_state'->'evidence_refs' ? e.evidence_ref))",
                (
                    owner_scope(principal),
                    run_id,
                    owner_scope(principal),
                    run_id,
                    owner_scope(principal),
                    list(refs),
                    run_id,
                ),
            )
        ).fetchall()
        for row in rows:
            live = await (
                await cx.execute(
                    "SELECT pii.feedback_adaptation_admitted(%s,%s) AS live",
                    (owner_scope(principal), row["feedback_ref"]),
                )
            ).fetchone()
            if not settings.enable_feedback_adaptation or not live or not live["live"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, DENIED)

    async def _operation_boundary(
        self,
        connection: Connection,
        principal: Principal,
        operation: RuntimeOperationRecord,
        *,
        finishing: bool,
    ) -> None:
        if finishing and operation.result is None:
            return  # Known charges and content-free denial receipts remain writable.
        prior = await (
            await connection.execute(
                "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                (operation.agent_run_id, operation.operation_ref),
            )
        ).fetchone()
        if prior:
            original = RuntimeOperationRecord.model_validate(prior["record"])
            if original == operation or (
                not finishing
                and original.status == OperationStatus.SUCCEEDED
                and original.request_fingerprint == operation.request_fingerprint
                and original.kind == operation.kind
            ):
                return
        await self._require(connection, principal, operation.agent_run_id)

    async def finish_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
        usage_delta: dict[str, int | float] | None = None,
    ) -> None:
        try:
            await super().finish_operation(principal, operation, usage_delta)
        except PortError as error:
            if error.error.code != DENIED:
                raise
            denied = operation.model_copy(
                update={
                    "status": OperationStatus.FAILED,
                    "result": None,
                    "error": error.error,
                    "error_code": DENIED,
                }
            )
            await super().finish_operation(principal, denied, usage_delta)
            raise

    async def _checkpoint_boundary(self, connection: Connection, record: AgentRunRecord) -> None:
        state = record.working_state
        if (
            set(state) - {"runtime_step_ref"} == {"event_ref", "outcome"}
            and state.get("outcome") == "DENIED"
            and state.get("runtime_step_ref", "learning:" + str(state["event_ref"]))
            == "learning:" + str(state["event_ref"])
        ):
            outcome = await (
                await connection.execute(
                    "SELECT 1 FROM pii.learning_outcomes WHERE owner_scope=%s "
                    "AND event_ref=%s AND outcome='DENIED'",
                    (owner_scope(record.principal), str(state["event_ref"])),
                )
            ).fetchone()
            if outcome:
                return  # Content-free, durably proven veto, not new adaptive output.
        if record.snapshot.status == "FAILED":
            old = await (
                await connection.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s", (record.snapshot.agent_run_id,)
                )
            ).fetchone()
            if old and old["record"]["working_state"] == record.working_state:
                return
        refs = record.working_state.get("evidence_refs", [])
        await self._require(
            connection,
            record.principal,
            record.snapshot.agent_run_id,
            tuple(str(ref) for ref in refs) if isinstance(refs, list) else (),
        )
