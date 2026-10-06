from typing import Protocol

from pydantic import BaseModel, Field, JsonValue

from pib.core.types import Contract, NonNegativeInt, PositiveInt, Reference, Text


class ModelRequest(Contract):
    operation_ref: Reference
    instructions: Text
    input_json: Text
    prompt_version: Text
    output_schema_version: Text
    max_output_tokens: PositiveInt


class ModelUsage(Contract):
    input_tokens: NonNegativeInt | None = None
    output_tokens: NonNegativeInt | None = None
    latency_ms: NonNegativeInt | None = None
    cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)


class ModelResponse(Contract):
    """Adapter-normalized result; provider acceptance is a separate evidence gate."""

    output: dict[str, JsonValue]
    provider: Text
    model: Text
    provider_response_ref: Reference | None = None
    usage: ModelUsage


class ModelPort(Protocol):
    """One attempt, no technical retries. Runtime wraps this in a durable activity.

    Adapter submits output_type's schema and validates output with that exact type.
    Failures raise PortError. No vendor objects or exceptions cross this boundary.
    """

    async def generate(
        self, request: ModelRequest, output_type: type[BaseModel]
    ) -> ModelResponse: ...
