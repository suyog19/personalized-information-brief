"""Minimal provider configuration contract; budget is stored, not enforced."""

from decimal import Decimal
from typing import Any, Protocol

from pydantic import Field, StrictBool, model_validator

from pib.application.model_catalog import MODELS_BY_PROVIDER, supported_model
from pib.core.types import Contract
from pib.identity.models import Principal

PROVIDERS = (
    "openai",
    "anthropic",
    "gemini",
    "groq",
    "cerebras",
    "openrouter",
    "exa",
    "tavily",
    "parallel",
    "brave",
    "perplexity",
    "firecrawl",
)
SUPPORTED_MODELS = MODELS_BY_PROVIDER["openai"]


class ProviderControlUpdate(Contract):
    expected_version: int = Field(ge=0, strict=True)
    enabled: StrictBool = False
    budget_usd: Decimal = Field(
        default=Decimal(0), ge=0, le=Decimal("1000000"), decimal_places=0, allow_inf_nan=False
    )
    model_id: str | None = Field(default=None, max_length=96)


class ProviderConfigurationPatch(Contract):
    provider: str = Field(max_length=32)
    expected_version: int = Field(ge=0, strict=True)
    enabled: StrictBool | None = None
    budget_usd: Decimal | None = Field(
        default=None, ge=0, le=Decimal("1000000"), decimal_places=0, allow_inf_nan=False
    )
    model_id: str | None = Field(default=None, max_length=96)

    @model_validator(mode="after")
    def valid_patch(self) -> "ProviderConfigurationPatch":
        fields = self.model_fields_set - {"provider", "expected_version"}
        if (
            self.provider not in PROVIDERS
            or not fields
            or ("enabled" in fields and self.enabled is None)
            or ("budget_usd" in fields and self.budget_usd is None)
            or (
                "model_id" in fields
                and (
                    self.provider not in MODELS_BY_PROVIDER
                    or (
                        self.model_id is not None
                        and not supported_model(self.provider, self.model_id)
                    )
                )
            )
        ):
            raise ValueError("Invalid provider configuration patch")
        return self


class ActiveLLMUpdate(Contract):
    provider: str
    expected_version: int = Field(ge=0, strict=True)
    expected_provider_version: int = Field(ge=0, strict=True)

    @model_validator(mode="after")
    def supported_provider(self) -> "ActiveLLMUpdate":
        if self.provider not in MODELS_BY_PROVIDER:
            raise ValueError("Unsupported LLM provider")
        return self


class ProviderConfigurationBatch(Contract):
    updates: tuple[ProviderConfigurationPatch, ...] = Field(default=(), max_length=12)
    active_llm: ActiveLLMUpdate | None = None

    @model_validator(mode="after")
    def unique_providers(self) -> "ProviderConfigurationBatch":
        if not self.updates and self.active_llm is None:
            raise ValueError("Empty configuration batch")
        if len({item.provider for item in self.updates}) != len(self.updates):
            raise ValueError("Duplicate provider")
        return self


def is_admin(principal: Principal) -> bool:
    return "ADMIN" in principal.roles


class ProviderAdministration(Protocol):
    async def list(self, principal: Principal) -> dict[str, Any]: ...
    async def update(
        self, principal: Principal, provider: str, value: ProviderControlUpdate
    ) -> dict[str, Any]: ...
    async def batch(
        self, principal: Principal, value: ProviderConfigurationBatch
    ) -> dict[str, Any]: ...
