from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row

from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail, fingerprint


def owner_scope(principal: Principal) -> str:
    # Tagged tuple, including None, avoids tenant-null/empty/sentinel collisions.
    return fingerprint([principal.tenant_id, principal.user_id])


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[psycopg.AsyncConnection[dict[str, Any]]]:
        try:
            async with await psycopg.AsyncConnection.connect(
                self.dsn, row_factory=dict_row, connect_timeout=5
            ) as connection:
                async with connection.transaction():
                    await connection.execute("SET LOCAL statement_timeout = '15s'")
                    yield connection
        except psycopg.Error:
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "postgres_unavailable") from None

    async def migrate(self, path: Path) -> None:
        async with self.transaction() as connection:
            await connection.execute("SELECT pg_advisory_xact_lock(710011)")
            version = int(path.name.split("_", 1)[0])
            cursor = await connection.execute("SELECT to_regclass('pii.schema_migrations')")
            existing = await cursor.fetchone()
            if existing is not None and existing["to_regclass"] is not None:
                cursor = await connection.execute(
                    "SELECT version FROM pii.schema_migrations WHERE version=%s",
                    (version,),
                )
                if await cursor.fetchone() is not None:
                    return
            await connection.execute(path.read_text(encoding="utf-8"))

    async def migrate_all(self, directory: Path) -> None:
        for path in sorted(directory.glob("*.sql")):
            await self.migrate(path)
