"""Attempt-scoped Gemini transport; retain no client or credential after a call."""

from pydantic import BaseModel

from pib.adapters.model.gemini import GeminiModelAdapter
from pib.adapters.model.scoped import ScopedModel
from pib.model.models import ModelRequest, ModelResponse


class ScopedGeminiModel(ScopedModel):
    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = GeminiModelAdapter(
            api_key=self.api_key,
            model=self.model,
            timeout_seconds=self.timeout_seconds,
        )
        try:
            return await adapter.generate(request, output_type)
        finally:
            self.last_response_metadata = dict(adapter.last_response_metadata)
