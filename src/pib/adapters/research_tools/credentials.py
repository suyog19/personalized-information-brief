"""Attempt-local credential snapshots; prototypes never hold a saved credential."""

from copy import copy

from pydantic import JsonValue

from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.research_tools.http import ExaSearchAdapter
from pib.adapters.research_tools.portfolio import PortfolioSearchAdapter
from pib.application.provider_credentials import SecretStore, SecretUnavailable, contains_credential
from pib.tools.discovery import DiscoveryCapability
from pib.tools.models import ToolResponse
from pib.tools.research import SearchResult, SourceToolStatus, ToolDispatchAmbiguous


class ResolvingDiscoveryAdapter:
    def __init__(
        self,
        prototype: ExaSearchAdapter | PortfolioSearchAdapter,
        provider: str,
        store: SecretStore,
        controls: PostgresOperatorProviderControls,
    ) -> None:
        self.prototype, self.provider = prototype, provider
        self.store, self.controls = store, controls

    def capability(self) -> DiscoveryCapability | None:
        # Configuration/rights only. Async availability is filtered by AuthorizedResearchTools.
        return self.prototype.capability()

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        await self.controls.require_enabled(self.provider)
        try:
            credential = await self.store.get(self.provider)
        except SecretUnavailable:
            credential = None
        if credential is None:
            return ExaSearchAdapter._result(SourceToolStatus.DENIED, "Credential unavailable")
        await self.controls.require_enabled(self.provider)
        # Successful resolution admits this attempt's immutable snapshot. A delete/rotation
        # after this point does not cancel the in-flight attempt. Never mutate the prototype.
        attempt = copy(self.prototype)
        attempt.api_key = credential.get_secret_value()
        try:
            result = await attempt.discover(arguments)
            if contains_credential(result.model_dump(mode="json"), credential.get_secret_value()):
                return ExaSearchAdapter._result(
                    SourceToolStatus.UNAVAILABLE, "Provider metadata withheld", result.cost_usd
                )
            return result
        except Exception:
            raise ToolDispatchAmbiguous("Provider attempt requires reconciliation") from None
        finally:
            attempt.api_key = None

    async def revalidate_discovery(self, result: SearchResult) -> None:
        await self.prototype.revalidate_discovery(result)
