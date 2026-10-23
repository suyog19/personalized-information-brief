"""Portfolio HTTP boundary; rights, tariffs and bounded single attempts.

Application composition admits HTTPS only behind current DB controls. Controlled
transports retain offline attribution; constructing an adapter never enables it.
"""

import json
import math
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, ClassVar

import httpx
from pydantic import JsonValue, ValidationError

from pib.adapters.research_tools.http import MAX_BYTES, SourceDenied, admitted_url
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.tools.discovery import DiscoveryCapability
from pib.tools.models import ToolResponse
from pib.tools.research import (
    DiscoveryRightsGrant,
    SearchRequest,
    SearchResult,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)


class PortfolioSearchAdapter:
    capability_ref: ClassVar[str]
    provider_ref: ClassVar[str]
    tool_name: ClassVar[str]
    argument_contract: ClassVar[Any]
    description: ClassVar[str]
    request_model: ClassVar[type[SearchRequest]]
    http_method: ClassVar[str] = "POST"
    max_results: ClassVar[int] = 10

    def __init__(
        self,
        api_key: str | None,
        grant: Callable[[], DiscoveryRightsGrant | None],
        *,
        max_cost_usd: float,
        tariff_ref: str | None = None,
        cost_per_unit_usd: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        live_authorization: Callable[[], bool] | None = None,
    ) -> None:
        if not math.isfinite(max_cost_usd) or max_cost_usd < 0:
            raise ValueError("bounded tariff ceiling required")
        if cost_per_unit_usd is not None and (
            not math.isfinite(cost_per_unit_usd) or cost_per_unit_usd < 0
        ):
            raise ValueError("bounded unit price required")
        self.api_key, self.grant = api_key, grant
        self.max_cost_usd, self.tariff_ref = max_cost_usd, tariff_ref
        self.cost_per_unit_usd, self.transport, self.clock = cost_per_unit_usd, transport, clock
        self.live_authorization = live_authorization

    def _grant(self) -> DiscoveryRightsGrant | None:
        grant = self.grant()
        if grant and (
            grant.expires_at > self.clock()
            and grant.retention_until > self.clock()
            and grant.allow_query_submission
            and grant.allow_metadata_retention
            and grant.allow_metadata_display
        ):
            return grant
        return None

    def capability(self) -> DiscoveryCapability | None:
        grant = self._grant()
        if (
            not self.api_key
            or not grant
            or not self.tariff_ref
            or (
                not isinstance(self.transport, httpx.MockTransport)
                and (self.live_authorization is None or not self.live_authorization())
            )
        ):
            return None
        return DiscoveryCapability(
            capability_ref=self.capability_ref,
            provider_ref=self.provider_ref,
            tool_name=self.tool_name,
            argument_contract=self.argument_contract,
            description=self.description,
            max_results=self.max_results,
            max_cost_usd=self.max_cost_usd,
            rights_ref=grant.rights_ref,
            execution_kind="OFFLINE_ADAPTER"
            if isinstance(self.transport, httpx.MockTransport)
            else "LIVE_ADAPTER",
            tariff_ref=self.tariff_ref,
        )

    def build_request(
        self, request: SearchRequest
    ) -> tuple[str, dict[str, str], dict[str, JsonValue]]:
        raise NotImplementedError

    def usage_cost(self, payload: dict[str, Any], request: SearchRequest) -> float:
        raise NotImplementedError

    def parse_response(self, payload: dict[str, Any], request: SearchRequest) -> ToolResponse:
        raise NotImplementedError

    @staticmethod
    def _result(status: SourceToolStatus, reason: str, cost: float = 0) -> ToolResponse:
        return ToolResponse(
            content=SearchResult(status=status, reason=reason).model_dump(mode="json"),
            cost_usd=cost,
        )

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        # This validation is unambiguously BEFORE external dispatch.
        try:
            request = self.request_model.model_validate(arguments)
        except ValidationError:
            return self._result(SourceToolStatus.INVALID, "Invalid capability-specific request")
        capability, grant = self.capability(), self._grant()
        if capability is None or grant is None:
            return self._result(SourceToolStatus.DENIED, "Offline provider admission unavailable")
        if request.max_results > capability.max_results:
            return self._result(SourceToolStatus.INVALID, "Capability result limit exceeded")
        if contains_research_secret_or_payment_data(arguments):
            return self._result(SourceToolStatus.DENIED, "Discovery request privacy denied")
        try:
            url, headers, body = self.build_request(request)
        except (TypeError, ValueError):
            return self._result(SourceToolStatus.INVALID, "Invalid provider request controls")
        wire_arguments: dict[str, Any] = (
            {"params": body} if self.http_method == "GET" else {"json": body}
        )
        try:
            async with httpx.AsyncClient(
                transport=self.transport, trust_env=False, follow_redirects=False, timeout=20
            ) as client:
                async with client.stream(
                    self.http_method,
                    url,
                    headers=headers,
                    **wire_arguments,
                ) as response:
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data.extend(chunk)
                        if len(data) > MAX_BYTES:
                            raise ToolDispatchAmbiguous("Provider response exceeds bound")
                    if response.status_code != 200:
                        raise ToolDispatchAmbiguous(
                            "Provider HTTP outcome needs charge reconciliation"
                        )
            payload = json.loads(data)
            if not isinstance(payload, dict):
                raise ValueError("response object required")
            cost = self.usage_cost(payload, request)
            if (
                isinstance(cost, bool)
                or not isinstance(cost, (int, float))
                or (not math.isfinite(cost) or cost < 0)
            ):
                raise ValueError("invalid usage cost")
        except Exception as exc:
            raise ToolDispatchAmbiguous("Provider dispatch/usage ambiguous; do not retry") from exc
        # Authoritative known usage survives every later metadata/rights failure.
        if cost > self.max_cost_usd:
            return self._result(
                SourceToolStatus.UNAVAILABLE, "Provider tariff exceeded; metadata withheld", cost
            )
        try:
            parsed = self.parse_response(payload, request)
            if parsed.cost_usd != cost:
                raise ValueError("metadata parsing changed authoritative charge")
            result = SearchResult.model_validate(parsed.content)
            if len(result.candidates) > request.max_results:
                raise ValueError("provider candidate bound exceeded")
            for candidate in result.candidates:
                admitted_url(str(candidate.url))
            if contains_research_secret_or_payment_data(parsed.model_dump(mode="json")):
                raise ValueError("response privacy denied")
            if self._grant() != grant or self.capability() is None:
                return self._result(SourceToolStatus.DENIED, "Provider admission revoked", cost)
            result = result.model_copy(
                update={
                    "rights_ref": grant.rights_ref,
                    "retention_until": min(grant.expires_at, grant.retention_until),
                    "candidates": tuple(
                        c.model_copy(
                            update={
                                "evidence_eligible": False,
                                "source_rights_eligible": False,
                                "source_rights_ref": None,
                                "source_rights_expires_at": None,
                            }
                        )
                        for c in result.candidates
                    ),
                }
            )
            return ToolResponse(
                content=result.model_dump(mode="json"),
                cost_usd=cost,
                provider_response_ref=parsed.provider_response_ref,
            )
        except Exception:
            return self._result(
                SourceToolStatus.UNAVAILABLE,
                "Completed provider operation; invalid metadata withheld",
                cost,
            )

    async def revalidate_discovery(self, result: SearchResult) -> None:
        capability = self.capability()
        if result.status == SourceToolStatus.OK and (
            capability is None
            or result.rights_ref != capability.rights_ref
            or result.retention_until is None
            or result.retention_until <= self.clock()
        ):
            raise SourceDenied("Cached portfolio admission expired or revoked")
