import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from pib.bootstrap.local_dev import infrastructure_health


@pytest.mark.parametrize("offset,expected", [(-2, False), (-1, False), (0, True), (1, False)])
def test_readiness_requires_complete_integrated_migrations(monkeypatch, offset, expected):
    directory = Path("migrations")
    last_version = max(int(p.name.split("_", 1)[0]) for p in directory.glob("*.sql")) + offset

    class Database:
        @asynccontextmanager
        async def transaction(self):
            yield self

        async def execute(self, query):
            return self

        async def fetchall(self):
            return [{"version": v} for v in range(1, last_version + 1)]

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):
            return SimpleNamespace(raise_for_status=lambda: None)

    monkeypatch.setattr("pib.bootstrap.local_dev.httpx.AsyncClient", lambda **kw: Client())
    assert (
        asyncio.run(infrastructure_health(Database(), migrations_directory=directory))["migrations"]
        is expected
    )
