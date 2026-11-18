"""Unpaid catalogue and provider-dispatch controls for added OpenAI Sol models."""

import asyncio

import pytest
from pydantic import SecretStr, ValidationError

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.secrets.memory import MemorySecretStore
from pib.application.model_catalog import (
    CATALOG_VERSION,
    MODELS_BY_PROVIDER,
    STANDARD_TOKEN_PRICES,
    supported_model,
)
from pib.application.provider_administration import (
    SUPPORTED_MODELS,
    ProviderConfigurationBatch,
)
from pib.core.errors import PortError
from pib.model.binding import ModelBinding, model_binding
from pib.model.models import ModelResponse, ModelUsage
from tests.unit.test_operator_model_dispatch import Output, request

OPENAI_SOL_MODELS = ("gpt-6-sol", "gpt-6.1-sol", "gpt-6.2-sol")
ADDED_MODELS = ("gpt-6.1-sol", "gpt-6.2-sol")
STANDARD_FLOOR = (0.000002, 0.000010)


class Controls:
    def __init__(self, model: str):
        self.model = model
        self.version = 1

    async def active(self):
        return {
            "provider": "openai",
            "model_id": self.model,
            "enabled": True,
            "version": self.version,
            "selection_version": 0,
        }

    async def require_active(self, snapshot):
        assert snapshot == await self.active()


def test_versioned_catalog_exposes_exact_three_openai_models_with_valid_rates():
    assert CATALOG_VERSION == "llm-catalog-2026-11-18-v2"
    assert MODELS_BY_PROVIDER["openai"] == OPENAI_SOL_MODELS
    assert SUPPORTED_MODELS == OPENAI_SOL_MODELS
    assert set(STANDARD_TOKEN_PRICES["openai"]) == set(OPENAI_SOL_MODELS)
    assert all(
        STANDARD_TOKEN_PRICES["openai"][name] == STANDARD_FLOOR for name in OPENAI_SOL_MODELS
    )
    assert MODELS_BY_PROVIDER["anthropic"] == ("claude-sonnet-5-5", "claude-opus-5-5")
    for name in ADDED_MODELS:
        assert supported_model("openai", name)
        assert not supported_model("anthropic", name)
    assert not supported_model("openai", "gpt-6.2-astra")
    assert not supported_model("openai", "gpt-6.3-sol")


@pytest.mark.parametrize("name", ADDED_MODELS)
def test_admin_provider_patch_accepts_new_models_but_not_cross_provider(name):
    patch = ProviderConfigurationBatch.model_validate(
        {"updates": [{"provider": "openai", "expected_version": 2, "model_id": name}]}
    )
    assert patch.updates[0].model_id == name
    with pytest.raises(ValidationError):
        ProviderConfigurationBatch.model_validate(
            {"updates": [{"provider": "anthropic", "expected_version": 2, "model_id": name}]}
        )


@pytest.mark.parametrize("name", ADDED_MODELS)
def test_new_model_dispatch_is_selected_only_with_matching_pin(monkeypatch, name):
    calls = []

    async def simulated_generate(self, model_request, output_type):
        calls.append(self.model)
        return ModelResponse(
            output={"answer": "synthetic"},
            provider="openai",
            model=self.model,
            usage=ModelUsage(input_tokens=2, output_tokens=2),
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", simulated_generate)

    async def scenario():
        store = MemorySecretStore()
        await store.put("openai", SecretStr("synthetic-only"), expected_revision="0")
        controls = Controls(name)
        model = DatabaseControlledModel(controls, secret_store=store)
        with model_binding(ModelBinding("openai", name, *STANDARD_FLOOR)):
            result = await model.generate(request(), Output)
            assert result.model == name
        # An existing programme pinned to gpt-6-sol cannot silently switch.
        with model_binding(ModelBinding("openai", "gpt-6-sol", *STANDARD_FLOOR)):
            with pytest.raises(PortError, match="PINNED_MODEL_CONFIGURATION_CHANGED"):
                await model.generate(request(), Output)

    asyncio.run(scenario())
    assert calls == [name]


@pytest.mark.parametrize("name", ADDED_MODELS)
def test_model_tariff_below_published_standard_floor_is_refused_before_dispatch(name):
    async def scenario():
        model = DatabaseControlledModel(Controls(name), secret_store=MemorySecretStore())
        with model_binding(ModelBinding("openai", name, 0.000001, 0.000005)):
            with pytest.raises(PortError, match="MODEL_TARIFF_INCOMPATIBLE"):
                await model.generate(request(), Output)

    asyncio.run(scenario())
