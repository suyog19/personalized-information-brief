import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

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
    if settings.model_provider != "openai":
        raise ValueError("only the openai adapter is installed for this entrypoint")
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        raise ValueError("OPENAI_API_KEY must be configured")
    from pib.adapters.model.provider_control import DatabaseControlledOpenAI
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls

    adapter = DatabaseControlledOpenAI(
        PostgresOperatorProviderControls(Database(os.environ["PIB_POSTGRES_DSN"])),
        expected_model=settings.model,
        timeout_seconds=settings.limits.operation_timeout_seconds,
        standard_pricing=standard_pricing,
    )
    yield adapter  # The scoped adapter closes its client after each attempt.
