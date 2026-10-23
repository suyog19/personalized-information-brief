"""Offline interoperability adapter. Explicit TEST construction only; no network code."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Literal

from pydantic import Field, JsonValue, ValidationError

from pib.adapters.research_tools.http import SourceDenied
from pib.core.types import Contract
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.tools.discovery import REGISTRY_CAPABILITY, DiscoveryCapability, RegistryOptions
from pib.tools.models import ToolResponse
from pib.tools.research import (
    DiscoveryCandidate,
    DiscoveryRightsGrant,
    SearchRequest,
    SearchResult,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)


class RegistryRequest(SearchRequest):
    registry_options: RegistryOptions


class RegistryRecord(Contract):
    collection: Literal["publications", "notices"]
    record_kind: Literal["primary", "amendment"]
    terms: tuple[str, ...] = Field(min_length=1, max_length=20)
    candidate: DiscoveryCandidate


class SimulatedRegistryAdapter:
    """Structured collection lookup, not an emulation/certification of any vendor.

    The fixture credential and rights admission are revocable, as for a real adapter.
    Only controlled test records are accepted; absence means no fixture match.
    """

    def __init__(
        self,
        records: tuple[RegistryRecord, ...],
        grant: Callable[[], DiscoveryRightsGrant | None],
        *,
        test_environment: Literal["TEST"],
        credential_available: Callable[[], bool],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        outcome: Literal["OK", "UNAVAILABLE", "AMBIGUOUS"] = "OK",
    ) -> None:
        if test_environment != "TEST":
            raise ValueError("simulation requires explicit TEST composition")
        self.records, self.grant = records, grant
        self.credential_available, self.clock = credential_available, clock
        self.outcome = outcome
        self.calls: list[RegistryRequest] = []

    def capability(self) -> DiscoveryCapability | None:
        grant = self.grant()
        if (
            not self.credential_available()
            or grant is None
            or not (
                grant.expires_at > self.clock()
                and grant.retention_until > self.clock()
                and grant.allow_query_submission
                and grant.allow_metadata_retention
                and grant.allow_metadata_display
            )
        ):
            return None
        return DiscoveryCapability(
            capability_ref=REGISTRY_CAPABILITY,
            provider_ref="controlled-registry",
            tool_name="research.registry_search",
            argument_contract="registry-query-v0.1",
            description="TEST structured registry: explicit publications/notices collection "
            "and primary/amendment record kind, lexical term match within fixture records. "
            "Useful for targeted record discovery; not general web search or factual evidence.",
            max_results=7,
            max_cost_usd=0,
            rights_ref=grant.rights_ref,
            execution_kind="CONTROLLED_SIMULATION",
        )

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        try:
            request = RegistryRequest.model_validate(arguments)
        except ValidationError:
            return self._result(SourceToolStatus.INVALID, "Invalid registry arguments")
        capability = self.capability()
        if capability is None or contains_obvious_secret_or_payment_data(request.query):
            return self._result(SourceToolStatus.DENIED, "Registry admission denied")
        if request.max_results > capability.max_results:
            return self._result(SourceToolStatus.INVALID, "Registry result limit exceeded")
        self.calls.append(request)
        if self.outcome == "AMBIGUOUS":
            raise ToolDispatchAmbiguous("Simulated dispatched operation requires reconciliation")
        if self.outcome == "UNAVAILABLE":
            return self._result(SourceToolStatus.UNAVAILABLE, "Simulated settled unavailability")
        grant = self.grant()
        if grant is None:
            return self._result(SourceToolStatus.DENIED, "Registry grant revoked")
        candidates = tuple(
            record.candidate
            for record in self.records
            if record.collection == request.registry_options.collection
            and record.record_kind == request.registry_options.record_kind
            and any(term.casefold() in request.query.casefold() for term in record.terms)
        )[: request.max_results]
        return ToolResponse(
            content=SearchResult(
                status=SourceToolStatus.OK,
                reason="Controlled registry locators; not evidence or live verification",
                candidates=candidates,
                rights_ref=grant.rights_ref,
                retention_until=min(grant.retention_until, grant.expires_at),
            ).model_dump(mode="json"),
            cost_usd=0,
        )

    @staticmethod
    def _result(status: SourceToolStatus, reason: str) -> ToolResponse:
        return ToolResponse(
            content=SearchResult(status=status, reason=reason).model_dump(mode="json"), cost_usd=0
        )

    async def revalidate_discovery(self, result: SearchResult) -> None:
        capability = self.capability()
        if result.status == SourceToolStatus.OK and (
            capability is None
            or result.rights_ref != capability.rights_ref
            or result.retention_until is None
            or result.retention_until <= self.clock()
        ):
            raise SourceDenied("Cached registry rights expired or revoked")
