"""Atomic multi-provider settings and audit rollback, isolated PostgreSQL only."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.conninfo import make_conninfo
from pydantic import ValidationError

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.models import ProductError
from pib.application.provider_administration import ProviderConfigurationBatch
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")


def batch(*updates):
    return ProviderConfigurationBatch.model_validate({"updates": updates})


def test_batch_atomic_versions_audit_failure_and_unchanged_fields():
    async def scenario():
        migrator = Database(DSN)
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        app = Database(make_conninfo(DSN, user="pii_app"))
        controls = PostgresOperatorProviderControls(app)
        admin = Principal(user_id="synthetic-batch-" + uuid4().hex, roles=("ADMIN",))
        before = {row["provider"]: row for row in (await controls.list(admin))["items"]}
        value = batch(
            {
                "provider": "openai",
                "expected_version": before["openai"]["version"],
                "enabled": not before["openai"]["enabled"],
                "model_id": "gpt-6-sol",
            },
            {
                "provider": "brave",
                "expected_version": before["brave"]["version"],
                "budget_usd": "37" if before["brave"]["budget_usd"] != "37" else "38",
            },
        )
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await controls.batch(Principal(user_id="user"), value)
        changed = (await controls.batch(admin, value))["items"]
        assert len(changed) == 2
        after = {row["provider"]: row for row in (await controls.list(admin))["items"]}
        for name in ("openai", "brave"):
            assert after[name]["version"] == before[name]["version"] + 1
        assert after["openai"]["budget_usd"] == before["openai"]["budget_usd"]
        assert after["brave"]["enabled"] == before["brave"]["enabled"]
        for name in set(before) - {"openai", "brave"}:
            assert after[name] == before[name]
        async with app.transaction() as cx:
            audits = await (
                await cx.execute(
                    "SELECT * FROM pii.operator_provider_control_audit WHERE actor=%s",
                    (admin.user_id,),
                )
            ).fetchall()
            assert len(audits) == 2
        # Stale later row rolls back the complete batch, including an earlier valid row.
        with pytest.raises(ProductError, match="CONFLICT"):
            await controls.batch(
                admin,
                batch(
                    {
                        "provider": "brave",
                        "expected_version": after["brave"]["version"],
                        "budget_usd": "99",
                    },
                    {
                        "provider": "openai",
                        "expected_version": before["openai"]["version"],
                        "model_id": None,
                    },
                ),
            )
        assert (await controls.list(admin))["items"] == list(after.values())
        for invalid in ("-1", "0.5"):
            with pytest.raises(ValidationError):
                batch(
                    {
                        "provider": "brave",
                        "expected_version": after["brave"]["version"],
                        "enabled": True,
                    },
                    {
                        "provider": "openai",
                        "expected_version": after["openai"]["version"],
                        "budget_usd": invalid,
                    },
                )
        assert (await controls.list(admin))["items"] == list(after.values())
        # No-op submitted setting doesn't increment or audit; omitted providers never change.
        assert (
            await controls.batch(
                admin,
                batch(
                    {
                        "provider": "brave",
                        "expected_version": after["brave"]["version"],
                        "enabled": after["brave"]["enabled"],
                    }
                ),
            )
        ) == {"items": []}
        async with migrator.transaction() as cx:
            await cx.execute(
                "CREATE FUNCTION pii.batch_test_fail() RETURNS trigger LANGUAGE plpgsql "
                "AS $$ BEGIN RAISE EXCEPTION 'synthetic batch audit failure'; END $$"
            )
            await cx.execute(
                "CREATE TRIGGER batch_test_fail BEFORE INSERT "
                "ON pii.operator_provider_control_audit "
                "FOR EACH ROW EXECUTE FUNCTION pii.batch_test_fail()"
            )
        try:
            with pytest.raises(PortError):
                await controls.batch(
                    admin,
                    batch(
                        {
                            "provider": "brave",
                            "expected_version": after["brave"]["version"],
                            "budget_usd": "99",
                        },
                        {
                            "provider": "openai",
                            "expected_version": after["openai"]["version"],
                            "model_id": None,
                        },
                    ),
                )
            assert (await controls.list(admin))["items"] == list(after.values())
        finally:
            async with migrator.transaction() as cx:
                await cx.execute(
                    "DROP TRIGGER batch_test_fail ON pii.operator_provider_control_audit"
                )
                await cx.execute("DROP FUNCTION pii.batch_test_fail()")
        # Restore only the explicitly changed fields without touching other providers.
        await controls.batch(
            admin,
            batch(
                *[
                    {
                        "provider": name,
                        "expected_version": after[name]["version"],
                        "enabled": before[name]["enabled"],
                        "budget_usd": before[name]["budget_usd"],
                        **({"model_id": before[name]["model_id"]} if name == "openai" else {}),
                    }
                    for name in ("brave", "openai")
                ]
            ),
        )
        # Compatibility fixture: an existing fraction is never silently normalized.
        async with migrator.transaction() as cx:
            await cx.execute(
                "UPDATE pii.provider_administration SET budget_usd=2.5 WHERE provider='brave'"
            )
        current = await controls.current("brave")
        await controls.batch(
            admin,
            batch(
                {
                    "provider": "brave",
                    "expected_version": current["version"],
                    "enabled": not current["enabled"],
                }
            ),
        )
        retained = await controls.current("brave")
        assert str(retained["budget_usd"]) == "2.500000000000"
        await controls.batch(
            admin,
            batch(
                {
                    "provider": "brave",
                    "expected_version": retained["version"],
                    "enabled": before["brave"]["enabled"],
                    "budget_usd": before["brave"]["budget_usd"],
                }
            ),
        )
        await app.close()
        await migrator.close()

    asyncio.run(scenario())
