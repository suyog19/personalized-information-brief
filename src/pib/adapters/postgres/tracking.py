from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.models import ProductError, ResponseCommand, TrackingRecord, TrackingView
from pib.identity.models import Principal


class PostgresTrackingRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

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
                "SELECT record FROM pii.tracking WHERE id=%s AND owner_scope=%s",
                (tracking_id, owner_scope(principal)),
            )
            row = await cursor.fetchone()
            return TrackingRecord.model_validate(row["record"]) if row else None

    async def admitted(self, principal: Principal, tracking_id: str) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,'{admitted}','true'), "
                "updated_at=now() WHERE id=%s AND owner_scope=%s",
                (tracking_id, owner_scope(principal)),
            )

    async def project(
        self,
        principal: Principal,
        tracking_id: str,
        view: TrackingView,
        canonical_ref: str | None = None,
        canonical_version: int | None = None,
        run_revision: int = 0,
    ) -> None:
        async with self.database.transaction() as connection:
            await connection.execute(
                "UPDATE pii.tracking SET record=record || %s, updated_at=now() "
                "WHERE id=%s AND owner_scope=%s "
                "AND COALESCE((record->>'projected_revision')::bigint,0)<=%s",
                (
                    Jsonb(
                        {
                            "state": view.state,
                            "canonical_ref": canonical_ref,
                            "canonical_version": canonical_version,
                            "projected_revision": run_revision,
                        }
                    ),
                    tracking_id,
                    owner_scope(principal),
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
                "SELECT id FROM pii.tracking WHERE id=%s AND owner_scope=%s FOR UPDATE",
                (command.tracking_id, owner_scope(command.request.principal)),
            )
            if await cursor.fetchone() is None:
                raise ProductError("NOT_FOUND")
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
                "SELECT command FROM pii.tracking_responses WHERE tracking_id=%s "
                "AND owner_scope=%s AND command->>'dispatched'='false'",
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
