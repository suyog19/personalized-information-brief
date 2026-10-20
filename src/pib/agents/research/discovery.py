"""Trusted selection binding and history locators; no provider execution or freshness oracle."""

from pydantic import JsonValue

from pib.agents.research.models import HistoricalSourceLead, ResearchDecision
from pib.core.fulfilment import HistoricalResearchContext
from pib.tools.discovery import EXA_CAPABILITY, DiscoveryCapability
from pib.tools.models import ToolRequest


def discovery_request(
    decision: ResearchDecision,
    capabilities: tuple[DiscoveryCapability, ...],
    operation_ref: str,
) -> ToolRequest:
    if decision.action != "search":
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
