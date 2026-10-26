from typing import Protocol

from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse


class ModelPort(Protocol):
    """One attempt, no technical retries. Runtime wraps this in a durable activity.

    Adapter submits the domain schema or an explicitly versioned provider wire
    projection and validates decoded output with the exact original type. A wire
    projection carries domain/wire fingerprints in schema_evidence (selection v0.1).
    Failures raise PortError. No vendor objects or exceptions cross this boundary.
    """

    async def generate(
        self, request: ModelRequest, output_type: type[BaseModel]
    ) -> ModelResponse: ...
