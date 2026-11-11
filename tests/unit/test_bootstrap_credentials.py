"""Selected-backend bootstrap checks; synthetic credentials, no provider transport."""

import asyncio
import os
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.postgres import operator_controls
from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.bootstrap import model, research_preflight
from pib.bootstrap.provision_secrets import provision
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from tests.unit.test_operator_model_dispatch import Controls, Output, request
from tests.unit.test_research_configuration import configuration

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux encrypted backend contract")
SECRET = "synthetic-bootstrap-stored-only"


@pytest.fixture
def stored(tmp_path, monkeypatch):
    data, key = tmp_path / "data", tmp_path / "key"
    data.mkdir()
    key.mkdir()
    provision(data, key, uid=os.geteuid())
    store = EncryptedFileSecretStore(data, key / "master.key")
    for provider in ("openai", "exa"):
        asyncio.run(store.put(provider, SecretStr(SECRET), expected_revision="0"))
        monkeypatch.delenv(provider.upper() + "_API_KEY", raising=False)
    for name, value in {
        "PIB_SECRET_BACKEND": "encrypted_file",
        "PIB_SECRET_DIRECTORY": str(data),
        "PIB_SECRET_KEY_FILE": str(key / "master.key"),
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_POSTGRES_DSN": "synthetic-not-connected",
    }.items():
        monkeypatch.setenv(name, value)
    return store


@pytest.fixture
def preflight(tmp_path, monkeypatch):
    state = SimpleNamespace(config=configuration(), iam=True, ready=True, enabled=True)
    state.config = state.config.model_copy(
        update={
            "program": state.config.program.model_copy(
                update={"model": "gpt-6-sol", "model_provider": "openai"}
            )
        }
    )

    class IAM:
        async def authorize(self, req):
            return SimpleNamespace(
                allowed=state.iam and req.principal.user_id == "owner",
                policy_version="fixture",
                reason_code="fixture",
            )

    class Sessions:
        def __init__(self, db):
            pass

        async def program_ready(self, program):
            return state.ready

    class ProviderControls:
        def __init__(self, db):
            pass

        async def active(self):
            return {"provider": "openai", "enabled": state.enabled, "model_id": "gpt-6-sol"}

        async def eligible(self):
            return (
                [{"provider": "openai", "model_id": "gpt-6-sol"}, {"provider": "exa"}]
                if state.enabled
                else []
            )

    monkeypatch.setattr(research_preflight, "PostgresResearchSessions", Sessions)
    monkeypatch.setattr(research_preflight, "PostgresOperatorProviderControls", ProviderControls)
    monkeypatch.setenv("PIB_RESEARCH_WORKBENCH_DEV_OWNERS", "owner")

    async def run():
        path = tmp_path / "configuration.json"
        path.write_text(state.config.model_dump_json())
        result = await research_preflight.preflight_authenticated_principal(
            Principal(user_id="owner"), path, IAM()
        )
        assert result["model_provider_dispatches"] == 0
        assert SECRET not in str(result)
        return result

    state.run = run
    return state


def test_cli_stored_only_initialization_and_current_attempts(stored, monkeypatch):
    controls = Controls()
    monkeypatch.setattr(operator_controls, "PostgresOperatorProviderControls", lambda db: controls)
    calls = []

    async def generate(self, req, output_type):
        calls.append(self.api_key)
        return ModelResponse(
            output={"answer": "fixture"}, provider="openai", model=self.model, usage=ModelUsage()
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)

    async def scenario():
        async with model.configured_model(Settings(model="gpt-6-sol")) as adapter:
            await adapter.generate(request(), Output)
            previous = await stored.status("openai")
            replaced = await stored.put(
                "openai", SecretStr(SECRET + "-replacement"), expected_revision=previous.revision
            )
            await adapter.generate(request(), Output)
            controls.row["enabled"] = False
            with pytest.raises(PortError):
                await adapter.generate(request(), Output)
            controls.row["enabled"] = True
            controls.row["model_id"] = None
            with pytest.raises(PortError):
                await adapter.generate(request(), Output)
            controls.row["model_id"] = "gpt-6-sol"
            await stored.delete("openai", expected_revision=replaced.revision)
            monkeypatch.setenv("OPENAI_API_KEY", "synthetic-obsolete-env")
            with pytest.raises(PortError):
                await adapter.generate(request(), Output)
        assert calls == [SECRET, SECRET + "-replacement"]

    asyncio.run(scenario())


def test_preflight_stored_only_uses_metadata(stored, preflight, monkeypatch):
    async def forbidden_get(*args):
        raise AssertionError("preflight must not read plaintext")

    monkeypatch.setattr(EncryptedFileSecretStore, "get", forbidden_get)
    result = asyncio.run(preflight.run())
    assert result["checks"]["model_credential_present"]
    assert result["checks"]["discovery_credential_present"]
    assert result["passed"]


@pytest.mark.parametrize(
    "damage", ["removed", "key_missing", "wrong_key", "corrupt", "backend", "deployment"]
)
def test_unavailable_never_falls_back(stored, preflight, monkeypatch, damage):
    for provider in ("openai", "exa"):
        monkeypatch.setenv(provider.upper() + "_API_KEY", "synthetic-stale-env")
    if damage == "removed":
        for provider in ("openai", "exa"):
            prior = asyncio.run(stored.status(provider))
            asyncio.run(stored.delete(provider, expected_revision=prior.revision))
    elif damage == "key_missing":
        stored.key_file.unlink()
    elif damage == "wrong_key":
        stored.key_file.write_bytes(os.urandom(32))
    elif damage == "corrupt":
        for provider in ("openai", "exa"):
            (stored.directory / (provider + ".json")).write_bytes(b"corrupt")
    elif damage == "backend":
        monkeypatch.setenv("PIB_SECRET_BACKEND", "invalid")
    else:
        monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "TEST")
    result = asyncio.run(preflight.run())
    assert not result["passed"]
    assert not result["checks"]["model_credential_present"]
    assert not result["checks"]["discovery_credential_present"]

    async def scenario():
        with pytest.raises(ValueError, match="Provider credential unavailable"):
            async with model.configured_model(Settings(model="gpt-6-sol")):
                pytest.fail("unavailable")

    asyncio.run(scenario())


