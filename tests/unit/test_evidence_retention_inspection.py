"""Offline tests of conservative evidence-retention boundaries."""
import asyncio
from datetime import datetime, timezone

import pytest

from pib.adapters.postgres.evidence_retention import PostgresEvidenceRetentionInspector
from pib.identity.models import Principal


class _Cursor:
    async def fetchone(self):
        return {"total": 7, "blocked": 3}


class _Connection:
    def __init__(self):
        self.statement = None
        self.parameters = None

    async def execute(self, statement, parameters):
        self.statement = statement
        self.parameters = parameters
        return _Cursor()


class _Transaction:
    def __init__(self, connection):
        self.connection = connection

    async def __aenter__(self):
        return self.connection

    async def __aexit__(self, *args):
        return False


class _Database:
    def __init__(self):
        self.connection = _Connection()

    def transaction(self):
        return _Transaction(self.connection)


def test_inspection_is_read_only_and_owner_scoped():
    async def run():
        db = _Database()
        inspector = PostgresEvidenceRetentionInspector(db, 30)
        result = await inspector.inspect(
            Principal(user_id="alice"), now=datetime(2026, 10, 8, tzinfo=timezone.utc)
        )
        assert result.expired_candidates == 7
        assert result.blocked_by_active_runs == 3
        assert result.eligible_for_further_review == 4
        assert db.connection.statement.strip().startswith("SELECT ")
        assert "DELETE " not in db.connection.statement
        assert "created_at IS NOT NULL" in db.connection.statement
        assert "WAITING_FOR_USER" in db.connection.statement
        assert db.connection.parameters[1] == datetime(
            2026, 9, 8, tzinfo=timezone.utc
        )

    asyncio.run(run())


def test_naive_clock_and_invalid_period_rejected():
    with pytest.raises(ValueError):
        PostgresEvidenceRetentionInspector(_Database(), 0)

    async def run():
        with pytest.raises(ValueError):
            await PostgresEvidenceRetentionInspector(_Database()).inspect(
                Principal(user_id="alice"), now=datetime(2026, 10, 8)
            )

    asyncio.run(run())
