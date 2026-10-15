"""Readiness follows the shipped schema, never a stale migration ceiling."""

import asyncio
from contextlib import asynccontextmanager

import pytest

from pib.bootstrap import local_dev


@pytest.mark.parametrize(
    ("applied", "packaged", "healthy"),
    [
        (list(range(1, 21)), list(range(1, 21)), True),
        (list(range(1, 22)), list(range(1, 22)), True),
        (list(range(1, 20)), list(range(1, 21)), False),
        (list(range(1, 22)), list(range(1, 21)), False),
        ([1, 3], [1, 2, 3], False),
        ([], [], False),
    ],
)
def test_schema_health_requires_exact_nonempty_packaged_migrations(
    monkeypatch, tmp_path, applied, packaged, healthy
):
    for version in packaged:
        (tmp_path / f"{version:04d}_fixture.sql").write_text("-- fixture", encoding="utf-8")

    class Connection:
        async def execute(self, query):
            assert query == "SELECT version FROM pii.schema_migrations ORDER BY version"
            return self

        async def fetchall(self):
            return [{"version": value} for value in applied]

    class Database:
        @asynccontextmanager
        async def transaction(self):
            yield Connection()

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):
            assert url.endswith("/v1.0/healthz/outbound")
            return self

        def raise_for_status(self):
            pass

    monkeypatch.setattr(local_dev.httpx, "AsyncClient", Client)
    result = asyncio.run(local_dev.infrastructure_health(Database(), migrations_directory=tmp_path))
    assert result == {"postgres": True, "migrations": healthy, "dapr_sidecar": True}
