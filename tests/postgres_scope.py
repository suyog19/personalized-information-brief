"""Per-journey test pools, closed on their owning loop even after a failure."""

from collections.abc import Coroutine
from contextlib import AsyncExitStack
from contextvars import ContextVar
from typing import Any

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.pool import PoolSettings
from tests.integration.test_research_storage import run as unpooled_run

_scope: ContextVar[AsyncExitStack | None] = ContextVar("test_database_scope", default=None)


async def pooled(database: Database) -> Database:
    stack = _scope.get()
    if stack is None:
        raise RuntimeError("Journey database requires its owning test scope")
    database.pool_settings = PoolSettings(enabled=True)
    await database.open()
    stack.push_async_callback(database.close)
    return database


def run(coroutine: Coroutine[Any, Any, Any]) -> Any:
    async def exercise() -> Any:
        async with AsyncExitStack() as stack:
            token = _scope.set(stack)
            try:
                return await coroutine
            finally:
                _scope.reset(token)

    return unpooled_run(exercise())
