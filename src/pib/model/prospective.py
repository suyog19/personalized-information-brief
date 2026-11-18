"""Scoped prospective demand, never a balance, reservation or spending grant."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Literal

from pydantic import Field, model_validator

from pib.core.types import Contract, NonNegativeInt
from pib.model.capacity import OutputCapacityPolicy


class ProspectiveModelTail(Contract):
    version: Literal["prospective-model-tail-v0.1"] = "prospective-model-tail-v0.1"
    role_calls: dict[str, NonNegativeInt] = Field(max_length=12)
    policy: OutputCapacityPolicy
    input_price_usd: float = Field(gt=0, allow_inf_nan=False)
    output_price_usd: float = Field(gt=0, allow_inf_nan=False)
    cost_usd: float = Field(ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def known_roles(self) -> "ProspectiveModelTail":
        minimum = 0.0
        for role in self.role_calls:
            bound = self.policy.profile(role)
            minimum += self.role_calls[role] * (
                bound.max_input_bytes * self.input_price_usd
                + bound.max_output_tokens * self.output_price_usd
            )
        if self.cost_usd + 1e-9 < minimum:
            raise ValueError("prospective model tail understates role ceilings")
        return self

    @property
    def calls(self) -> int:
        return sum(self.role_calls.values())


_tail: ContextVar[ProspectiveModelTail | None] = ContextVar("prospective_model_tail", default=None)


def current_model_tail() -> ProspectiveModelTail | None:
    return _tail.get()


@contextmanager
def prospective_model_scope(tail: ProspectiveModelTail | None) -> Iterator[None]:
    if tail is None:
        yield
        return
    token = _tail.set(tail)
    try:
        yield
    finally:
        _tail.reset(token)
