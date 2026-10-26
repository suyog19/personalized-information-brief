"""Attempt-scoped Anthropic transport; retain no client or credential after a call."""

from pydantic import BaseModel

from pib.adapters.model.anthropic import AnthropicModelAdapter
from pib.adapters.model.scoped import ScopedModel
from pib.model.models import ModelRequest, ModelResponse


class ScopedAnthropicModel(ScopedModel):
    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = AnthropicModelAdapter(
            api_key=self.api_key,
            model=self.model,
            timeout_seconds=self.timeout_seconds,
        )
        try:
            return await adapter.generate(request, output_type)
        finally:
            self.last_response_metadata = dict(adapter.last_response_metadata)
