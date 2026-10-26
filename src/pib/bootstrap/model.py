import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from pib.adapters.secrets.configuration import credential_configured
from pib.application.model_catalog import supported_model
from pib.bootstrap.settings import Settings
from pib.model.ports import ModelPort


@asynccontextmanager
async def configured_model(
    settings: Settings,
    *,
    standard_pricing: bool = False,
) -> AsyncIterator[ModelPort]:
    if settings.model is None:
        raise ValueError("PIB_MODEL must be configured; no default model is assumed")
    if not supported_model(settings.model_provider, settings.model):
        raise ValueError("Unsupported provider/model selection")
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
    yield adapter  # The scoped adapter closes its client after each attempt.
