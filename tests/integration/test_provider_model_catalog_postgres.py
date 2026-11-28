"""Persist the advertised model catalog through the real application role; no providers."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg.sql import SQL, Identifier

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.model_catalog import MODELS_BY_PROVIDER
from pib.application.models import ProductError
from pib.application.provider_administration import ProviderConfigurationBatch
from pib.bootstrap.local_dev import migrate_database
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")


async def protected_state(database):
    async with database.transaction() as cx:
        return {
            table: await (
                await cx.execute(SQL("SELECT * FROM pii.{} ORDER BY 1").format(Identifier(table)))
            ).fetchall()
            for table in (
                "provider_administration",
                "active_llm_configuration",
                "operator_provider_controls",
                "operator_provider_usage",
                "operator_provider_control_audit",
                "provider_credential_audit",
                "admin_capabilities",
                "research_programs",
                "research_budget_operations",
            )
        }


@pytest.mark.parametrize("upgrade", [False, True], ids=["fresh", "retained-upgrade"])
def test_catalog_models_persist_with_audit_and_unchanged_authority(upgrade):
    async def scenario():
        assert DSN
        name = "pii_model_catalog_tests_" + uuid4().hex
        async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
            await admin.execute(
                SQL("CREATE DATABASE {} TEMPLATE template0").format(Identifier(name))
            )
            try:
                dsn = make_conninfo(DSN, dbname=name)
                database = Database(dsn)
                if upgrade:
                    # A historical model predating the closed catalog remains readable. Neither
                    # this migration nor ordinary startup may replace retained settings to pass.
                    for path in sorted(Path("migrations").glob("*.sql")):
                        if int(path.name.split("_", 1)[0]) <= 49:
                            await database.migrate(path)
                    async with database.transaction() as cx:
                        await cx.execute(
                            "UPDATE pii.provider_administration SET model_id='historical-model',"
                            "budget_usd=7,version=4 WHERE provider='openai'"
                        )
                    for path in sorted(Path("migrations").glob("*.sql")):
                        if 50 <= int(path.name.split("_", 1)[0]) <= 62:
                            await database.migrate(path)
                    before_upgrade = await protected_state(database)
                    async with database.transaction() as cx:
                        old_markers = await (
                            await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
                        ).fetchall()
                await migrate_database(database, migrations_directory=Path("migrations"))
                if upgrade:
                    # The demo review migration appends one default-off setting to the retained row,
                    # and migration 0066 adds four default-off LLM provider rows.
                    for row in before_upgrade["admin_capabilities"]:
                        row["continue_after_review_rejection"] = False
                    after_upgrade = await protected_state(database)
                    added_providers = {"gemini", "groq", "cerebras", "openrouter"}
                    new_rows = [
                        row
                        for row in after_upgrade["provider_administration"]
                        if row["provider"] in added_providers
                    ]
                    assert {row["provider"] for row in new_rows} == added_providers
                    assert all(
                        not row["enabled"]
                        and row["model_id"] is None
                        and row["version"] == 0
                        and row["updated_by"] == "migration"
                        for row in new_rows
                    )
                    after_upgrade["provider_administration"] = [
                        row
                        for row in after_upgrade["provider_administration"]
                        if row["provider"] not in added_providers
                    ]
                    assert after_upgrade == before_upgrade
                    async with database.transaction() as cx:
                        markers = await (
                            await cx.execute("SELECT * FROM pii.schema_migrations ORDER BY version")
                        ).fetchall()
                    assert markers[: len(old_markers)] == old_markers

                app = Database(make_conninfo(dsn, user="pii_app"))
                controls = PostgresOperatorProviderControls(app)
                principal = Principal(user_id="synthetic-model-admin", roles=("ADMIN",))
                before = await protected_state(database)
                writes = 0
                for provider, models in MODELS_BY_PROVIDER.items():
                    for model in (*models, None):
                        previous = await controls.current(provider)
                        # Same model-only, optimistic-version patch sent by classic Administration.
                        patch = ProviderConfigurationBatch.model_validate(
                            {
                                "updates": [
                                    {
                                        "provider": provider,
                                        "expected_version": previous["version"],
                                        "model_id": model,
                                    }
                                ]
                            }
                        )
                        result = await controls.batch(principal, patch)
                        assert result["items"][0]["model_id"] == model
                        writes += 1
                        restarted = PostgresOperatorProviderControls(
                            Database(make_conninfo(dsn, user="pii_app"))
                        )
                        saved = await restarted.current(provider)
                        assert saved["model_id"] == model
                        assert saved["version"] == previous["version"] + 1
                        assert saved["enabled"] == previous["enabled"]
                        assert saved["budget_usd"] == previous["budget_usd"]
                        with pytest.raises(ProductError, match="CONFLICT"):
                            await controls.batch(principal, patch)

                # The database remains closed to unknown models, wrong provider/model pairings,
                # and model selections on search providers, even outside the application validator.
                for provider, model in (
                    ("openai", "synthetic-unsupported"),
                    ("anthropic", MODELS_BY_PROVIDER["openai"][0]),
                    ("exa", MODELS_BY_PROVIDER["openai"][0]),
                ):
                    async with await psycopg.AsyncConnection.connect(
                        make_conninfo(dsn, user="pii_app")
                    ) as cx:
                        with pytest.raises(psycopg.errors.CheckViolation):
                            async with cx.transaction():
                                await cx.execute(
                                    "UPDATE pii.provider_administration SET model_id=%s "
                                    "WHERE provider=%s",
                                    (model, provider),
                                )
                after = await protected_state(database)
                audits = after.pop("operator_provider_control_audit")
                prior_audits = before.pop("operator_provider_control_audit")
                assert len(audits) == len(prior_audits) + writes
                assert all(row["operation"] == "provider" for row in audits)
                changed = after.pop("provider_administration")
                original = before.pop("provider_administration")
                assert [r for r in changed if r["provider"] not in MODELS_BY_PROVIDER] == [
                    r for r in original if r["provider"] not in MODELS_BY_PROVIDER
                ]
                assert after == before
            finally:
                await admin.execute(SQL("DROP DATABASE {}").format(Identifier(name)))

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
