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
    from pib.adapters.openai.model import OpenAIModelAdapter

    adapter = OpenAIModelAdapter(
        api_key=api_key,
        model=settings.model,
        timeout_seconds=settings.limits.operation_timeout_seconds,
        standard_pricing=standard_pricing,
    )
    try:
        yield adapter
    finally:
        await adapter.aclose()
