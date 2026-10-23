from pydantic import Field, JsonValue

from pib.core.types import Contract, NonNegativeInt, PositiveInt, Reference, Text


class ModelRequest(Contract):
    actor_specialization_context: tuple[dict[str, JsonValue], ...] | None = Field(
        default=None, max_length=10, exclude_if=lambda value: value is None
    )
    specialization: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation_ref: Reference
    instructions: Text
    input_json: Text
    prompt_version: Text
    output_schema_version: Text
    max_output_tokens: PositiveInt
    max_input_bytes: PositiveInt | None = Field(default=None, exclude_if=lambda v: v is None)
    capacity_role: Text | None = Field(default=None, exclude_if=lambda v: v is None)
    capacity_policy_ref: Text | None = Field(default=None, exclude_if=lambda v: v is None)


class ModelUsage(Contract):
    reasoning_tokens: NonNegativeInt | None = Field(default=None, exclude_if=lambda v: v is None)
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
