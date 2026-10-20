"""PII discovery catalog and capability-specific arguments; never source evidence."""

from typing import Literal, Protocol

from pydantic import Field, JsonValue

from pib.core.types import Contract, Reference
from pib.tools.models import ToolResponse
from pib.tools.research import SearchResult

DISCOVERY_CATALOG_VERSION: Literal["discovery-catalog-v0.1"] = "discovery-catalog-v0.1"
EXA_CAPABILITY = "exa.metadata.v0.1"
REGISTRY_CAPABILITY = "test.registry.v0.1"


class RegistryOptions(Contract):
    collection: Literal["publications", "notices"]
    record_kind: Literal["primary", "amendment"]


class DiscoveryCapability(Contract):
    capability_ref: Reference
    provider_ref: Reference
    tool_name: str = Field(min_length=1, max_length=128)
    tool_version: Literal["v0.1"] = "v0.1"
    argument_contract: Literal["metadata-query-v0.1", "registry-query-v0.1"]
    description: str = Field(min_length=1, max_length=1000)
    max_results: int = Field(ge=1, le=10)
    max_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    rights_ref: Reference
    execution_kind: Literal["LIVE_ADAPTER", "CONTROLLED_SIMULATION"]


class DiscoveryAdapter(Protocol):
    def capability(self) -> DiscoveryCapability | None: ...
    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse: ...
    async def revalidate_discovery(self, result: SearchResult) -> None: ...
