from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.models import (
    ChangeCommand,
    ProductError,
    ResponseCommand,
    TrackingRecord,
    TrackingView,
)
from pib.identity.models import Principal


class PostgresTrackingRepository:
    async def presentation_records(self, after: str | None) -> tuple[TrackingRecord, ...]:
        # Private monolith reconciliation, never exposed as an unscoped API read.
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT t.record FROM pii.tracking t WHERE t.removed_at IS NULL "
                "AND t.id > %s AND (t.record->>'state'='working' "
                "OR (t.record->>'state'='needs_input' AND EXISTS ("
                "SELECT 1 FROM pii.tracking_responses r WHERE r.tracking_id=t.id "
                "AND r.owner_scope=t.owner_scope "
                "AND r.command->'request'->>'agent_run_id'=t.record->'start'->>'agent_run_id' "
                "AND (r.command->'request'->>'expected_revision')::bigint "
                ">= (t.record->>'projected_revision')::bigint)) "
                "OR (t.record->>'state'='saved' AND EXISTS ("
                "SELECT 1 FROM pii.intent_presentations p WHERE p.owner_scope=t.owner_scope "
                "AND p.body IS NULL "
                "AND p.key_metadata->>'canonical_ref'=t.record->>'canonical_ref' "
                "AND p.key_metadata->>'canonical_version'=t.record->>'canonical_version'))) "
                "ORDER BY t.id LIMIT 100",
                (after or "",),
            )
            return tuple(
                TrackingRecord.model_validate(row["record"]) for row in await cursor.fetchall()
            )

    def __init__(self, database: Database) -> None:
        self.database = database

    async def task_for_run(self, principal: Principal, run_id: str) -> str | None:
        """Resolve a trusted runtime run to its active, owned consumption task."""
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT id FROM pii.tracking WHERE owner_scope=%s AND removed_at IS NULL "
                "AND record->'start'->>'agent_run_id'=%s ORDER BY id LIMIT 1",
                (owner_scope(principal), run_id),
            )
            row = await cursor.fetchone()
            return str(row["id"]) if row else None

    async def create(self, record: TrackingRecord) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "INSERT INTO pii.tracking(id,owner_scope,record) VALUES (%s,%s,%s)",
                (
                    record.id,
                    owner_scope(record.start.principal),
                    Jsonb(record.model_dump(mode="json")),
                ),
            )

    async def get(self, principal: Principal, tracking_id: str) -> TrackingRecord | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s "
                "AND removed_at IS NULL",
                (tracking_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            return TrackingRecord.model_validate(row["record"]) if row else None

    async def admitted(self, principal: Principal, tracking_id: str, run_id: str) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,'{admitted}','true'), "
                "updated_at=now() WHERE id=%s AND owner_scope=%s AND removed_at IS NULL "
                "AND record->'start'->>'agent_run_id'=%s",
                (tracking_id, owner_scope(principal), run_id),
            )

    async def project(
        self,
        principal: Principal,
        tracking_id: str,
        view: TrackingView,
        canonical_ref: str | None = None,
        canonical_version: int | None = None,
        run_revision: int = 0,
        *,
        run_id: str,
    ) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking SET record=record || %s, updated_at=now() "
                "WHERE id=%s AND owner_scope=%s AND removed_at IS NULL "
                "AND record->'start'->>'agent_run_id'=%s "
                "AND COALESCE((record->>'projected_revision')::bigint,0)<%s",
                (
                    Jsonb(
                        {
                            "state": view.state,
                            "projected_revision": run_revision,
                            **(
                                {
                                    "canonical_ref": canonical_ref,
                                    "canonical_version": canonical_version,
                                }
                                if canonical_ref is not None
                                else {}
                            ),
                        }
                    ),
                    tracking_id,
                    owner_scope(principal),
                    run_id,
                    run_revision,
                ),
            )

    async def response(
        self,
        principal: Principal,
        tracking_id: str,
        question_id: str,
    ) -> ResponseCommand | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT command FROM pii.tracking_responses WHERE tracking_id=%s "
                "AND question_id=%s AND owner_scope=%s",
                (tracking_id, question_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            return ResponseCommand.model_validate(row["command"]) if row else None

    async def reserve_response(self, command: ResponseCommand) -> ResponseCommand:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (command.tracking_id, owner_scope(command.request.principal)),
            )
            tracking = await cursor.fetchone()
            if tracking is None:
                raise ProductError("NOT_FOUND")
            if tracking["record"]["start"]["agent_run_id"] != command.request.agent_run_id:
                raise ProductError("CONFLICT")
            cursor = await connection.execute(
                "SELECT command FROM pii.tracking_responses "
                "WHERE tracking_id=%s AND question_id=%s",
                (command.tracking_id, command.question_id),
            )
            row = await cursor.fetchone()
            if row:
                prior = ResponseCommand.model_validate(row["command"])
                if prior.answer_fingerprint != command.answer_fingerprint:
                    raise ProductError("CONFLICT")
                return prior
            await connection.execute(
                "INSERT INTO pii.tracking_responses VALUES (%s,%s,%s,%s)",
                (
                    command.tracking_id,
                    command.question_id,
                    owner_scope(command.request.principal),
                    Jsonb(command.model_dump(mode="json")),
                ),
            )
            return command

    async def pending(self, principal: Principal, tracking_id: str) -> tuple[ResponseCommand, ...]:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT r.command FROM pii.tracking_responses r "
                "JOIN pii.tracking t ON t.id=r.tracking_id "
                "WHERE r.tracking_id=%s AND r.owner_scope=%s AND t.removed_at IS NULL "
                "AND r.command->>'dispatched'='false' "
                "AND r.command->'request'->>'agent_run_id'=t.record->'start'->>'agent_run_id'",
                (tracking_id, owner_scope(principal)),
            )
            return tuple(
                ResponseCommand.model_validate(row["command"]) for row in await cursor.fetchall()
            )

    async def dispatched(self, command: ResponseCommand) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking_responses SET "
                "command=jsonb_set(command,'{dispatched}','true') "
                "WHERE tracking_id=%s AND question_id=%s AND owner_scope=%s",
                (command.tracking_id, command.question_id, owner_scope(command.request.principal)),
            )

    async def list(self, principal: Principal) -> tuple[TrackingRecord, ...]:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE owner_scope=%s AND removed_at IS NULL "
                "ORDER BY updated_at DESC, id DESC",
                (owner_scope(principal),),
            )
            return tuple(
                TrackingRecord.model_validate(row["record"]) for row in await cursor.fetchall()
            )

    async def change(self, principal: Principal, command: ChangeCommand) -> TrackingRecord:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (command.tracking_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            if row is None:
                raise ProductError("NOT_FOUND")
            current = TrackingRecord.model_validate(row["record"])
            cursor = await connection.execute(
                "SELECT command FROM pii.tracking_changes "
                "WHERE tracking_id=%s AND expected_token=%s",
                (command.tracking_id, command.expected_token),
            )
            prior = await cursor.fetchone()
            if prior:
                accepted = ChangeCommand.model_validate(prior["command"])
                if accepted.message_fingerprint != command.message_fingerprint:
                    raise ProductError("CONFLICT")
                return current
            if current.edit_token != command.expected_token or current.state not in {
                "saved",
                "error",
            }:
                raise ProductError("CONFLICT")
            if (
                current.canonical_version != command.record.canonical_version
                or current.canonical_ref != command.record.canonical_ref
                or current.id != command.record.id
                or current.start.principal != command.record.start.principal
                or current.start.input["conversation_id"]
                != command.record.start.input["conversation_id"]
                or command.record.start.input.get("revision_base_version")
                != current.canonical_version
            ):
                raise ProductError("CONFLICT")
            await connection.execute(
                "INSERT INTO pii.tracking_changes VALUES (%s,%s,%s)",
                (
                    command.tracking_id,
                    command.expected_token,
                    Jsonb(command.model_dump(mode="json")),
                ),
            )
            await connection.execute(
                "UPDATE pii.tracking SET record=%s,updated_at=now() WHERE id=%s",
                (Jsonb(command.record.model_dump(mode="json")), command.tracking_id),
            )
            return command.record

    async def remove(self, principal: Principal, tracking_id: str) -> TrackingRecord:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s FOR UPDATE",
                (tracking_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            if row is None:
                raise ProductError("NOT_FOUND")
            record = TrackingRecord.model_validate(row["record"])
            if record.removal_completed:
                raise ProductError("NOT_FOUND")
            if record.removed_at is not None:
                return record
            cursor = await connection.execute(
                "UPDATE pii.tracking SET removed_at=now(),updated_at=now(), "
                "record=jsonb_set(record,'{removed_at}',to_jsonb(now())) "
                "WHERE id=%s AND owner_scope=%s AND removed_at IS NULL RETURNING record",
                (tracking_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            assert row is not None
            return TrackingRecord.model_validate(row["record"])

    async def complete_removal(self, record: TrackingRecord) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,'{removal_completed}','true') "
                "WHERE id=%s AND owner_scope=%s AND removed_at IS NOT NULL "
                "AND record->'start'->>'agent_run_id'=%s",
                (record.id, owner_scope(record.start.principal), record.start.agent_run_id),
            )

    async def pending_removals(self) -> tuple[TrackingRecord, ...]:
        # Private application recovery path; the persisted principal is still
        # authorized by Runtime. Never expose these records through Product API.
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT record FROM pii.tracking WHERE removed_at IS NOT NULL "
                "AND COALESCE(record->>'removal_completed','false')='false' "
                "ORDER BY removed_at, id LIMIT 100"
            )
            return tuple(
                TrackingRecord.model_validate(row["record"]) for row in await cursor.fetchall()
            )
