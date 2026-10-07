import hashlib
import json

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.core.canonicalization import (
    CanonicalCommit,
    CanonicalIntent,
    CanonicalizationResult,
    CanonicalReceipt,
)
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail


class PostgresCanonicalIntentRepository:
    def __init__(self, database: Database, runtime_run_id: str | None = None) -> None:
        self.database = database
        self.runtime_run_id = runtime_run_id

    async def lookup_operation(
        self,
        principal: Principal,
        conversation_id: str,
        idempotency_key: str,
        request_fingerprint: str,
    ) -> CanonicalizationResult | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT fingerprint, receipt FROM pii.canonical_operations "
                "WHERE owner_scope=%s AND conversation_id=%s AND idempotency_key=%s",
                (owner_scope(principal), conversation_id, idempotency_key),
            )
            row = await cursor.fetchone()
            if row is None:
                return None
            if row["fingerprint"] != request_fingerprint:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
            return CanonicalizationResult(
                receipt=CanonicalReceipt.model_validate(row["receipt"]), replayed=True
            )

    async def commit_next(self, command: CanonicalCommit) -> CanonicalizationResult:
        command = CanonicalCommit.model_validate_json(command.model_dump_json())
        candidate = command.accepted
        principal = Principal.model_validate(candidate.committed_by.model_dump())
        scope = owner_scope(principal)
        conversation = candidate.conversation_id
        async with self.database.transaction() as connection:
            if self.runtime_run_id is not None:
                # Order cancel vs canonical commit at the same PostgreSQL row.
                # A previously committed receipt is still replayable after cancel.
                cursor = await connection.execute(
                    "SELECT status,owner_scope,conversation_id FROM pii.runs "
                    "WHERE run_id=%s FOR UPDATE",
                    (self.runtime_run_id,),
                )
                run = await cursor.fetchone()
                if (
                    run is None
                    or run["owner_scope"] != scope
                    or run["conversation_id"] != conversation
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RUN_UNAVAILABLE")
                if run["status"] != "RUNNING":
                    cursor = await connection.execute(
                        "SELECT fingerprint,receipt FROM pii.canonical_operations "
                        "WHERE owner_scope=%s AND conversation_id=%s AND idempotency_key=%s",
                        (scope, conversation, command.idempotency_key),
                    )
                    previous = await cursor.fetchone()
                    if previous is None:
                        raise fail(ErrorCategory.RUN_CANCELLED, "CANONICAL_RUN_NOT_RUNNING")
                    if previous["fingerprint"] != command.request_fingerprint:
                        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                    return CanonicalizationResult(
                        receipt=CanonicalReceipt.model_validate(previous["receipt"]),
                        replayed=True,
                    )
            await connection.execute(
                "INSERT INTO pii.canonical_heads(owner_scope,conversation_id) VALUES (%s,%s) "
                "ON CONFLICT DO NOTHING",
                (scope, conversation),
            )
            cursor = await connection.execute(
                "SELECT version FROM pii.canonical_heads WHERE owner_scope=%s "
                "AND conversation_id=%s FOR UPDATE",
                (scope, conversation),
            )
            head = await cursor.fetchone()
            assert head is not None
            cursor = await connection.execute(
                "SELECT fingerprint,receipt FROM pii.canonical_operations WHERE owner_scope=%s "
                "AND conversation_id=%s AND idempotency_key=%s",
                (scope, conversation, command.idempotency_key),
            )
            previous = await cursor.fetchone()
            if previous is not None:
                if previous["fingerprint"] != command.request_fingerprint:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                return CanonicalizationResult(
                    receipt=CanonicalReceipt.model_validate(previous["receipt"]), replayed=True
                )
            if (head["version"] or None) != command.expected_current_version:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_CANONICAL_VERSION")
            version = head["version"] + 1
            canonical_ref = (
                "intent:"
                + hashlib.sha256(
                    json.dumps(
                        [principal.tenant_id, principal.user_id, conversation],
                        separators=(",", ":"),
                        ensure_ascii=False,
                    ).encode("utf-8")
                ).hexdigest()
            )
            intent = CanonicalIntent(
                **candidate.model_dump(), canonical_ref=canonical_ref, version=version
            )
            receipt = CanonicalReceipt(
                canonical_ref=canonical_ref, version=version, operation_ref=candidate.operation_ref
            )
            await connection.execute(
                "INSERT INTO pii.canonical_versions VALUES (%s,%s,%s,%s)",
                (scope, conversation, version, Jsonb(intent.model_dump(mode="json"))),
            )
            await connection.execute(
                "INSERT INTO pii.canonical_operations VALUES (%s,%s,%s,%s,%s)",
                (
                    scope,
                    conversation,
                    command.idempotency_key,
                    command.request_fingerprint,
                    Jsonb(receipt.model_dump(mode="json")),
                ),
            )
            await connection.execute(
                "UPDATE pii.canonical_heads SET version=%s WHERE owner_scope=%s "
                "AND conversation_id=%s",
                (version, scope, conversation),
            )
            return CanonicalizationResult(receipt=receipt, replayed=False)

    async def current(self, principal: Principal, conversation_id: str) -> CanonicalIntent | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT body FROM pii.canonical_versions WHERE owner_scope=%s "
                "AND conversation_id=%s ORDER BY version DESC LIMIT 1",
                (owner_scope(principal), conversation_id),
            )
            row = await cursor.fetchone()
            return CanonicalIntent.model_validate(row["body"]) if row else None

    async def get_version(
        self, principal: Principal, conversation_id: str, version: int
    ) -> CanonicalIntent | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT body FROM pii.canonical_versions WHERE owner_scope=%s "
                "AND conversation_id=%s AND version=%s",
                (owner_scope(principal), conversation_id, version),
            )
            row = await cursor.fetchone()
            return CanonicalIntent.model_validate(row["body"]) if row else None
