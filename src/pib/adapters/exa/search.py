"""One explicit Exa auto search, no contents/synthesis/retries/provider fallback."""

import json

import httpx
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from pib.adapters.public_web.source import safe_url
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.tools.models import ToolRequest, ToolResponse
from pib.tools.public_research import TOOL_VERSION, PublicSearch, rejected

SEARCH_ENDPOINT = "https://api.exa.ai/search"
SEARCH_MAX_COST_USD = 0.007


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="ignore")
    url: str = Field(max_length=2048)
    title: str | None = Field(default=None, max_length=2000)
    publishedDate: str | None = Field(default=None, max_length=128)


class ExaResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    results: list[SearchHit] = Field(max_length=10)
    requestId: str | None = Field(default=None, min_length=1, max_length=512)
    costDollars: "ExaCost | None" = None


class ExaCost(BaseModel):
    model_config = ConfigDict(extra="ignore")
    total: float = Field(ge=0, allow_inf_nan=False)


class ExaSearch:
    def __init__(self, api_key: str, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
        if not api_key.strip():
            raise ValueError("Exa credential required")
        self.api_key, self.transport = api_key, transport

    async def execute(self, request: ToolRequest) -> ToolResponse:
        try:
            if request.tool_name != "public_search" or request.tool_version != TOOL_VERSION:
                return rejected()
            arguments = PublicSearch.model_validate(request.arguments)
            if contains_obvious_secret_or_payment_data(arguments.query):
                return rejected()
        except ValueError:
            return rejected()
        # Fixed endpoint, no proxy credentials, redirects or SDK retry defaults.
        async with httpx.AsyncClient(
            timeout=20, follow_redirects=False, trust_env=False, transport=self.transport
        ) as client:
            async with client.stream(
                "POST",
                SEARCH_ENDPOINT,
                headers={"x-api-key": self.api_key, "Accept-Encoding": "identity"},
                json={"query": arguments.query, "type": "auto", "numResults": arguments.limit},
            ) as response:
                # HTTP errors/response loss are ambiguous financial exposure. Runtime
                # retains STARTED and its reservation, never retries this paid request.
                response.raise_for_status()
                if (
                    response.is_redirect
                    or response.headers.get("content-encoding", "identity") != "identity"
                ):
                    raise ValueError("unexpected provider response")
                body = bytearray()
                async for chunk in response.aiter_raw():
                    body.extend(chunk)
                    if len(body) > 131072:
                        raise ValueError("bounded provider response exceeded")
        value = ExaResult.model_validate_json(body)
        if value.costDollars is not None and value.costDollars.total > SEARCH_MAX_COST_USD:
            raise ValueError("provider estimate exceeds reserved tariff")
        if len(value.results) > arguments.limit:
            raise ValueError("provider exceeded requested result count")
        hits: list[JsonValue] = []
        excluded = 0
        for hit in value.results:
            try:
                url = safe_url(hit.url)
            except ValueError:
                excluded += 1
                continue
            hits.append({"url": url, "title": hit.title, "published_at": hit.publishedDate})
        # Tariff-derived accounting, not an invoice: costDollars is documented as an
        # estimate. No optional billable features are requested. Reconcile dashboard
        # usage separately before asserting actual provider charges.
        content: dict[str, JsonValue] = {
            "results": hits,
            "excluded_unsafe_urls": excluded,
            "untrusted": True,
            "cost_basis": "configured_tariff",
            "provider_reported_estimate_usd": value.costDollars.total
            if value.costDollars is not None
            else None,
        }
        # Force JSON encoding now, before handing a result to durable settlement.
        json.dumps(content, allow_nan=False)
        return ToolResponse(
            content=content, cost_usd=SEARCH_MAX_COST_USD, provider_response_ref=value.requestId
        )
