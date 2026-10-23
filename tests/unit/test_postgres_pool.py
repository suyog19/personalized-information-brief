import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import ValidationError

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.pool import PoolSettings
from pib.bootstrap.runtime_server import RuntimeAPI


@pytest.mark.parametrize(
    "values",
    [
        {"max_size": 0},
        {"min_size": 5, "max_size": 4},
        {"max_waiting": 0},
        {"acquire_timeout_seconds": 0},
        {"acquire_timeout_seconds": float("nan")},
        {"max_size": 65},
        {"acquire_timeout_seconds": float("inf")},
    ],
)
def test_configuration_rejects_unbounded_or_invalid_settings(values):
    with pytest.raises(ValidationError):
        PoolSettings(**values)


def test_environment_configuration_and_disabled_fallback(monkeypatch):
    for key in list(__import__("os").environ):
        if key.startswith("PIB_POSTGRES_POOL_"):
            monkeypatch.delenv(key)
    assert not PoolSettings.from_environment().enabled
    monkeypatch.setenv("PIB_POSTGRES_POOL_ENABLED", "true")
    monkeypatch.setenv("PIB_POSTGRES_POOL_MAX_SIZE", "3")
    assert PoolSettings.from_environment().max_size == 3
    monkeypatch.setenv("PIB_POSTGRES_POOL_ENABLED", "typo")
    with pytest.raises(ValidationError):
        PoolSettings.from_environment()

    async def check():
        db = Database("unused")
        await db.open()
        assert db._pool is None
        await db.close()

    asyncio.run(check())


@pytest.mark.parametrize("startup_failure", [False, True])
def test_lifespan_owns_open_and_close_and_does_not_start_worker_on_open_failure(startup_failure):
    events = []

    async def opened():
        events.append("open")
        if startup_failure:
            raise RuntimeError("sensitive connection details")

    async def closed():
        events.append("close")

    database = SimpleNamespace(open=opened, close=closed)
    runtime = SimpleNamespace(
        start_worker=Mock(side_effect=lambda: events.append("start")),
        stop_worker=Mock(side_effect=lambda: events.append("stop")),
    )
    api = RuntimeAPI(SimpleNamespace(database=database, runtime=runtime), None)

    async def idle():
        await asyncio.Event().wait()

    api.reconcile = api.reconcile_presentations = api.reconcile_retention = idle
    api.reconcile_monitoring = idle
    messages = iter([{"type": "lifespan.startup"}, {"type": "lifespan.shutdown"}])
    send = AsyncMock()
    asyncio.run(api({"type": "lifespan"}, AsyncMock(side_effect=lambda: next(messages)), send))
    assert events == (["open", "close"] if startup_failure else ["open", "start", "stop", "close"])
    types = [call.args[0]["type"] for call in send.call_args_list]
    assert types == (
        ["lifespan.startup.failed"]
        if startup_failure
        else ["lifespan.startup.complete", "lifespan.shutdown.complete"]
    )
    assert "sensitive" not in str(send.call_args_list)
