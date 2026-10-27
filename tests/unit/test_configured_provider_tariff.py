"""CLI factory routing and tariff-scope conservation; synthetic transport only."""

import asyncio

import httpx
import pytest
from pydantic import SecretStr

from pib.adapters.model import provider_control
from pib.adapters.postgres import operator_controls
from pib.adapters.secrets.memory import MemorySecretStore
from pib.bootstrap import model
from pib.bootstrap.settings import Settings
from pib.core.errors import ModelExecutionEvidence
from pib.model.binding import ModelBinding, current_binding, model_binding
from tests.unit.test_anthropic_model import Output, payload, transport
from tests.unit.test_llm_provider_selection import Controls
from tests.unit.test_operator_model_dispatch import request


@pytest.fixture
def factory(monkeypatch):
    controls, store = Controls(), MemorySecretStore()
    controls.provider = "anthropic"
    asyncio.run(store.put("anthropic", SecretStr("synthetic-cli-key"), expected_revision="0"))
    monkeypatch.setattr(operator_controls, "PostgresOperatorProviderControls", lambda db: controls)
    monkeypatch.setattr(provider_control, "configured_secret_store", lambda: store)

    async def ready(provider):
        return True

    monkeypatch.setattr(model, "credential_configured", ready)
    monkeypatch.setenv("PIB_POSTGRES_DSN", "synthetic-never-connected")
    monkeypatch.delenv("PIB_INPUT_TOKEN_PRICE_USD", raising=False)
    monkeypatch.delenv("PIB_OUTPUT_TOKEN_PRICE_USD", raising=False)
    return Settings(model_provider="anthropic", model="claude-sonnet-5-5")


@pytest.mark.parametrize("environment", [False, True])
def test_cli_factory_reaches_anthropic_transport_with_explicit_tariff(
    factory, monkeypatch, environment
):
    calls = transport(monkeypatch, httpx.Response(200, json=payload()))
    kwargs = {"input_price_usd": 0.000002, "output_price_usd": 0.000010}
    if environment:
        monkeypatch.setenv("PIB_INPUT_TOKEN_PRICE_USD", "0.000002")
        monkeypatch.setenv("PIB_OUTPUT_TOKEN_PRICE_USD", "0.000010")
        kwargs = {}

    async def run():
        assert current_binding() is None
        async with model.configured_model(factory, **kwargs) as adapter:
            assert current_binding() == ModelBinding(
                "anthropic", "claude-sonnet-5-5", 0.000002, 0.000010
            )
            result = await adapter.generate(request(), Output)
            assert result.provider == "anthropic"
        assert current_binding() is None

    asyncio.run(run())
    assert len(calls) == 1 and calls[0].url.host == "api.anthropic.com"


@pytest.mark.parametrize(
    "incoming,outgoing",
    [(None, None), ("nan", "0.00001"), ("0.000002", "inf"), ("0.000001", "0.00001")],
)
def test_missing_nonfinite_or_underpriced_cli_tariff_blocks_before_transport(
    factory, monkeypatch, incoming, outgoing
):
    calls = transport(monkeypatch, httpx.Response(200, json=payload()))
    if incoming is not None:
        monkeypatch.setenv("PIB_INPUT_TOKEN_PRICE_USD", incoming)
    if outgoing is not None:
        monkeypatch.setenv("PIB_OUTPUT_TOKEN_PRICE_USD", outgoing)

    async def run():
        with pytest.raises(ValueError, match="tariff"):
            async with model.configured_model(factory):
                pytest.fail("Invalid tariff must fail before a caller can dispatch")
        assert current_binding() is None

    asyncio.run(run())
    assert calls == []


def test_cli_factory_preserves_and_cannot_replace_owning_binding(factory):
    async def run():
        original = ModelBinding("anthropic", "claude-sonnet-5-5", 0.000004, 0.000020)
        with model_binding(original):
            async with model.configured_model(factory):
                assert current_binding() == original
            with pytest.raises(ValueError, match="cannot replace"):
                async with model.configured_model(factory, input_price_usd=0.000002):
                    pass
            with pytest.raises(ValueError, match="differs"):
                async with model.configured_model(Settings(model="gpt-6-sol")):
                    pass
            assert current_binding() == original
        assert current_binding() is None

    asyncio.run(run())


def test_legacy_openai_factory_does_not_inherit_unrequested_price_configuration(
    factory, monkeypatch
):
    monkeypatch.setenv("PIB_INPUT_TOKEN_PRICE_USD", "nan")
    monkeypatch.setenv("PIB_OUTPUT_TOKEN_PRICE_USD", "nan")

    async def run():
        async with model.configured_model(Settings(model="gpt-6-sol")):
            assert current_binding() is None

    asyncio.run(run())


def test_historical_execution_receipt_serialization_omits_new_optional_usage():
    old = ModelExecutionEvidence(operation_ref="unit", phase="DISPATCH").model_dump(mode="json")
    assert (
        not {"cache_read_input_tokens", "cache_write_input_tokens", "provider_effort"} & old.keys()
    )
