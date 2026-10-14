import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from pib.bootstrap.local_dev import infrastructure_health


@pytest.mark.parametrize("last_version,expected", [(17, False), (18, False), (19, True)])
def test_readiness_requires_complete_integrated_migrations(monkeypatch, last_version, expected):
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
    assert asyncio.run(infrastructure_health(Database()))["migrations"] is expected
