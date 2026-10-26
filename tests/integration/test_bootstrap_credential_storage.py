"""Real PostgreSQL bootstrap/preflight with Linux encrypted storage; no provider calls."""

import asyncio
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from psycopg.types.json import Jsonb
from pydantic import SecretStr

from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.provider_administration import ProviderConfigurationBatch
from pib.bootstrap.local_dev import migrate_database
from pib.bootstrap.model import configured_model
from pib.bootstrap.provision_secrets import provision
from pib.bootstrap.research_preflight import preflight_authenticated_principal
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint
from tests.unit.test_operator_model_dispatch import Output, request
from tests.unit.test_research_configuration import configuration

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.name != "posix", reason="isolated Linux PostgreSQL required"
)


def test_cli_preflight_real_postgres_rotation_and_revocation(tmp_path, monkeypatch):
    admin = Principal(user_id="synthetic-bootstrap-admin", roles=("ADMIN",))
    data, key = tmp_path / "data", tmp_path / "key"
    data.mkdir()
    key.mkdir()
    provision(data, key, uid=os.geteuid())
    store = EncryptedFileSecretStore(data, key / "master.key")
    for name, value in {
        "PIB_SECRET_BACKEND": "encrypted_file",
        "PIB_SECRET_DIRECTORY": str(data),
        "PIB_SECRET_KEY_FILE": str(key / "master.key"),
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_POSTGRES_DSN": DSN,
        "PIB_RESEARCH_WORKBENCH_DEV_OWNERS": admin.user_id,
    }.items():
        monkeypatch.setenv(name, value)
    for provider in ("openai", "exa"):
        monkeypatch.delenv(provider.upper() + "_API_KEY", raising=False)
    calls = []

    async def generate(self, req, output_type):
        calls.append(self.api_key)
        return ModelResponse(
            output={"answer": "fixture"}, provider="openai", model=self.model, usage=ModelUsage()
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)

    class IAM:
        async def authorize(self, req):
            return SimpleNamespace(
                allowed=req.principal == admin, policy_version="synthetic", reason_code="fixture"
            )

    async def scenario():
        db = Database(DSN)
        await migrate_database(db, migrations_directory=Path("migrations"))
        controls = PostgresOperatorProviderControls(db)
        previous = [await controls.current(provider) for provider in ("openai", "exa")]
        config = configuration()
        config = config.model_copy(
            update={
                "program": config.program.model_copy(
                    update={"model": "gpt-6-sol", "model_provider": "openai"}
                )
            }
        )
        path = tmp_path / "program.json"
        path.write_text(config.model_dump_json())
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.research_programs(program_ref,fingerprint,body) VALUES(%s,%s,%s)",
                (
                    config.program.program_ref,
                    fingerprint(config.program.model_dump(mode="json")),
                    Jsonb(config.program.model_dump(mode="json")),
                ),
            )

        async def update(provider, **fields):
            row = await controls.current(provider)
            return await controls.batch(
                admin,
                ProviderConfigurationBatch.model_validate(
                    {
                        "updates": [
                            {"provider": provider, "expected_version": row["version"], **fields}
                        ]
                    }
                ),
            )

        async def proof():
            return await preflight_authenticated_principal(admin, path, IAM())

        try:
            await update("openai", enabled=True, model_id="gpt-6-sol")
            await update("exa", enabled=True)
            first = await store.put(
                "openai", SecretStr("synthetic-cli-first"), expected_revision="0"
            )
            exa = await store.put("exa", SecretStr("synthetic-exa-first"), expected_revision="0")
            assert (await proof())["passed"]
            async with configured_model(Settings(model="gpt-6-sol")) as model:
                await model.generate(request(), Output)
                second = await store.put(
                    "openai", SecretStr("synthetic-cli-second"), expected_revision=first.revision
                )
                await model.generate(request(), Output)
                await update("openai", enabled=False)
                with pytest.raises(PortError):
                    await model.generate(request(), Output)
                assert not (await proof())["passed"]
                await update("openai", enabled=True, model_id=None)
                with pytest.raises(PortError):
                    await model.generate(request(), Output)
                await update("openai", model_id="gpt-6-sol")
                await store.delete("openai", expected_revision=second.revision)
                monkeypatch.setenv("OPENAI_API_KEY", "synthetic-stale-env")
                with pytest.raises(PortError):
                    await model.generate(request(), Output)
                assert not (await proof())["checks"]["model_credential_present"]
            await store.delete("exa", expected_revision=exa.revision)
            monkeypatch.setenv("EXA_API_KEY", "synthetic-stale-env")
            assert not (await proof())["checks"]["discovery_credential_present"]
            assert calls == ["synthetic-cli-first", "synthetic-cli-second"]
        finally:
            for row in previous:
                fields = {"enabled": row["enabled"]}
                if row["provider"] == "openai":
                    fields["model_id"] = row["model_id"]
                await update(row["provider"], **fields)
            await db.close()

    asyncio.run(scenario())
