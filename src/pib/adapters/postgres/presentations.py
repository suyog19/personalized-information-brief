from uuid import uuid4

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.presentation.models import PresentationKey, StoredPresentation
from pib.identity.models import Principal


class PostgresIntentPresentationRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def request(self, principal: Principal, key: PresentationKey) -> None:
        """Idempotent durable demand marker; no generation or lease reset on reads."""
        async with self.database.transaction() as connection:
            await connection.execute(
                "INSERT INTO pii.intent_presentations "
                "(owner_scope,presentation_key,key_metadata,lease_token,lease_until) "
                "VALUES (%s,%s,%s,'',now()) ON CONFLICT DO NOTHING",
                (owner_scope(principal), key.fingerprint, Jsonb(key.model_dump(mode="json"))),
            )

    async def get(
        self,
        principal: Principal,
        key: PresentationKey,
    ) -> StoredPresentation | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT body FROM pii.intent_presentations "
                "WHERE owner_scope=%s AND presentation_key=%s AND body IS NOT NULL",
                (owner_scope(principal), key.fingerprint),
            )
            row = await cursor.fetchone()
            if row is None:
                return None
            value = StoredPresentation.model_validate(row["body"])
            if value.key != key:
                raise ValueError("stored presentation key mismatch")
            return value

    async def claim(self, principal: Principal, key: PresentationKey) -> str | None:
        token = uuid4().hex
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "INSERT INTO pii.intent_presentations "
                "(owner_scope,presentation_key,key_metadata,lease_token,lease_until) "
                "VALUES (%s,%s,%s,%s,now()+interval '10 minutes') "
                "ON CONFLICT (owner_scope,presentation_key) DO UPDATE "
                "SET lease_token=EXCLUDED.lease_token,lease_until=EXCLUDED.lease_until, "
                "updated_at=now() WHERE pii.intent_presentations.body IS NULL "
                "AND pii.intent_presentations.lease_until < now() RETURNING lease_token",
                (
                    owner_scope(principal),
                    key.fingerprint,
                    Jsonb(key.model_dump(mode="json")),
                    token,
                ),
            )
            return token if await cursor.fetchone() else None

    async def put(self, principal: Principal, value: StoredPresentation, lease: str) -> bool:
        value = StoredPresentation.model_validate_json(value.model_dump_json())
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "UPDATE pii.intent_presentations SET body=%s,updated_at=now() "
                "WHERE owner_scope=%s AND presentation_key=%s AND lease_token=%s "
                "AND body IS NULL AND lease_until > now() RETURNING presentation_key",
                (
                    Jsonb(value.model_dump(mode="json")),
                    owner_scope(principal),
                    value.key.fingerprint,
                    lease,
                ),
            )
            return await cursor.fetchone() is not None
