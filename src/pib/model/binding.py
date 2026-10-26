"""Attempt-local identity and tariff fence supplied by the owning Runtime call."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelBinding:
    provider: str
    model: str
    input_price_usd: float
    output_price_usd: float


_binding: ContextVar[ModelBinding | None] = ContextVar("pii_model_binding", default=None)


def current_binding() -> ModelBinding | None:
    return _binding.get()


@contextmanager
def model_binding(value: ModelBinding) -> Iterator[None]:
    token = _binding.set(value)
    try:
        yield
    finally:
        _binding.reset(token)
