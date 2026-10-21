"""Minimal provider configuration contract; budget is stored, not enforced."""

from decimal import Decimal
from typing import Any, Protocol

from pydantic import Field, StrictBool

from pib.core.types import Contract
from pib.identity.models import Principal

PROVIDERS = ("openai", "exa", "tavily", "parallel", "brave", "perplexity", "firecrawl")
SUPPORTED_MODELS = ("gpt-6-sol",)


class ProviderControlUpdate(Contract):
    expected_version: int = Field(ge=0, strict=True)
    enabled: StrictBool = False
    budget_usd: Decimal = Field(
        default=Decimal(0), ge=0, le=Decimal("1000000"), decimal_places=12, allow_inf_nan=False
    )
    model_id: str | None = Field(default=None, max_length=96)


def is_admin(principal: Principal) -> bool:
    return "ADMIN" in principal.roles


class ProviderAdministration(Protocol):
    async def list(self, principal: Principal) -> dict[str, Any]: ...
    async def update(
        self, principal: Principal, provider: str, value: ProviderControlUpdate
    ) -> dict[str, Any]: ...
