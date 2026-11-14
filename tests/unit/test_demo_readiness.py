"""Unpaid read-only demo diagnostics never initialize stores or dispatch providers."""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.bootstrap import demo_setup, developer_secrets


@pytest.mark.parametrize("active", [True, False])
def test_idle_check_uses_retained_execution_and_accounting(active):
    cursor = SimpleNamespace(fetchone=AsyncMock(return_value={"active": 1} if active else None))
    connection = SimpleNamespace(execute=AsyncMock(return_value=cursor))

    @asynccontextmanager
    async def transaction():
        yield connection

    database = SimpleNamespace(transaction=transaction)
    if active:
        with pytest.raises(ValueError, match="active work.*unresolved accounting"):
            asyncio.run(demo_setup.require_idle(database))
    else:
        asyncio.run(demo_setup.require_idle(database))
    query = connection.execute.call_args.args[0]
    assert "pii.runs" in query and "actual_usd IS NULL" in query


def test_check_retained_never_creates_missing_authority(monkeypatch):
    setup = AsyncMock(side_effect=AssertionError("No initialization"))
    monkeypatch.setattr(demo_setup, "setup", setup)
    monkeypatch.setattr(
        demo_setup, "validate_serving", lambda *a: (_ for _ in ()).throw(FileNotFoundError())
    )
    with pytest.raises(FileNotFoundError):
        asyncio.run(demo_setup.check_retained(None, "a" * 32, 100, idle=False))
    setup.assert_not_called()


def test_key_summary_contains_only_presence_metadata(monkeypatch):
    class Store:
        def __init__(self, *args):
            pass

        async def status(self, provider):
            return SimpleNamespace(configured=provider == "openai", revision="private-metadata")

    monkeypatch.setattr(developer_secrets, "EncryptedFileSecretStore", Store)
    assert asyncio.run(developer_secrets.verify()) == {"openai_configured": True}
