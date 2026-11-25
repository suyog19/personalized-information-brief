"""Actual PostgreSQL configuration/audit transactions; no financial model or paid calls."""

import asyncio
import os
from decimal import Decimal
from pathlib import Path

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.models import ProductError
from pib.application.provider_administration import ProviderControlUpdate
from pib.core.errors import PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")
ADMIN = Principal(user_id="synthetic-admin", roles=("ADMIN",))


def run(coro):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coro)


def test_defaults_concurrency_audit_persistence_and_no_financial_mutations():
    async def scenario():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        controls = PostgresOperatorProviderControls(db)
        rows = (await controls.list(ADMIN))["items"]
        assert len(rows) == 12
        # A separate minimal table never inherits legacy operation activation.
        for row in rows:
            if row["version"] == 0:
                assert (
                    not row["enabled"]
                    and Decimal(row["budget_usd"]) == 0
                    and row["model_id"] is None
                )
        with pytest.raises(ProductError):
            await controls.list(Principal(user_id="regular"))
        before = await controls.current("brave")
        async with db.transaction() as cx:
            ledgers_before = await (
                await cx.execute("SELECT * FROM pii.operator_provider_usage ORDER BY operation_ref")
            ).fetchall()
        results = await asyncio.gather(
            *(
                controls.update(
                    ADMIN,
                    "brave",
                    ProviderControlUpdate(
                        expected_version=before["version"],
                        enabled=True,
                        budget_usd=str(value),
                    ),
                )
                for value in (0, 5)
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(value, dict) for value in results) == 1
        assert sum(isinstance(value, ProductError) for value in results) == 1
        row = await controls.current("brave")
        assert row["enabled"] and row["version"] == before["version"] + 1
        # Enabled state is enforced, stored zero budget is intentionally not.
        row = await controls.update(
            ADMIN,
            "brave",
            ProviderControlUpdate(
                expected_version=row["version"],
                enabled=True,
                budget_usd=0,
            ),
        )
        await controls.require_enabled("brave")
        restarted = PostgresOperatorProviderControls(Database(DSN))
        assert (await restarted.current("brave"))["version"] == row["version"]
        await controls.update(
            ADMIN, "brave", ProviderControlUpdate(expected_version=row["version"])
        )
        with pytest.raises(PortError, match="PROVIDER_DISABLED"):
            await restarted.require_enabled("brave")
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await controls.update(
                ADMIN, "openai", ProviderControlUpdate(expected_version=0, model_id="invalid")
            )
        # Audit failure must roll back configuration, not merely return an error.
        async with db.transaction() as cx:
            await cx.execute(
                "CREATE FUNCTION pii.admin_test_fail() RETURNS trigger LANGUAGE plpgsql "
                "AS $$ BEGIN RAISE EXCEPTION 'synthetic audit failure'; END $$"
            )
            await cx.execute(
                "CREATE TRIGGER admin_test_fail BEFORE INSERT "
                "ON pii.operator_provider_control_audit FOR EACH ROW "
                "EXECUTE FUNCTION pii.admin_test_fail()"
            )
        unchanged = await controls.current("exa")
        try:
            with pytest.raises(PortError):
                await controls.update(
                    ADMIN,
                    "exa",
                    ProviderControlUpdate(
                        expected_version=unchanged["version"],
                        enabled=True,
                    ),
                )
            assert await controls.current("exa") == unchanged
        finally:
            async with db.transaction() as cx:
                await cx.execute(
                    "DROP TRIGGER admin_test_fail ON pii.operator_provider_control_audit"
                )
                await cx.execute("DROP FUNCTION pii.admin_test_fail()")
        async with db.transaction() as cx:
            assert (
                await (
                    await cx.execute(
                        "SELECT * FROM pii.operator_provider_usage ORDER BY operation_ref"
                    )
                ).fetchall()
                == ledgers_before
            )
            audit = await (
                await cx.execute(
                    "SELECT next_policy FROM pii.operator_provider_control_audit WHERE actor=%s "
                    "ORDER BY audit_id DESC LIMIT 1",
                    (ADMIN.user_id,),
                )
            ).fetchone()
            assert "credential" not in str(audit) and "roles" not in str(audit)
        await db.close()

    run(scenario())
