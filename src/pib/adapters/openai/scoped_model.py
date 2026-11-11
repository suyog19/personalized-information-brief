"""A client per external attempt, safe across durable activity event loops."""

from pydantic import BaseModel

from pib.adapters.model.scoped import ScopedModel
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.model.models import ModelRequest, ModelResponse


class ScopedOpenAIModel(ScopedModel):
    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = OpenAIModelAdapter(
            api_key=self.api_key,
            model=self.model,
            standard_pricing=self.standard_pricing,
            disable_cache_writes=self.disable_cache_writes,
            timeout_seconds=self.timeout_seconds,
        )
        try:
            return await adapter.generate(request, output_type)
        finally:
            # The exception carries its own immutable safe diagnostic. This copy
            # is for the operator only, never a shared-call accounting authority.
            self.last_response_metadata = dict(adapter.last_response_metadata)
            await adapter.aclose()
