import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool, PoolClosed, PoolTimeout, TooManyRequests

from pib.adapters.postgres.pool import PoolSettings, reset_connection
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail, fingerprint


def owner_scope(principal: Principal) -> str:
    # Tagged tuple, including None, avoids tenant-null/empty/sentinel collisions.
    return fingerprint([principal.tenant_id, principal.user_id])


class Database:
    def __init__(self, dsn: str, *, pool_settings: PoolSettings | None = None) -> None:
        self.dsn = dsn
        self.pool_settings = pool_settings or PoolSettings()
        self._pool: AsyncConnectionPool[psycopg.AsyncConnection[dict[str, Any]]] | None = None
        self._pool_loop: asyncio.AbstractEventLoop | None = None

    async def open(self) -> None:
        """Open once on the persistent application loop, before accepting work."""
        if not self.pool_settings.enabled:
            return
        loop = asyncio.get_running_loop()
        if self._pool_loop is not None:
            if self._pool_loop is not loop:
                raise RuntimeError("Database pool belongs to another event loop")
            if self._pool is not None and self._pool.closed:
                raise RuntimeError("Closed Database requires a new lifecycle instance")
            return
        settings = self.pool_settings
        pool = AsyncConnectionPool(
            self.dsn,
            kwargs=dict(row_factory=dict_row, connect_timeout=5, prepare_threshold=None),
            min_size=settings.min_size,
            max_size=settings.max_size,
            timeout=settings.acquire_timeout_seconds,
            max_waiting=settings.max_waiting,
            max_lifetime=600,
            max_idle=60,
            reconnect_timeout=3,
            num_workers=1,
            open=False,
            reset=reset_connection,
            check=AsyncConnectionPool.check_connection,
        )
        self._pool_loop = loop
        self._pool = pool
        try:
            await pool.open(wait=True, timeout=5)
        except BaseException:
            await self.close()
            raise

    async def close(self) -> None:
        if self._pool_loop is None:
            return
        if asyncio.get_running_loop() is not self._pool_loop:
            raise RuntimeError("Database pool must close on its owning event loop")
        if self._pool is not None:
            await self._pool.close(timeout=5)
        # Keep the closed pool/owner until an explicit new lifecycle is opened.
        # Owner-loop traffic after shutdown must fail rather than silently bypass bounds.

    def pool_stats(self) -> dict[str, int]:
        if self._pool_loop is not None and asyncio.get_running_loop() is not self._pool_loop:
            raise RuntimeError("Database pool statistics require the owning event loop")
        return self._pool.get_stats() if self._pool is not None else {}

    @asynccontextmanager
    async def _connection(self) -> AsyncIterator[psycopg.AsyncConnection[dict[str, Any]]]:
        if self._pool_loop is asyncio.get_running_loop() and self._pool is not None:
            async with self._pool.connection() as connection:
                yield connection
        else:
            # Dapr activities run short-lived loops: preserve connection-per-transaction.
            async with await psycopg.AsyncConnection.connect(
                self.dsn, row_factory=dict_row, connect_timeout=5
            ) as connection:
                yield connection

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[psycopg.AsyncConnection[dict[str, Any]]]:
        try:
            async with self._connection() as connection:
                async with connection.transaction():
                    await connection.execute("SET LOCAL statement_timeout = '15s'")
                    yield connection
        except (psycopg.Error, PoolClosed, PoolTimeout, TooManyRequests):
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
