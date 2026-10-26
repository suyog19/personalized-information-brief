"""Selection persistence, CAS, rollback and actual application privileges."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.conninfo import make_conninfo

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.models import ProductError
from pib.application.provider_administration import ProviderConfigurationBatch
from pib.bootstrap.local_dev import migrate_database
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunStatus
from pib.runtime.records import AgentRunRecord
from tests.integration.test_postgres_runtime import admitted, versions
from tests.integration.test_research_runtime import Telemetry
from tests.unit.test_operator_model_dispatch import Output, request

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


def test_active_selection_atomic_audit_restart_stale_version_and_privileges():
    async def scenario():
        migrator = Database(DSN)
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        app = Database(make_conninfo(DSN, user="pii_app"))
        controls = PostgresOperatorProviderControls(app)
        admin = Principal(user_id="synthetic-selection-" + uuid4().hex, roles=("ADMIN",))
        initial = await controls.list(admin)
        selected = initial["active_llm"]
        claude = next(row for row in initial["items"] if row["provider"] == "anthropic")
        command = ProviderConfigurationBatch.model_validate(
            {
                "updates": [
                    {
                        "provider": "anthropic",
                        "expected_version": claude["version"],
                        "model_id": "claude-sonnet-5-5",
                        "enabled": True,
                    }
                ],
                "active_llm": {
                    "provider": "anthropic",
                    "expected_version": selected["version"],
                    "expected_provider_version": claude["version"],
                },
            }
        )
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await controls.batch(Principal(user_id="user"), command)
        saved = await controls.batch(admin, command)
        assert saved["active_llm"]["version"] == selected["version"] + 1
        restarted = PostgresOperatorProviderControls(Database(make_conninfo(DSN, user="pii_app")))
        current = await restarted.active()
        assert current["provider"] == "anthropic" and current["model_id"] == "claude-sonnet-5-5"
        with pytest.raises(ProductError, match="CONFLICT"):
            await controls.batch(admin, command)
        async with app.transaction() as cx:
            audit = await (
                await cx.execute(
                    "SELECT * FROM pii.operator_provider_control_audit "
                    "WHERE actor=%s AND operation='active_llm'",
                    (admin.user_id,),
                )
            ).fetchone()
            assert audit["previous_policy"]["provider"] == selected["provider"]
            assert audit["next_policy"]["provider"] == "anthropic"
            assert audit["changed_at"] is not None
            for privilege in ("INSERT", "DELETE", "TRUNCATE", "UPDATE"):
                row = await (
                    await cx.execute(
                        "SELECT has_table_privilege(current_user,"
                        "'pii.active_llm_configuration',%s) AS allowed",
                        (privilege,),
                    )
                ).fetchone()
                assert not row["allowed"]
            row = await (
                await cx.execute(
                    "SELECT has_column_privilege(current_user,'pii.active_llm_configuration',"
                    "'singleton','UPDATE') AS allowed"
                )
            ).fetchone()
            assert not row["allowed"]
        # A failed audit rolls back both active selection and settings.
        async with migrator.transaction() as cx:
            await cx.execute(
                "CREATE FUNCTION pii.llm_audit_fail() RETURNS trigger LANGUAGE plpgsql "
                "AS $$ BEGIN RAISE EXCEPTION 'synthetic audit failure'; END $$"
            )
            await cx.execute(
                "CREATE TRIGGER llm_audit_fail BEFORE INSERT "
                "ON pii.operator_provider_control_audit "
                "FOR EACH ROW EXECUTE FUNCTION pii.llm_audit_fail()"
            )
        try:
            with pytest.raises(PortError):
                await controls.batch(
                    admin,
                    ProviderConfigurationBatch.model_validate(
                        {
                            "active_llm": {
                                "provider": "openai",
                                "expected_version": saved["active_llm"]["version"],
                                "expected_provider_version": (await controls.current("openai"))[
                                    "version"
                                ],
                            }
                        }
                    ),
                )
            assert await controls.active() == current
        finally:
            async with migrator.transaction() as cx:
                await cx.execute(
                    "DROP TRIGGER llm_audit_fail ON pii.operator_provider_control_audit"
                )
                await cx.execute("DROP FUNCTION pii.llm_audit_fail()")
        await controls.batch(
            admin,
            ProviderConfigurationBatch.model_validate(
                {
                    "active_llm": {
                        "provider": selected["provider"],
                        "expected_version": saved["active_llm"]["version"],
                        "expected_provider_version": (await controls.current(selected["provider"]))[
                            "version"
                        ],
                    },
                    "updates": [
                        {
                            "provider": "anthropic",
                            "expected_version": current["version"],
                            "model_id": claude["model_id"],
                            "enabled": claude["enabled"],
                        }
                    ],
                }
            ),
        )

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())


def test_stale_target_model_version_cannot_silently_change_active_pair():
    async def scenario():
        controls = PostgresOperatorProviderControls(Database(DSN))
        admin = Principal(user_id="synthetic-target-cas-" + uuid4().hex, roles=("ADMIN",))
        initial = await controls.list(admin)
        target = await controls.current("anthropic")
        changed_model = (
            "claude-opus-5-5" if target["model_id"] == "claude-sonnet-5-5" else "claude-sonnet-5-5"
        )
        await controls.batch(
            admin,
            ProviderConfigurationBatch.model_validate(
                {
                    "updates": [
                        {
                            "provider": "anthropic",
                            "expected_version": target["version"],
                            "model_id": changed_model,
                        }
                    ]
                }
            ),
        )
        with pytest.raises(ProductError, match="CONFLICT"):
            await controls.batch(
                admin,
                ProviderConfigurationBatch.model_validate(
                    {
                        "active_llm": {
                            "provider": "anthropic",
                            "expected_version": initial["active_llm"]["version"],
                            "expected_provider_version": target["version"],
                        }
                    }
                ),
            )
        assert (await controls.list(admin))["active_llm"] == initial["active_llm"]
        current = await controls.current("anthropic")
        assert current["model_id"] == changed_model
        await controls.batch(
            admin,
            ProviderConfigurationBatch.model_validate(
                {
                    "updates": [
                        {
                            "provider": "anthropic",
                            "expected_version": current["version"],
                            "model_id": target["model_id"],
                        }
                    ]
                }
            ),
        )

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())


def test_switch_during_attempt_preserves_original_durable_receipt():
    async def scenario():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        principal = Principal(user_id="synthetic-receipt-" + uuid4().hex)
        repository, start, snapshot = await admitted(db, principal)
        record = await repository.get(principal, snapshot.agent_run_id)
        running = AgentRunRecord.model_validate(
            {
                **record.model_dump(),
                "snapshot": {**snapshot.model_dump(), "status": RunStatus.RUNNING, "revision": 1},
            }
        )
        await repository.checkpoint(running, 0)
        current = versions()

        async def selected():
            return current

        repository.version_resolver = selected

        class Provider:
            async def generate(self, req, output_type):
                nonlocal current
                current = current.model_copy(
                    update={"model_provider": "changed", "model": "changed"}
                )
                return ModelResponse(
                    output={"answer": "ok"},
                    provider="test",
                    model="test",
                    usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0.001),
                )

        gateway = DurableModelGateway(
            provider=Provider(),
            repository=repository,
            principal=principal,
            agent_run_id=snapshot.agent_run_id,
            conversation_id="conversation:1",
            versions=start.versions,
            telemetry=Telemetry(),
        )
        result = await gateway.generate(request(), Output)
        assert result.provider == "test"
        retained = await repository.get(principal, snapshot.agent_run_id)
        assert retained.snapshot.versions == start.versions
        assert retained.snapshot.usage.cost_usd == 0.001
        assert await repository.current_versions() != start.versions

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
