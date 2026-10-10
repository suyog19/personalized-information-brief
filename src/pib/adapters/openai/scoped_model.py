"""A client per external attempt, safe across durable activity event loops."""

from pydantic import BaseModel

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.model.models import ModelRequest, ModelResponse


class ScopedOpenAIModel:
    def __init__(self, *, api_key: str, model: str, standard_pricing: bool = False) -> None:
        self.api_key = api_key
        self.model = model
        self.standard_pricing = standard_pricing

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = OpenAIModelAdapter(
            api_key=self.api_key, model=self.model, standard_pricing=self.standard_pricing
        )
        try:
            return await adapter.generate(request, output_type)
        finally:
            await adapter.aclose()
