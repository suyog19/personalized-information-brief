"""Hot switching and Runtime identity fences at the raw attempt boundary."""

import asyncio

import pytest
from pydantic import SecretStr

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.model.scoped_anthropic import ScopedAnthropicModel
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.secrets.memory import MemorySecretStore
from pib.application.provider_administration import ProviderConfigurationBatch
from pib.core.errors import ErrorCategory, PortError
from pib.model.binding import ModelBinding, model_binding
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail
from tests.unit.test_operator_model_dispatch import Output, request


class Controls:
    def __init__(self):
        self.provider = "openai"
        self.version = 0
        self.rows = {
            "openai": {"enabled": True, "model_id": "gpt-6-sol", "version": 1},
            "anthropic": {"enabled": True, "model_id": "claude-sonnet-5-5", "version": 1},
        }

    async def active(self):
        return {
            **self.rows[self.provider],
            "provider": self.provider,
            "selection_version": self.version,
        }

    async def require_active(self, expected):
        if await self.active() != expected:
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "LLM_CONFIGURATION_CHANGED")


def test_one_selector_switches_without_restart_and_rotation_is_immediate(monkeypatch):
    calls = []

    async def openai(self, req, output_type):
        calls.append(("openai", self.model, self.api_key))
        return ModelResponse(
            output={"answer": "ok"}, provider="openai", model=self.model, usage=ModelUsage()
        )

    async def anthropic(self, req, output_type):
        calls.append(("anthropic", self.model, self.api_key))
        return ModelResponse(
            output={"answer": "ok"}, provider="anthropic", model=self.model, usage=ModelUsage()
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", openai)
    monkeypatch.setattr(ScopedAnthropicModel, "generate", anthropic)

    async def scenario():
        store, controls = MemorySecretStore(), Controls()
        for name in controls.rows:
            await store.put(name, SecretStr("synthetic-" + name), expected_revision="0")
        model = DatabaseControlledModel(controls, secret_store=store)
        for name in ("openai", "anthropic", "openai"):
            controls.provider = name
            controls.version += 1
            with model_binding(ModelBinding(name, controls.rows[name]["model_id"], 1, 1)):
                assert (await model.generate(request(), Output)).provider == name
        controls.provider = "anthropic"
        prior = await store.status("anthropic")
        status = await store.put(
            "anthropic", SecretStr("synthetic-rotated"), expected_revision=prior.revision
        )
        with model_binding(ModelBinding("anthropic", "claude-sonnet-5-5", 1, 1)):
            await model.generate(request(), Output)
        await store.delete("anthropic", expected_revision=status.revision)
        with (
            model_binding(ModelBinding("anthropic", "claude-sonnet-5-5", 1, 1)),
            pytest.raises(PortError, match="CREDENTIAL_UNAVAILABLE"),
        ):
            await model.generate(request(), Output)
        controls.rows["anthropic"]["enabled"] = False
        with pytest.raises(PortError, match="PROVIDER_DISABLED"):
            await model.generate(request(), Output)

    asyncio.run(scenario())
    assert [item[0] for item in calls] == ["openai", "anthropic", "openai", "anthropic"]
    assert calls[-1][2] == "synthetic-rotated"


@pytest.mark.parametrize(
    "binding",
    [
        ModelBinding("openai", "gpt-6-sol", 1, 1),
        ModelBinding("anthropic", "claude-opus-5-5", 1, 1),
        ModelBinding("anthropic", "claude-sonnet-5-5", 0.000001, 0.000001),
        ModelBinding("anthropic", "claude-sonnet-5-5", float("nan"), 1),
        ModelBinding("anthropic", "claude-sonnet-5-5", 1, float("inf")),
    ],
)
def test_pinned_work_or_inadequate_tariff_never_calls_transport(binding):
    async def scenario():
        controls = Controls()
        controls.provider = "anthropic"
        model = DatabaseControlledModel(controls, secret_store=MemorySecretStore())
        with model_binding(binding), pytest.raises(PortError) as caught:
            await model.generate(request(), Output)
        assert caught.value.error.category == ErrorCategory.VERSION_INCOMPATIBLE
        assert caught.value.error.model_execution.phase == "BEFORE_DISPATCH"

    asyncio.run(scenario())


def test_openai_bound_tariff_cannot_be_below_verified_model_floor():
    async def scenario():
        model = DatabaseControlledModel(Controls(), secret_store=MemorySecretStore())
        with model_binding(ModelBinding("openai", "gpt-6-sol", 0.0000001, 0.0000001)):
            with pytest.raises(PortError, match="MODEL_TARIFF_INCOMPATIBLE"):
                await model.generate(request(), Output)

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "provider,model",
    [
        ("openai", "claude-sonnet-5-5"),
        ("anthropic", "gpt-6-sol"),
        ("anthropic", "arbitrary"),
        ("exa", "claude-opus-5-5"),
    ],
)
def test_catalog_rejects_cross_provider_model_and_search_provider(provider, model):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        ProviderConfigurationBatch.model_validate(
            {
                "updates": [
                    {
                        "provider": provider,
                        "expected_version": 0,
                        "model_id": model,
                    }
                ]
            }
        )
