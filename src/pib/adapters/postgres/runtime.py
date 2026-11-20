"""Atomic runtime admission, checkpoint, operation ledger and delivery outbox."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from math import isfinite, ulp
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.evidence import append_evidence
from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence, EvidenceKind
from pib.runtime.models import (
    CancelRequest,
    HumanInputRequest,
    ResumeRequest,
    RunSnapshot,
    RunStatus,
    StartRequest,
)
from pib.runtime.policy import compatible, fail, fingerprint
from pib.runtime.records import (
    AgentRunRecord,
    CommandKind,
    InteractionStatus,
    OperationKind,
    OperationStatus,
    PendingInteractionRecord,
    RuntimeOperationRecord,
)

Connection = psycopg.AsyncConnection[dict[str, Any]]
TERMINAL = {RunStatus.COMPLETED, RunStatus.CANCELLED, RunStatus.FAILED}


def _amount(operation: RuntimeOperationRecord, key: str) -> float:
    value = operation.attribution.get(key, 0)
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or value < 0
        or not isfinite(value)
    ):
        raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_RESERVATION")
    return float(value)


async def _command(
    connection: Connection,
    principal: Principal,
    kind: CommandKind,
    scope: str,
    key: str,
    digest: str,
) -> RunSnapshot | None:
    await connection.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
        (owner_scope(principal),),
    )
    # Serialize even nonexistent command keys, using a PostgreSQL transaction lock.
    identity = fingerprint([owner_scope(principal), kind, scope, key])
    await connection.execute("SELECT pg_advisory_xact_lock(%s)", (int(identity[:15], 16),))
    cursor = await connection.execute(
        "SELECT fingerprint,outcome FROM pii.commands WHERE owner_scope=%s AND kind=%s "
        "AND command_scope=%s AND idempotency_key=%s",
        (owner_scope(principal), kind, scope, key),
    )
    row = await cursor.fetchone()
    if row is None:
        return None
    if row["fingerprint"] != digest:
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
    return RunSnapshot.model_validate(row["outcome"])


async def _record_command(
    connection: Connection,
    principal: Principal,
    kind: CommandKind,
    scope: str,
    key: str,
    digest: str,
    snapshot: RunSnapshot,
    interaction_ref: str | None = None,
) -> None:
    await connection.execute(
        "INSERT INTO pii.commands VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (
            owner_scope(principal),
            kind,
            scope,
            key,
            snapshot.agent_run_id,
            digest,
            Jsonb(snapshot.model_dump(mode="json")),
        ),
    )
    await connection.execute(
        "INSERT INTO pii.outbox(run_id,revision,kind,payload) VALUES (%s,%s,%s,%s)",
        (
            snapshot.agent_run_id,
            snapshot.revision,
            kind,
            Jsonb(
                {
                    "interaction_ref": interaction_ref
                    or (snapshot.pending_input.interaction_ref if snapshot.pending_input else None)
                }
            ),
        ),
    )


async def _load(connection: Connection, run_id: str, lock: bool = False) -> AgentRunRecord:
    cursor = await connection.execute(
        "SELECT record FROM pii.runs WHERE run_id=%s" + (" FOR UPDATE" if lock else ""),
        (run_id,),
    )
    row = await cursor.fetchone()
    if row is None:
        raise fail(ErrorCategory.INVALID_OPERATION, "RUN_UNAVAILABLE")
    return AgentRunRecord.model_validate(row["record"])


def _owner(record: AgentRunRecord, principal: Principal) -> None:
    if record.principal != principal:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RUN_UNAVAILABLE")


async def _save(connection: Connection, record: AgentRunRecord, expected_revision: int) -> None:
    record = AgentRunRecord.model_validate_json(record.model_dump_json())
    if record.snapshot.revision != expected_revision + 1:
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "NON_MONOTONIC_REVISION")
    cursor = await connection.execute(
        "UPDATE pii.runs SET record=%s,revision=%s,status=%s,updated_at=now() "
        "WHERE run_id=%s AND revision=%s",
        (
            Jsonb(record.model_dump(mode="json")),
            record.snapshot.revision,
            record.snapshot.status,
            record.snapshot.agent_run_id,
            expected_revision,
        ),
    )
    if cursor.rowcount != 1:
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")


class PostgresRuntimeRepository:
    def __init__(self, database: Database, deployed_versions: VersionEnvelope) -> None:
        self.database = database
        self.deployed_versions = deployed_versions
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None

    async def current_versions(self) -> VersionEnvelope:
        return await self.version_resolver() if self.version_resolver else self.deployed_versions

    def record_versions(self, recorded: VersionEnvelope) -> VersionEnvelope:
        """A switch cannot erase accounting for an already dispatched attempt.

        Only model identity varies at admission. All other deployed contracts must
        still match. The raw attempt gate independently fences subsequent calls.
        """
        if self.version_resolver is None:
            return self.deployed_versions
        return self.deployed_versions.model_copy(
            update={
                "model_provider": recorded.model_provider,
                "model": recorded.model,
            }
        )

    async def _operation_boundary(
        self,
        connection: Connection,
        principal: Principal,
        operation: RuntimeOperationRecord,
        *,
        finishing: bool,
    ) -> None:
        """Application-specific persistence admission; no external calls or mutations."""

    async def _checkpoint_boundary(self, connection: Connection, record: AgentRunRecord) -> None:
        """Application-specific admission before any run row lock."""

    async def load_for_worker(self, run_id: str) -> AgentRunRecord:
        """Private adapter path. Worker must authorize recover before capabilities."""
        async with self.database.transaction() as connection:
            return await _load(connection, run_id)

    @asynccontextmanager
    async def worker_scope(self, run_id: str) -> AsyncIterator[bool]:
        # Session failure/process termination releases this database-owned lock.
        # Revision CAS remains authoritative for every publication.
        async with self.database.transaction() as connection:
            key = int(fingerprint(["worker", run_id])[:15], 16)
            cursor = await connection.execute(
                "SELECT pg_try_advisory_xact_lock(%s) AS acquired", (key,)
            )
            row = await cursor.fetchone()
            assert row is not None
            yield bool(row["acquired"])

    async def deliver_pending(
        self,
        deliver: Callable[[str, str, dict[str, Any]], Awaitable[None]],
    ) -> int:
        delivered = 0
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT id,run_id,kind,payload FROM pii.outbox WHERE NOT delivered "
                "ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 20"
            )
            for row in await cursor.fetchall():
                await deliver(row["run_id"], row["kind"], row["payload"])
                await connection.execute(
                    "UPDATE pii.outbox SET delivered=true WHERE id=%s", (row["id"],)
                )
                delivered += 1
        return delivered

    async def create(
        self,
        request: StartRequest,
        conversation_id: str,
        evidence: ConversationEvidence,
        working_state: dict[str, Any],
    ) -> RunSnapshot:
        request = StartRequest.model_validate_json(request.model_dump_json())
        compatible(request.versions, await self.current_versions())
        digest = fingerprint(request.model_dump(mode="json"))
        if evidence.conversation_id != conversation_id:
            raise fail(ErrorCategory.INVALID_OPERATION, "EVIDENCE_SCOPE_MISMATCH")
        async with self.database.transaction() as connection:
            replay = await _command(
                connection,
                request.principal,
                CommandKind.START,
                conversation_id,
                request.idempotency_key,
                digest,
            )
            if replay is not None:
                return replay
            revoked = await (
                await connection.execute(
                    "SELECT 1 FROM pii.retention_run_revocations WHERE "
                    "owner_scope=%s AND run_id=%s",
                    (owner_scope(request.principal), request.agent_run_id),
                )
            ).fetchone()
            if revoked:
                raise fail(ErrorCategory.INVALID_OPERATION, "RUN_SOURCE_EXPIRED")
            snapshot = RunSnapshot(
                agent_run_id=request.agent_run_id,
                status=RunStatus.CREATED,
                revision=0,
                versions=request.versions,
                usage={},
            )
            now = datetime.now(UTC)
            record = AgentRunRecord(
                snapshot=snapshot,
                principal=request.principal,
                conversation_id=conversation_id,
                agent_definition=request.agent_definition,
                limits=request.limits,
                working_state=working_state,
                created_at=now,
                updated_at=now,
            )
            cursor = await connection.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES (%s,%s,%s,0,'CREATED',%s,%s) ON CONFLICT DO NOTHING",
                (
                    request.agent_run_id,
                    owner_scope(request.principal),
                    conversation_id,
                    Jsonb(record.model_dump(mode="json")),
                    "pib-" + fingerprint(request.agent_run_id),
                ),
            )
            if cursor.rowcount != 1:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RUN_ID_CONFLICT")
            await append_evidence(
                connection, request.principal, evidence, EvidenceKind.USER_EXPRESSION
            )
            await _record_command(
                connection,
                request.principal,
                CommandKind.START,
                conversation_id,
                request.idempotency_key,
                digest,
                snapshot,
            )
            return snapshot

    async def get(self, principal: Principal, run_id: str) -> AgentRunRecord:
        async with self.database.transaction() as connection:
            record = await _load(connection, run_id)
            _owner(record, principal)
            return record

    async def resume_outcome(self, request: ResumeRequest) -> RunSnapshot | None:
        compatible(request.expected_versions, await self.current_versions())
        async with self.database.transaction() as connection:
            record = await _load(connection, request.agent_run_id)
            _owner(record, request.principal)
            return await _command(
                connection,
                request.principal,
                CommandKind.RESUME,
                request.agent_run_id,
                request.idempotency_key,
                fingerprint(request.model_dump(mode="json")),
            )

    async def checkpoint(
        self,
        record: AgentRunRecord,
        expected_revision: int,
        interaction: HumanInputRequest | None = None,
    ) -> None:
        async with self.database.transaction() as connection:
            await self._checkpoint_boundary(connection, record)
            previous = await _load(connection, record.snapshot.agent_run_id, True)
            _owner(previous, record.principal)
            if record.snapshot.status != RunStatus.FAILED:
                compatible(previous.snapshot.versions, await self.current_versions())
            if previous.snapshot.status in TERMINAL:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "TERMINAL_RUN")
            if previous.snapshot.revision != expected_revision:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")
            if (
                record.conversation_id != previous.conversation_id
                or record.agent_definition != previous.agent_definition
                or record.limits != previous.limits
                or record.snapshot.versions != previous.snapshot.versions
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "IMMUTABLE_RUN_ATTRIBUTION")
            for key, value in previous.snapshot.usage.model_dump().items():
                if record.snapshot.usage.model_dump()[key] < value:
                    raise fail(ErrorCategory.INVALID_OPERATION, "USAGE_REGRESSION")
            if (
                record.snapshot.usage.steps > record.limits.max_steps
                or record.snapshot.usage.clarifications > record.limits.max_clarifications
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "STEP_OR_CLARIFICATION_LIMIT")
            if (record.snapshot.status == RunStatus.WAITING_FOR_USER) != (interaction is not None):
                raise fail(ErrorCategory.INVALID_OPERATION, "INTERACTION_REQUIRED")
            if interaction is not None:
                if record.snapshot.pending_input != interaction:
                    raise fail(ErrorCategory.INVALID_OPERATION, "INTERACTION_MISMATCH")
                pending = PendingInteractionRecord(
                    agent_run_id=record.snapshot.agent_run_id,
                    revision=record.snapshot.revision,
                    request=interaction,
                    status=InteractionStatus.OPEN,
                )
                await connection.execute(
                    "INSERT INTO pii.interactions VALUES (%s,%s,'OPEN',%s)",
                    (
                        interaction.interaction_ref,
                        record.snapshot.agent_run_id,
                        Jsonb(pending.model_dump(mode="json")),
                    ),
                )
            if record.snapshot.status in TERMINAL:
                cursor = await connection.execute(
                    "SELECT record FROM pii.interactions WHERE run_id=%s AND status='OPEN' "
                    "FOR UPDATE",
                    (record.snapshot.agent_run_id,),
                )
                for row in await cursor.fetchall():
                    closed = PendingInteractionRecord.model_validate(
                        {**row["record"], "status": InteractionStatus.CANCELLED}
                    )
                    await connection.execute(
                        "UPDATE pii.interactions SET status='CANCELLED',record=%s "
                        "WHERE interaction_ref=%s",
                        (Jsonb(closed.model_dump(mode="json")), closed.request.interaction_ref),
                    )
            await _save(connection, record, expected_revision)

    async def resume(
        self,
        request: ResumeRequest,
        evidence: ConversationEvidence,
        working_state: dict[str, Any],
    ) -> RunSnapshot:
        request = ResumeRequest.model_validate_json(request.model_dump_json())
        compatible(request.expected_versions, await self.current_versions())
        digest = fingerprint(request.model_dump(mode="json"))
        async with self.database.transaction() as connection:
            replay = await _command(
                connection,
                request.principal,
                CommandKind.RESUME,
                request.agent_run_id,
                request.idempotency_key,
                digest,
            )
            if replay is not None:
                return replay
            record = await _load(connection, request.agent_run_id, True)
            _owner(record, request.principal)
            snapshot = record.snapshot
            compatible(snapshot.versions, request.expected_versions)
            if snapshot.status != RunStatus.WAITING_FOR_USER:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RUN_NOT_WAITING")
            if snapshot.revision != request.expected_revision:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")
            pending_input = snapshot.pending_input
            assert pending_input is not None
            if (
                pending_input.interaction_ref != request.response.interaction_ref
                or pending_input.input_schema_version != request.response.input_schema_version
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "INTERACTION_MISMATCH")
            if (
                evidence.conversation_id != record.conversation_id
                or evidence.evidence_ref != request.response.evidence_ref
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "EVIDENCE_SCOPE_MISMATCH")
            cursor = await connection.execute(
                "SELECT record FROM pii.interactions WHERE interaction_ref=%s AND status='OPEN' "
                "FOR UPDATE",
                (pending_input.interaction_ref,),
            )
            row = await cursor.fetchone()
            if row is None:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "INTERACTION_CLOSED")
            pending = PendingInteractionRecord.model_validate(row["record"])
            answered = PendingInteractionRecord.model_validate(
                {
                    **pending.model_dump(),
                    "status": InteractionStatus.ANSWERED,
                    "response_evidence_ref": evidence.evidence_ref,
                    "resume_idempotency_key": request.idempotency_key,
                }
            )
            await append_evidence(
                connection, request.principal, evidence, EvidenceKind.STRUCTURED_USER_RESPONSE
            )
            await connection.execute(
                "UPDATE pii.interactions SET status='ANSWERED',record=%s WHERE interaction_ref=%s",
                (Jsonb(answered.model_dump(mode="json")), pending_input.interaction_ref),
            )
            next_snapshot = RunSnapshot.model_validate(
                {
                    **snapshot.model_dump(),
                    "status": RunStatus.RUNNING,
                    "revision": snapshot.revision + 1,
                    "pending_input": None,
                }
            )
            next_record = AgentRunRecord.model_validate(
                {
                    **record.model_dump(),
                    "snapshot": next_snapshot,
                    "working_state": working_state,
                    "updated_at": datetime.now(UTC),
                }
            )
            await _save(connection, next_record, snapshot.revision)
            await _record_command(
                connection,
                request.principal,
                CommandKind.RESUME,
                request.agent_run_id,
                request.idempotency_key,
                digest,
                next_snapshot,
                pending_input.interaction_ref,
            )
            return next_snapshot

    async def cancel(self, request: CancelRequest) -> RunSnapshot:
        request = CancelRequest.model_validate_json(request.model_dump_json())
        digest = fingerprint(request.model_dump(mode="json"))
        async with self.database.transaction() as connection:
            replay = await _command(
                connection,
                request.principal,
                CommandKind.CANCEL,
                request.agent_run_id,
                request.idempotency_key,
                digest,
            )
            if replay is not None:
                return replay
            record = await _load(connection, request.agent_run_id, True)
            _owner(record, request.principal)
            snapshot = record.snapshot
            if snapshot.revision != request.expected_revision:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")
            if snapshot.status in TERMINAL:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "TERMINAL_RUN")
            if snapshot.pending_input is not None:
                cursor = await connection.execute(
                    "SELECT record FROM pii.interactions WHERE interaction_ref=%s FOR UPDATE",
                    (snapshot.pending_input.interaction_ref,),
                )
                row = await cursor.fetchone()
                assert row is not None
                pending = PendingInteractionRecord.model_validate(row["record"])
                cancelled = PendingInteractionRecord.model_validate(
                    {
                        **pending.model_dump(),
                        "status": InteractionStatus.CANCELLED,
                    }
                )
                await connection.execute(
                    "UPDATE pii.interactions SET status='CANCELLED',record=%s "
                    "WHERE interaction_ref=%s",
                    (Jsonb(cancelled.model_dump(mode="json")), pending.request.interaction_ref),
                )
            next_snapshot = RunSnapshot.model_validate(
                {
                    **snapshot.model_dump(),
                    "status": RunStatus.CANCELLED,
                    "dependency_wait": None,
                    "revision": snapshot.revision + 1,
                    "pending_input": None,
                }
            )
            await _save(
                connection,
                AgentRunRecord.model_validate(
                    {
                        **record.model_dump(),
                        "snapshot": next_snapshot,
                        "updated_at": datetime.now(UTC),
                    }
                ),
                snapshot.revision,
            )
            await _record_command(
                connection,
                request.principal,
                CommandKind.CANCEL,
                request.agent_run_id,
                request.idempotency_key,
                digest,
                next_snapshot,
            )
            return next_snapshot

    async def operation(
        self,
        principal: Principal,
        run_id: str,
        operation_ref: str,
    ) -> RuntimeOperationRecord | None:
        async with self.database.transaction() as connection:
            _owner(await _load(connection, run_id), principal)
            cursor = await connection.execute(
                "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                (run_id, operation_ref),
            )
            row = await cursor.fetchone()
            return RuntimeOperationRecord.model_validate(row["record"]) if row else None

    async def record_not_dispatched(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
    ) -> RuntimeOperationRecord:
        """Atomically record a pre-claim refusal without reserving a provider call.

        Absence of a Runtime claim proves this identity has not dispatched. Any
        existing STARTED claim remains ambiguous; never zero-settle it here.
        """
        if operation.error is None or operation.result is not None:
            raise fail(ErrorCategory.INVALID_OPERATION, "NON_DISPATCH_PROOF_REQUIRED")
        denied = RuntimeOperationRecord.model_validate(
            {
                **operation.model_dump(),
                "request_snapshot": None,
                "result": None,
                "status": OperationStatus.FAILED,
                "attempt_count": 0,
                "usage": {"cost_usd": 0},
                "attribution": {**operation.attribution, "financial_outcome": "NOT_DISPATCHED"},
            }
        )
        async with self.database.transaction() as cx:
            record = await _load(cx, operation.agent_run_id, True)
            _owner(record, principal)
            compatible(record.snapshot.versions, self.record_versions(record.snapshot.versions))
            if record.snapshot.status != RunStatus.RUNNING:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RUN_NOT_RUNNING")
            row = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND operation_ref=%s FOR UPDATE",
                    (operation.agent_run_id, operation.operation_ref),
                )
            ).fetchone()
            if row:
                original = RuntimeOperationRecord.model_validate(row["record"])
                if (
                    original.request_fingerprint != operation.request_fingerprint
                    or original.kind != operation.kind
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                if original.status == OperationStatus.STARTED:
                    raise fail(ErrorCategory.INVALID_OPERATION, "AMBIGUOUS_OPERATION")
                return original
            if await (
                await cx.execute(
                    "SELECT 1 FROM pii.retention_run_revocations "
                    "WHERE owner_scope=%s AND run_id=%s",
                    (owner_scope(principal), operation.agent_run_id),
                )
            ).fetchone():
                raise fail(ErrorCategory.RUN_CANCELLED, "RUN_REVOKED")
            await cx.execute(
                "INSERT INTO pii.operations VALUES (%s,%s,%s,%s)",
                (
                    operation.agent_run_id,
                    operation.operation_ref,
                    operation.request_fingerprint,
                    Jsonb(denied.model_dump(mode="json")),
                ),
            )
            updated = record.model_copy(
                update={
                    "snapshot": record.snapshot.model_copy(
                        update={"revision": record.snapshot.revision + 1}
                    ),
                    "updated_at": datetime.now(UTC),
                }
            )
            await _save(cx, updated, record.snapshot.revision)
            return denied

    async def register_model_child(
        self,
        principal: Principal,
        run_id: str,
        parent_ref: str,
        child_ref: str,
        response_fingerprint: str,
    ) -> RuntimeOperationRecord:
        """Bind one post-response child, without storing output or releasing a hold.

        A STARTED parent still cannot be retried. Its original reservation stays
        inclusive while the separately admitted child runs. No other pending
        operation gains an exception to the uncertainty fence.
        """
        async with self.database.transaction() as cx:
            record = await _load(cx, run_id, True)
            _owner(record, principal)
            if (
                record.snapshot.status != RunStatus.RUNNING
                or record.snapshot.versions.capability_versions.get("model-post-response-child")
                != "v0.1"
                or child_ref != parent_ref + ":post-response:1"
                or len(response_fingerprint) != 64
                or any(c not in "0123456789abcdef" for c in response_fingerprint)
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_CHILD_BINDING_INVALID")
            row = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND operation_ref=%s FOR UPDATE",
                    (run_id, parent_ref),
                )
            ).fetchone()
            parent = RuntimeOperationRecord.model_validate(row["record"]) if row else None
            if (
                parent is None
                or parent.kind != OperationKind.MODEL
                or parent.status != OperationStatus.STARTED
                or parent.attribution.get("model_parent")
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_CHILD_PARENT_INVALID")
            binding = {
                "version": "model-post-response-child-v0.1",
                "operation_ref": child_ref,
                "response_fingerprint": response_fingerprint,
            }
            if parent.attribution.get("model_child", binding) != binding:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "MODEL_CHILD_BINDING_CONFLICT")
            parent = parent.model_copy(
                update={
                    "attribution": {
                        **parent.attribution,
                        "model_child": binding,
                    }
                }
            )
            await cx.execute(
                "UPDATE pii.operations SET record=%s WHERE run_id=%s AND operation_ref=%s",
                (Jsonb(parent.model_dump(mode="json")), run_id, parent_ref),
            )
            return parent

    async def authority_wait_safe(self, principal: Principal, run_id: str) -> bool:
        """Control-only proof, never inference from a missing model receipt."""
        from pib.runtime.policy import deferred_authority

        async with self.database.transaction() as cx:
            record = await _load(cx, run_id, True)
            _owner(record, principal)
            pending = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s AND "
                    "(record->>'status' IN ('STARTED','DEFERRED') OR "
                    "record->'attribution'->>'financial_outcome'='UNRESOLVED')",
                    (run_id,),
                )
            ).fetchall()
            records = [RuntimeOperationRecord.model_validate(row["record"]) for row in pending]
            return (
                record.snapshot.status in {RunStatus.CREATED, RunStatus.RUNNING}
                and all(
                    op.status == OperationStatus.DEFERRED and deferred_authority(op)
                    for op in records
                )
                and sum(int(_amount(op, "token_reservation")) for op in records)
                == record.snapshot.usage.reserved_tokens
                and abs(
                    sum(_amount(op, "cost_reservation") for op in records)
                    - record.snapshot.usage.reserved_cost_usd
                )
                < 1e-9
            )

    async def begin_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
    ) -> RuntimeOperationRecord:
        """Reserve one external attempt, or return a durable identical success.

        An interrupted STARTED model operation is ambiguous and fails closed.
        CANONICALIZE may be reclaimed because its repository has atomic idempotency.
        """
        operation = RuntimeOperationRecord.model_validate_json(operation.model_dump_json())
        async with self.database.transaction() as connection:
            await self._operation_boundary(connection, principal, operation, finishing=False)
            record = await _load(connection, operation.agent_run_id, True)
            _owner(record, principal)
            compatible(record.snapshot.versions, self.record_versions(record.snapshot.versions))
            if record.snapshot.status != RunStatus.RUNNING:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RUN_NOT_RUNNING")
            if await (
                await connection.execute(
                    "SELECT 1 FROM pii.retention_run_revocations "
                    "WHERE owner_scope=%s AND run_id=%s",
                    (owner_scope(principal), operation.agent_run_id),
                )
            ).fetchone():
                raise fail(ErrorCategory.RUN_CANCELLED, "RUN_REVOKED")
            cursor = await connection.execute(
                "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s FOR UPDATE",
                (operation.agent_run_id, operation.operation_ref),
            )
            row = await cursor.fetchone()
            previous = RuntimeOperationRecord.model_validate(row["record"]) if row else None
            if previous:
                if (
                    previous.request_fingerprint != operation.request_fingerprint
                    or previous.kind != operation.kind
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                if previous.status == OperationStatus.SUCCEEDED:
                    return previous
                if (
                    previous.status == OperationStatus.FAILED
                    and previous.error is not None
                    and previous.error.model_execution is not None
                ):
                    return previous  # Reconcile its receipt, then rethrow; no new dispatch.
                if (
                    previous.status == OperationStatus.STARTED
                    and previous.kind != OperationKind.CANONICALIZE
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "AMBIGUOUS_OPERATION")
                if previous.error is not None and previous.status != OperationStatus.DEFERRED:
                    from pib.runtime.policy import retryable

                    if not retryable(previous.error):
                        raise fail(previous.error.category, previous.error.code)
            if await (
                await connection.execute(
                    "SELECT 1 FROM pii.operations WHERE run_id=%s "
                    "AND record->>'error_code'='TOOL_TARIFF_EXCEEDED' LIMIT 1",
                    (operation.agent_run_id,),
                )
            ).fetchone():
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOOL_TARIFF_FROZEN")
            # A new identity/provider cannot bypass retained uncertain external work.
            # Only the exact fixed preadmitted batch may coexist while preparing/dispatching.
            unresolved = await (
                await connection.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND operation_ref<>%s AND (record->>'status' IN ('STARTED','DEFERRED') OR "
                    "(record->>'status'='FAILED' AND "
                    "record->'attribution'->>'financial_outcome'='UNRESOLVED')) "
                    "AND record->>'kind' IN ('MODEL','TOOL')",
                    (operation.agent_run_id, operation.operation_ref),
                )
            ).fetchall()
            batch_ref = operation.attribution.get("batch_ref")
            members = operation.attribution.get("batch_operation_refs")
            child_parent_seen = False
            for pending in unresolved:
                other = RuntimeOperationRecord.model_validate(pending["record"])
                parent_binding = operation.attribution.get("model_parent")
                child_binding = other.attribution.get("model_child")
                if (
                    record.snapshot.versions.capability_versions.get("model-post-response-child")
                    == "v0.1"
                    and operation.kind == other.kind == OperationKind.MODEL
                    and other.status == OperationStatus.STARTED
                    and isinstance(parent_binding, dict)
                    and isinstance(child_binding, dict)
                    and parent_binding
                    == {
                        "operation_ref": other.operation_ref,
                        "request_fingerprint": other.request_fingerprint,
                        "response_fingerprint": child_binding.get("response_fingerprint"),
                    }
                    and child_binding
                    == {
                        "version": "model-post-response-child-v0.1",
                        "operation_ref": operation.operation_ref,
                        "response_fingerprint": parent_binding.get("response_fingerprint"),
                    }
                    and not other.attribution.get("model_parent")
                ):
                    child_parent_seen = True
                    continue
                if not (
                    operation.kind == OperationKind.TOOL
                    and batch_ref
                    and isinstance(members, list)
                    and 2 <= len(members) <= 3
                    and len(set(members)) == len(members)
                    and operation.operation_ref in members
                    and other.operation_ref in members
                    and other.attribution.get("batch_ref") == batch_ref
                    and other.attribution.get("batch_operation_refs") == members
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "UNRESOLVED_EXTERNAL_OPERATION")
            if operation.attribution.get("model_parent") and not child_parent_seen:
                raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_CHILD_PARENT_INVALID")
            # Never expand/change a batch after its first member was reserved.
            if batch_ref:
                batch_rows = await (
                    await connection.execute(
                        "SELECT record FROM pii.operations WHERE run_id=%s "
                        "AND record->'attribution'->>'batch_ref'=%s",
                        (operation.agent_run_id, batch_ref),
                    )
                ).fetchall()
                if any(r["record"]["attribution"].get("dispatch_started") for r in batch_rows):
                    raise fail(ErrorCategory.INVALID_OPERATION, "TOOL_BATCH_ALREADY_DISPATCHED")
                if any(
                    r["record"]["attribution"].get("batch_operation_refs") != members
                    for r in batch_rows
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "TOOL_BATCH_CONFLICT")
            if previous and previous.status == OperationStatus.DEFERRED:
                from pib.runtime.policy import authority_unavailable, deferred_authority

                wait = record.snapshot.dependency_wait
                if (
                    record.snapshot.versions.capability_versions.get("platform-iam") != "v0.3"
                    or not deferred_authority(previous)
                    or wait is None
                    or wait.not_before > datetime.now(UTC)
                    or not authority_unavailable(wait.reason)
                    or (
                        wait.reason.model_execution is not None
                        and wait.reason.model_execution.operation_ref != operation.operation_ref
                    )
                    or record.snapshot.authority_wait_deadline is None
                    or record.snapshot.authority_wait_deadline <= datetime.now(UTC)
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_DEFERRED_OPERATION")
                resumed = previous.model_copy(
                    update={
                        "status": OperationStatus.STARTED,
                        "error": None,
                        "error_code": None,
                        "usage": {},
                        "attribution": {
                            k: v
                            for k, v in previous.attribution.items()
                            if k not in {"financial_outcome", "model_execution_phase"}
                        },
                    }
                )
                await connection.execute(
                    "UPDATE pii.operations SET record=%s WHERE run_id=%s AND operation_ref=%s",
                    (
                        Jsonb(resumed.model_dump(mode="json")),
                        operation.agent_run_id,
                        operation.operation_ref,
                    ),
                )
                cleared = record.model_copy(
                    update={
                        "snapshot": record.snapshot.model_copy(
                            update={
                                "dependency_wait": None,
                                "revision": record.snapshot.revision + 1,
                            }
                        ),
                        "updated_at": datetime.now(UTC),
                    }
                )
                await _save(connection, cleared, record.snapshot.revision)
                return resumed
            from pib.runtime.feasibility import check_run_sequence

            check_run_sequence(record, operation)
            attempt = (previous.attempt_count if previous else 0) + 1
            limits = record.limits
            usage = record.snapshot.usage.model_dump()
            if attempt > limits.max_attempts:
                raise fail(ErrorCategory.MODEL_UNAVAILABLE, "RETRY_EXHAUSTED")
            if operation.kind == OperationKind.MODEL:
                if usage["model_calls"] >= limits.max_model_calls:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "MODEL_CALL_LIMIT")
                usage["model_calls"] += 1
            elif operation.kind == OperationKind.CONTEXT:
                if usage["context_calls"] + usage["tool_calls"] >= limits.max_tool_calls:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPABILITY_CALL_LIMIT")
                usage["context_calls"] += 1
            elif operation.kind == OperationKind.TOOL:
                if (
                    _amount(operation, "operation_timeout_seconds")
                    > limits.operation_timeout_seconds
                ):
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOOL_TIMEOUT_LIMIT")
                if usage["context_calls"] + usage["tool_calls"] >= limits.max_tool_calls:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CAPABILITY_CALL_LIMIT")
                usage["tool_calls"] += 1
            if usage["input_tokens"] + usage["output_tokens"] >= limits.max_total_tokens:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOKEN_LIMIT")
            if usage["cost_usd"] >= limits.max_cost_usd:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "COST_LIMIT")
            tokens = int(_amount(operation, "token_reservation"))
            cost = _amount(operation, "cost_reservation")
            if tokens < 0 or cost < 0:
                raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_RESERVATION")
            if (
                usage["input_tokens"] + usage["output_tokens"] + usage["reserved_tokens"] + tokens
                > limits.max_total_tokens
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOKEN_LIMIT")
            if usage["cost_usd"] + usage["reserved_cost_usd"] + cost > limits.max_cost_usd:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "COST_LIMIT")
            from pib.runtime.policy import model_output_ceiling

            if int(_amount(operation, "max_output_tokens")) > model_output_ceiling(
                limits, operation
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "OUTPUT_TOKEN_LIMIT")
            usage["reserved_tokens"] += tokens
            usage["reserved_cost_usd"] += cost
            usage["attempts"] += 1
            usage["retries"] += int(attempt > 1)
            started = RuntimeOperationRecord.model_validate(
                {
                    **operation.model_dump(),
                    "attempt_count": attempt,
                    "status": OperationStatus.STARTED,
                }
            )
            await connection.execute(
                "INSERT INTO pii.operations VALUES (%s,%s,%s,%s) "
                "ON CONFLICT (run_id,operation_ref) DO UPDATE SET record=EXCLUDED.record",
                (
                    operation.agent_run_id,
                    operation.operation_ref,
                    operation.request_fingerprint,
                    Jsonb(started.model_dump(mode="json")),
                ),
            )
            next_snapshot = RunSnapshot.model_validate(
                {
                    **record.snapshot.model_dump(),
                    "revision": record.snapshot.revision + 1,
                    "usage": usage,
                }
            )
            await _save(
                connection,
                AgentRunRecord.model_validate(
                    {
                        **record.model_dump(),
                        "snapshot": next_snapshot,
                        "updated_at": datetime.now(UTC),
                    }
                ),
                record.snapshot.revision,
            )
            return started

    async def mark_batch_dispatched(
        self,
        principal: Principal,
        run_id: str,
        batch_ref: str,
        operation_refs: tuple[str, ...],
    ) -> None:
        async with self.database.transaction() as connection:
            record = await _load(connection, run_id, True)
            _owner(record, principal)
            compatible(record.snapshot.versions, self.record_versions(record.snapshot.versions))
            if record.snapshot.status != RunStatus.RUNNING:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RUN_NOT_RUNNING")
            rows = await (
                await connection.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND record->'attribution'->>'batch_ref'=%s FOR UPDATE",
                    (run_id, batch_ref),
                )
            ).fetchall()
            members = [RuntimeOperationRecord.model_validate(r["record"]) for r in rows]
            if not (
                2 <= len(operation_refs) <= 3
                and len(set(operation_refs)) == len(operation_refs)
                and {m.operation_ref for m in members} == set(operation_refs)
                and all(
                    m.kind == OperationKind.TOOL
                    and m.attribution.get("batch_operation_refs") == list(operation_refs)
                    and m.status in {OperationStatus.STARTED, OperationStatus.SUCCEEDED}
                    for m in members
                )
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "TOOL_BATCH_NOT_FULLY_ADMITTED")
            for member in members:
                marked = member.model_copy(
                    update={
                        "attribution": {
                            **member.attribution,
                            "dispatch_started": True,
                        }
                    }
                )
                await connection.execute(
                    "UPDATE pii.operations SET record=%s WHERE run_id=%s AND operation_ref=%s",
                    (Jsonb(marked.model_dump(mode="json")), run_id, member.operation_ref),
                )

    async def finish_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
        usage_delta: dict[str, int | float] | None = None,
    ) -> None:
        operation = RuntimeOperationRecord.model_validate(
            {
                **operation.model_dump(),
                "usage": usage_delta or operation.usage,
            }
        )
        if operation.status == OperationStatus.STARTED:
            raise fail(ErrorCategory.INVALID_OPERATION, "OPERATION_NOT_FINISHED")
        async with self.database.transaction() as connection:
            await self._operation_boundary(connection, principal, operation, finishing=True)
            record = await _load(connection, operation.agent_run_id, True)
            _owner(record, principal)
            cursor = await connection.execute(
                "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s FOR UPDATE",
                (operation.agent_run_id, operation.operation_ref),
            )
            row = await cursor.fetchone()
            if row is None:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "OPERATION_NOT_STARTED")
            previous = RuntimeOperationRecord.model_validate(row["record"])
            if previous == operation:
                return
            if (
                previous.status != OperationStatus.STARTED
                or previous.attempt_count != operation.attempt_count
                or previous.request_fingerprint != operation.request_fingerprint
                or previous.kind != operation.kind
                or previous.request_snapshot != operation.request_snapshot
            ):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_OPERATION")
            if previous.attribution.get("model_child") is not None:
                if (
                    operation.attribution.get("model_child", previous.attribution["model_child"])
                    != (previous.attribution["model_child"])
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "MODEL_CHILD_BINDING_CONFLICT")
                operation = operation.model_copy(
                    update={
                        "attribution": {
                            **operation.attribution,
                            "model_child": previous.attribution["model_child"],
                        }
                    }
                )
            usage = record.snapshot.usage.model_dump()
            outcome = operation.attribution.get("financial_outcome")
            unresolved = outcome == "UNRESOLVED" or (
                outcome is None
                and operation.error_code
                in {"MODEL_TIMEOUT", "provider_timeout", "provider_connection"}
            )
            if operation.status == OperationStatus.DEFERRED:
                from pib.runtime.policy import deferred_authority

                if (
                    not deferred_authority(operation)
                    or (usage_delta or {}).get("cost_usd") is not None
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_DEFERRED_OPERATION")
            if not unresolved and operation.status != OperationStatus.DEFERRED:
                usage["reserved_tokens"] -= int(_amount(previous, "token_reservation"))
                prior_reservation = usage["reserved_cost_usd"]
                settled_reservation = _amount(previous, "cost_reservation")
                remainder = max(0.0, prior_reservation - settled_reservation)
                if (
                    usage["reserved_tokens"] == 0
                    and 0 < remainder <= 4 * ulp(prior_reservation)
                    and (
                        await (
                            await connection.execute(
                                "SELECT 1 FROM pii.operations WHERE run_id=%s "
                                "AND operation_ref<>%s "
                                "AND (record->>'status' IN ('STARTED','DEFERRED') OR "
                                "record->'attribution'->>'financial_outcome'='UNRESOLVED' OR "
                                "(record->>'status'='FAILED' AND record->>'error_code' IN "
                                "('MODEL_TIMEOUT','provider_timeout','provider_connection') AND "
                                "record->'attribution'->>'financial_outcome' IS NULL)) LIMIT 1",
                                (operation.agent_run_id, operation.operation_ref),
                            )
                        ).fetchone()
                    )
                    is None
                ):
                    # Overlapping reservations can leave a few floating point units
                    # after the last settlement. An outstanding receipt always wins.
                    remainder = 0.0
                usage["reserved_cost_usd"] = remainder
            for key, delta in (usage_delta or {}).items():
                if key not in {"input_tokens", "output_tokens", "cost_usd", "latency_ms"}:
                    raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_USAGE_DELTA")
                if delta < 0:
                    raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_USAGE_DELTA")
                usage[key] += delta
            await connection.execute(
                "UPDATE pii.operations SET record=%s WHERE run_id=%s AND operation_ref=%s",
                (
                    Jsonb(operation.model_dump(mode="json")),
                    operation.agent_run_id,
                    operation.operation_ref,
                ),
            )
            next_snapshot = RunSnapshot.model_validate(
                {
                    **record.snapshot.model_dump(),
                    "revision": record.snapshot.revision + 1,
                    "usage": usage,
                }
            )
            if operation.status == OperationStatus.DEFERRED:
                from pib.runtime.policy import authority_pause

                assert operation.error is not None
                paused = authority_pause(next_snapshot, operation.error)
                next_snapshot = paused or next_snapshot.model_copy(update={"dependency_wait": None})
            await _save(
                connection,
                AgentRunRecord.model_validate(
                    {
                        **record.model_dump(),
                        "snapshot": next_snapshot,
                        "updated_at": datetime.now(UTC),
                    }
                ),
                record.snapshot.revision,
            )
