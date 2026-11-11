"""Shared attempt-local options, without importing a vendor SDK."""

from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse


class ScopedModel:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        standard_pricing: bool = False,
        disable_cache_writes: bool = False,
        timeout_seconds: int = 120,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.standard_pricing = standard_pricing
        self.disable_cache_writes = disable_cache_writes
        self.timeout_seconds = timeout_seconds
        self.last_response_metadata: dict[str, object] = {}

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        raise NotImplementedError
