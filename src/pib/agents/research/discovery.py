"""Trusted selection binding and history locators; no provider execution or freshness oracle."""

from pydantic import JsonValue

from pib.agents.research.models import HistoricalSourceLead, ResearchDecision
from pib.core.fulfilment import HistoricalResearchContext
from pib.runtime.policy import fingerprint
from pib.tools.discovery import EXA_CAPABILITY, DiscoveryCapability, DiscoveryChoice
from pib.tools.models import ToolRequest


def discovery_request(
    decision: ResearchDecision | DiscoveryChoice,
    capabilities: tuple[DiscoveryCapability, ...],
    operation_ref: str,
) -> ToolRequest:
    if isinstance(decision, ResearchDecision) and decision.action != "search":
        raise ValueError("discovery requires a search decision")
    selected = decision.discovery_capability_ref or EXA_CAPABILITY
    capability = next((c for c in capabilities if c.capability_ref == selected), None)
    if capability is None:
        raise ValueError("discovery capability is not admitted")
    arguments: dict[str, JsonValue] = {
        "query": decision.query,
        "max_results": min(7, capability.max_results),
    }
    if capability.argument_contract == "registry-query-v0.1":
        if decision.registry_options is None:
            raise ValueError("registry capability requires collection and record kind")
        arguments["registry_options"] = decision.registry_options.model_dump(mode="json")
    elif decision.registry_options is not None:
        raise ValueError("registry options do not apply to metadata search")
    provider_fields = {
        "tavily-query-v0.1": "tavily",
        "parallel-query-v0.1": "parallel",
        "brave-web-query-v0.1": "brave_web",
        "brave-news-query-v0.1": "brave_news",
        "perplexity-query-v0.1": "perplexity",
        "firecrawl-query-v0.1": "firecrawl",
    }
    field = provider_fields.get(capability.argument_contract)
    if field:
        options = getattr(decision.provider_options, field, None)
        if options is None:
            raise ValueError("selected provider requires its own typed options")
        arguments["options"] = options.model_dump(mode="json")
    elif decision.provider_options is not None:
        raise ValueError("provider options do not apply to selected capability")
    return ToolRequest(
        operation_ref=operation_ref,
        tool_name=capability.tool_name,
        tool_version=capability.tool_version,
        arguments=arguments,
    )


def historical_source_leads(
    contexts: tuple[HistoricalResearchContext, ...],
) -> tuple[HistoricalSourceLead, ...]:
    leads = []
    seen = set()
    for context in contexts:
        for source in context.source_attribution:
            key = (context.run_ref, source.observation_ref, source.source_url)
            if key not in seen:
                seen.add(key)
                leads.append(
                    HistoricalSourceLead(
                        url=source.source_url,
                        run_ref=context.run_ref,
                        observation_ref=source.observation_ref,
                        observed_at=source.observed_at,
                        status=context.status,
                    )
                )
    return tuple(leads[:40])


def discovery_fingerprint(request: ToolRequest) -> str:
    return fingerprint(
        {"tool": request.tool_name, "version": request.tool_version, "arguments": request.arguments}
    )


def discovery_requests(
    decision: ResearchDecision,
    capabilities: tuple[DiscoveryCapability, ...],
    action_ref: str,
) -> tuple[ToolRequest, ...]:
    from pib.runtime.tool import tool_operation_ref

    if decision.action == "search":
        selected = discovery_request(decision, capabilities, "binding")
        return (
            selected.model_copy(
                update={
                    "operation_ref": tool_operation_ref(action_ref, selected.tool_name),
                }
            ),
        )
    if decision.action != "search_parallel":
        raise ValueError("discovery action required")
    requests = tuple(
        discovery_request(
            choice, capabilities, tool_operation_ref(action_ref, f"discovery:{index}")
        )
        for index, choice in enumerate(decision.discovery_choices)
    )
    if len({discovery_fingerprint(request) for request in requests}) != len(requests):
        raise ValueError("duplicate discovery operations in parallel set")
    refs = tuple(request.operation_ref for request in requests)
    batch_ref = "discovery-batch:" + fingerprint([action_ref, refs])
    return tuple(
        request.model_copy(update={"batch_ref": batch_ref, "batch_operation_refs": refs})
        for request in requests
    )
