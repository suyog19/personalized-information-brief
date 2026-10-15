"""Bounded provider-neutral tool envelopes, without a prescribed research strategy."""

from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, model_validator

from pib.core.types import Contract, Reference, Text

BoundedRef = Annotated[Reference, Field(max_length=512)]


class ToolRequest(Contract):
    operation_ref: BoundedRef
    tool_name: Text = Field(max_length=128)
    tool_version: Text = Field(max_length=64)
    information_boundary: Literal["PUBLIC", "OWNER"] = "PUBLIC"
    arguments: dict[str, JsonValue]

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if len(self.model_dump_json().encode("utf-8")) > 65536:
            raise ValueError("bounded tool request exceeded")
        return self


class ToolResponse(Contract):
    content: dict[str, JsonValue]
    cost_usd: float = Field(ge=0, allow_inf_nan=False)
    provider_response_ref: BoundedRef | None = None

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if len(self.model_dump_json().encode("utf-8")) > 65536:
            raise ValueError("bounded tool response exceeded")
        return self


class ToolPolicy(Contract):
    """Server-owned maximum per attempt; no provider pricing or spend approval implied."""

    max_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    timeout_seconds: float = Field(gt=0, le=120, allow_inf_nan=False)
