"""A client per external attempt, safe across durable activity event loops."""

from pydantic import BaseModel

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.model.models import ModelRequest, ModelResponse


class ScopedOpenAIModel:
    def __init__(self, *, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        adapter = OpenAIModelAdapter(api_key=self.api_key, model=self.model)
        try:
            return await adapter.generate(request, output_type)
        finally:
            await adapter.aclose()