@pytest.mark.parametrize("veto", ["iam", "ready", "rights", "disabled"])
def test_independent_preflight_vetoes(stored, preflight, veto):
    if veto == "iam":
        preflight.iam = False
    elif veto == "ready":
        preflight.ready = False
    elif veto == "disabled":
        preflight.enabled = False
    else:
        preflight.config = preflight.config.model_copy(
            update={
                "source_rights": (
                    preflight.config.source_rights[0].model_copy(update={"allow_fetch": False}),
                )
            }
        )
    assert not asyncio.run(preflight.run())["passed"]


def test_exa_not_required_and_legacy_explicit_mode(stored, preflight, monkeypatch):
    prior = asyncio.run(stored.status("exa"))
    asyncio.run(stored.delete("exa", expected_revision=prior.revision))
    preflight.config = preflight.config.model_copy(
        update={"discovery_mode": "DISABLED", "discovery_rights": None}
    )
    assert asyncio.run(preflight.run())["passed"]
    monkeypatch.setenv("PIB_SECRET_BACKEND", "environment")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-legacy-only")
    assert asyncio.run(preflight.run())["passed"]
    monkeypatch.delenv("OPENAI_API_KEY")
    assert not asyncio.run(preflight.run())["passed"]


@pytest.mark.parametrize("available", [True, False])
def test_local_dev_readiness_uses_selected_metadata(stored, monkeypatch, capsys, available):
    from datetime import UTC, datetime, timedelta

    from pib.bootstrap import local_dev

    if not available:
        stored.key_file.unlink()
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-stale-env")
    monkeypatch.setenv(
        "PIB_AWS_CREDENTIAL_EXPIRATION", (datetime.now(UTC) + timedelta(days=1)).isoformat()
    )
    monkeypatch.setenv("PIB_INPUT_TOKEN_PRICE_USD", "0.001")
    monkeypatch.setenv("PIB_OUTPUT_TOKEN_PRICE_USD", "0.001")
    monkeypatch.setenv("PIB_IAM_BASE_URL", "https://api-dev.suyogjoshi.com")
    monkeypatch.setenv("AWS_REGION", "synthetic")

    async def forbidden_get(*args):
        raise AssertionError("readiness must not read plaintext")

    monkeypatch.setattr(EncryptedFileSecretStore, "get", forbidden_get)

    async def infrastructure(db):
        return {"postgres": True, "migrations": True, "dapr_sidecar": True}

    monkeypatch.setattr(local_dev, "infrastructure_health", infrastructure)

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):
            return self

        def raise_for_status(self):
            pass

        def json(self):
            return {"workflow_worker": True}

    monkeypatch.setattr(local_dev.httpx, "AsyncClient", Client)
    identity = {
        "Account": "533267271027",
        "Arn": "arn:aws:sts::533267271027:assumed-role/PiiDevWorkloadRole/synthetic",
    }
    monkeypatch.setattr(
        local_dev,
        "Session",
        lambda: SimpleNamespace(
            create_client=lambda *a, **k: SimpleNamespace(get_caller_identity=lambda: identity)
        ),
    )

    class IAM:
        def __init__(self, *args):
            pass

        async def authenticate(self, token):
            return Principal(user_id="owner")

        async def authorize(self, req):
            return SimpleNamespace(allowed=True)

    monkeypatch.setattr(local_dev, "PlatformIAM", IAM)

    class Knowledge:
        async def readiness(self):
            return {"knowledge_configured": True, "restore_reconciled": True}

    monkeypatch.setattr(local_dev, "load_local_knowledge_configuration", lambda db: Knowledge())

    class ProviderControls:
        def __init__(self, db):
            pass

        async def active(self):
            return {"provider": "openai", "enabled": True, "model_id": "gpt-6-sol"}

    monkeypatch.setattr(local_dev, "PostgresOperatorProviderControls", ProviderControls)
    assert asyncio.run(local_dev.diagnostics("synthetic-session")) is available
    assert SECRET not in capsys.readouterr().out


def test_cli_legacy_environment_and_pinned_model(stored, monkeypatch):
    controls = Controls()
    monkeypatch.setattr(operator_controls, "PostgresOperatorProviderControls", lambda db: controls)
    monkeypatch.setenv("PIB_SECRET_BACKEND", "environment")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-legacy-only")
    calls = []

    async def generate(self, req, output_type):
        calls.append(self.api_key)
        return ModelResponse(
            output={"answer": "fixture"}, provider="openai", model=self.model, usage=ModelUsage()
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)

    async def scenario():
        async with model.configured_model(Settings(model="gpt-6-sol")) as adapter:
            await adapter.generate(request(), Output)
        with pytest.raises(ValueError, match="Unsupported provider/model"):
            async with model.configured_model(Settings(model="incompatible-pin")):
                pytest.fail("Unsupported models cannot be composed")
        assert calls == ["synthetic-legacy-only"]

    asyncio.run(scenario())
