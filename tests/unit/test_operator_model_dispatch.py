"""Guarded model dispatch tests: no provider account or PostgreSQL required."""
import asyncio
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.operator_control import OperatorControlledModel


class Output(BaseModel):
    answer: str


def request() -> ModelRequest:
    return ModelRequest(
        operation_ref="model-operator-gate-0001",
        instructions="Only fixture instructions",
        input_json='{"question":"fixture"}',
        prompt_version="synthetic",
        output_schema_version="synthetic",
        max_output_tokens=100,
    )


class Controls:
    def __init__(self, denied: bool = False) -> None:
        self.events: list[object] = []
        self.denied = denied

    async def reserve(self, provider: str, operation: str, ref: str) -> None:
        self.events.append(("reserve", provider, operation, ref))
        if self.denied:
            raise RuntimeError("disabled or zero budget")

    async def settle(self, ref: str, actual: Decimal | None) -> None:
        self.events.append(("settle", ref, actual))


class Provider:
    def __init__(self, failing: bool = False, cost: float | None = 0.002) -> None:
        self.calls = 0
        self.failing = failing
        self.cost = cost

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        self.calls += 1
        if self.failing:
            raise RuntimeError("synthetic ambiguous provider outcome")
        return ModelResponse(
            output={"answer": "fixture"},
            provider="openai",
            model="fixture",
            usage=ModelUsage(
                input_tokens=200, output_tokens=50, cost_usd=self.cost
            ),
        )


def guard(provider: Provider, controls: Controls) -> OperatorControlledModel:
    return OperatorControlledModel(
        provider, controls,
        input_token_price_usd=0.000002,
        output_token_price_usd=0.000010,
    )


def test_disabled_control_blocks_before_provider_call() -> None:
    provider, controls = Provider(), Controls(denied=True)
    with pytest.raises(RuntimeError):
        asyncio.run(guard(provider, controls).generate(request(), Output))
    assert provider.calls == 0
    assert len(controls.events) == 1


def test_approved_operation_settles_actual_usage() -> None:
    provider, controls = Provider(), Controls()
    answer = asyncio.run(guard(provider, controls).generate(request(), Output))
    assert answer.output["answer"] == "fixture"
    assert provider.calls == 1
    assert controls.events[-1] == ("settle", request().operation_ref, Decimal("0.002"))


def test_ambiguous_provider_failure_keeps_unknown_charge_reserved() -> None:
    provider, controls = Provider(failing=True), Controls()
    with pytest.raises(RuntimeError):
        asyncio.run(guard(provider, controls).generate(request(), Output))
    assert provider.calls == 1
    assert controls.events[-1] == ("settle", request().operation_ref, None)


def test_missing_cost_uses_bounded_known_token_usage() -> None:
    provider, controls = Provider(cost=None), Controls()
    asyncio.run(guard(provider, controls).generate(request(), Output))
    assert controls.events[-1] == (
        "settle", request().operation_ref, Decimal("0.000900")
    )
