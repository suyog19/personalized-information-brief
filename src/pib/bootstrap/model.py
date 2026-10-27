import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, nullcontext
from math import isfinite

from pib.adapters.secrets.configuration import credential_configured
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, supported_model
from pib.bootstrap.settings import Settings
from pib.model.binding import ModelBinding, current_binding, model_binding
from pib.model.ports import ModelPort


@asynccontextmanager
async def configured_model(
    settings: Settings,
    *,
    standard_pricing: bool = False,
    input_price_usd: float | None = None,
    output_price_usd: float | None = None,
) -> AsyncIterator[ModelPort]:
    if settings.model is None:
        raise ValueError("PIB_MODEL must be configured; no default model is assumed")
    if not supported_model(settings.model_provider, settings.model):
        raise ValueError("Unsupported provider/model selection")
    inherited = current_binding()
    binding = inherited
    if inherited is not None:
        if (inherited.provider, inherited.model) != (settings.model_provider, settings.model):
            raise ValueError("Configured model differs from the owning model binding")
        if any(
            value is not None and value != bound
            for value, bound in (
                (input_price_usd, inherited.input_price_usd),
                (output_price_usd, inherited.output_price_usd),
            )
        ):
            raise ValueError("Configured tariff cannot replace the owning model binding")
    elif settings.model_provider == "anthropic" or any(
        value is not None for value in (input_price_usd, output_price_usd)
    ):
        # Existing CLI callers can supply explicit bootstrap tariff configuration.
        # A rate binding does not create an allowance or authorize spending.
        try:
            incoming = input_price_usd
            outgoing = output_price_usd
            if settings.model_provider == "anthropic":
                if incoming is None:
                    incoming = float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"])
                if outgoing is None:
                    outgoing = float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"])
            if incoming is None or outgoing is None:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise ValueError("Explicit finite provider/model tariff required") from None
        binding = ModelBinding(settings.model_provider, settings.model, incoming, outgoing)
    if binding is not None:
        floor = STANDARD_TOKEN_PRICES[settings.model_provider][settings.model]
        if any(
            isinstance(rate, bool) or not isfinite(rate) or rate < minimum
            for rate, minimum in zip(
                (binding.input_price_usd, binding.output_price_usd), floor, strict=True
            )
        ):
            raise ValueError("Configured tariff does not cover the selected model")
    if not await credential_configured(settings.model_provider):
        raise ValueError("Provider credential unavailable")
    from pib.adapters.model.provider_control import DatabaseControlledModel
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls

    adapter = DatabaseControlledModel(
        PostgresOperatorProviderControls(Database(os.environ["PIB_POSTGRES_DSN"])),
        expected_model=settings.model,
        expected_provider=settings.model_provider,
        timeout_seconds=settings.limits.operation_timeout_seconds,
        standard_pricing=standard_pricing,
    )
    with model_binding(binding) if binding is not None and inherited is None else nullcontext():
        yield adapter  # The scoped adapter closes its client after each attempt.
