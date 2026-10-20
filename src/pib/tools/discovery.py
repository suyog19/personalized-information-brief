"""PII discovery catalog and capability-specific arguments; never source evidence."""

from typing import Literal, Protocol

from pydantic import Field, JsonValue, model_validator

from pib.core.types import Contract, Reference
from pib.tools.models import ToolResponse
from pib.tools.research import SearchResult
from pib.tools.tavily_parallel import ParallelOptions, TavilyOptions
from pib.tools.web_provider_options import (
    BraveNewsOptions,
    BraveWebOptions,
    FirecrawlOptions,
    PerplexityOptions,
)

DISCOVERY_CATALOG_VERSION: Literal["discovery-catalog-v0.1"] = "discovery-catalog-v0.1"
EXA_CAPABILITY = "exa.metadata.v0.1"
REGISTRY_CAPABILITY = "test.registry.v0.1"


class RegistryOptions(Contract):
    collection: Literal["publications", "notices"]
    record_kind: Literal["primary", "amendment"]


class ProviderOptions(Contract):
    tavily: TavilyOptions | None = None
    parallel: ParallelOptions | None = None
    brave_web: BraveWebOptions | None = None
    brave_news: BraveNewsOptions | None = None
    perplexity: PerplexityOptions | None = None
    firecrawl: FirecrawlOptions | None = None

    @model_validator(mode="after")
    def one_provider(self) -> "ProviderOptions":
        if sum(getattr(self, name) is not None for name in type(self).model_fields) != 1:
            raise ValueError("exactly one provider option contract required")
        return self


class DiscoveryChoice(Contract):
    query: str = Field(min_length=1, max_length=1000)
    discovery_capability_ref: Reference
    registry_options: RegistryOptions | None = None
    provider_options: ProviderOptions | None = None
    revalidation_reason: str | None = Field(default=None, min_length=1, max_length=1000)


class DiscoveryCapability(Contract):
    capability_ref: Reference
    provider_ref: Reference
    tool_name: str = Field(min_length=1, max_length=128)
    tool_version: Literal["v0.1"] = "v0.1"
    argument_contract: Literal[
        "metadata-query-v0.1",
        "registry-query-v0.1",
        "tavily-query-v0.1",
        "parallel-query-v0.1",
        "brave-web-query-v0.1",
        "brave-news-query-v0.1",
        "perplexity-query-v0.1",
        "firecrawl-query-v0.1",
    ]
    description: str = Field(min_length=1, max_length=1000)
    max_results: int = Field(ge=1, le=10)
    max_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    rights_ref: Reference
    tariff_ref: Reference | None = None
    execution_kind: Literal["LIVE_ADAPTER", "CONTROLLED_SIMULATION", "OFFLINE_ADAPTER"]


class DiscoveryAdapter(Protocol):
    def capability(self) -> DiscoveryCapability | None: ...
    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse: ...
    async def revalidate_discovery(self, result: SearchResult) -> None: ...
