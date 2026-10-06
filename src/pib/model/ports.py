from typing import Protocol

from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse


class ModelPort(Protocol):
    """One attempt, no technical retries. Runtime wraps this in a durable activity.

    Adapter submits output_type's schema and validates output with that exact type.
    Failures raise PortError. No vendor objects or exceptions cross this boundary.
    """

    async def generate(
        self, request: ModelRequest, output_type: type[BaseModel]
    ) -> ModelResponse: ...
