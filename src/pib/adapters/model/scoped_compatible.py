"""Attempt-scoped OpenAI-compatible transport (Groq, Cerebras, OpenRouter)."""

from typing import Literal

from pydantic import BaseModel

from pib.adapters.model.openai_compatible import OpenAICompatibleAdapter
from pib.adapters.model.scoped import ScopedModel
from pib.model.models import ModelRequest, ModelResponse


class ScopedOpenAICompatibleModel(ScopedModel):
    def __init__(
        self,
        *,
        provider: Literal["groq", "cerebras", "openrouter"],
        api_key: str,
        model: str,
        timeout_seconds: int = 120,
        standard_pricing: bool = False,
        disable_cache_writes: bool = False,
    ) -> None:
        super().__init__(
            api_key=api_key,
            model=model,
            timeout_seconds=timeout_seconds,
            standard_pricing=standard_pricing,
            disable_cache_writes=disable_cache_writes,
        )
        self.provider: Literal["groq", "cerebras", "openrouter"] = provider

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = OpenAICompatibleAdapter(
            provider=self.provider,
            api_key=self.api_key,
            model=self.model,
            timeout_seconds=self.timeout_seconds,
        )
        try:
            return await adapter.generate(request, output_type)
        finally:
            self.last_response_metadata = dict(adapter.last_response_metadata)
