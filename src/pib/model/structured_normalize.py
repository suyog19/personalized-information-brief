"""Provider-neutral cleanup of decoded structured model output, before schema validation.

Every model adapter (Gemini, OpenAI-compatible, Anthropic, OpenAI) calls
``normalize_structured_output`` on the decoded JSON object. Rules are keyed on the
shape of the output (its fields), never on the provider or model, so the same output
is treated the same way whichever model produced it.

The rules only remove harmless drift that strict validation would otherwise reject:
null-filled sibling fields, fields irrelevant to the chosen action, over-long free
text, and references that point at tool receipts instead of source observations.
They never invent content, and validation still runs afterwards.
"""

import json
from typing import Any

from pydantic import BaseModel
from pydantic_core import PydanticUndefined

# Fields a research decision leaves empty for each action.
_SEARCH_PARALLEL_CLEARS = (
    "query",
    "url",
    "section",
    "knowledge_query",
    "discovery_capability_ref",
    "registry_options",
    "provider_options",
    "revalidation_reason",
    "recheck_denial",
)
_NON_DISCOVERY_CLEARS = (
    "discovery_capability_ref",
    "registry_options",
    "provider_options",
    "revalidation_reason",
)
_TEST_REGISTRY = "test.registry.v0.1"


def normalize_structured_output(decoded: Any, output_type: type[BaseModel]) -> Any:
    """Return ``decoded`` with harmless drift removed (mutates and returns the same object)."""
    if not isinstance(decoded, dict):
        return decoded
    _fill_defaults(decoded, output_type)
    _drop_unknown_nulls(decoded, output_type)
    fields = output_type.model_fields
    if "action" in fields and "discovery_choices" in fields:
        _normalize_research_decision(decoded)
    _normalize_clarification(decoded)
    _normalize_review_references(decoded)
    _normalize_inconclusive_proposal(decoded)
    return decoded


# ---- generic -------------------------------------------------------------------------


def _fill_defaults(decoded: dict[str, Any], output_type: type[BaseModel]) -> None:
    """A null for a field that has a real default means "use the default"."""
    for key, info in output_type.model_fields.items():
        if decoded.get(key) is None and info.default not in (None, PydanticUndefined):
            decoded[key] = info.default


def _drop_unknown_nulls(decoded: dict[str, Any], output_type: type[BaseModel]) -> None:
    for key in list(decoded):
        if key not in output_type.model_fields and decoded[key] is None:
            decoded.pop(key)


def _null_only_options(container: dict[str, Any]) -> None:
    """Some models write "no provider options" as an object of all-null providers."""
    options = container.get("provider_options")
    if isinstance(options, dict) and all(value is None for value in options.values()):
        container["provider_options"] = None


def _trim_query(value: Any, limit: int = 380) -> Any:
    if not isinstance(value, str) or len(value) <= limit:
        return value
    if " site:" in value:
        head = value.split(" site:", 1)[0].strip()
        if head:
            value = head
    if len(value) <= limit:
        return value
    cut = value[:limit].rsplit(" ", 1)[0].strip()
    return cut or value[:limit]


def _sanitize_provider_options(options: Any) -> None:
    if not isinstance(options, dict):
        return
    tavily = options.get("tavily")
    if isinstance(tavily, dict):
        for key in ("include_domains", "exclude_domains"):
            if isinstance(tavily.get(key), list):
                seen: list[str] = []
                for item in tavily[key]:
                    if isinstance(item, str) and item.strip() and item not in seen:
                        seen.append(item[:253])
                        if len(seen) >= 20:
                            break
                tavily[key] = seen
        if tavily.get("include_domains_mode") and not tavily.get("include_domains"):
            tavily["include_domains_mode"] = None
        if tavily.get("filter_by_language") and not tavily.get("language"):
            tavily["filter_by_language"] = False
    parallel = options.get("parallel")
    if isinstance(parallel, dict):
        policy = parallel.get("source_policy")
        if isinstance(policy, dict):
            for key in ("include_domains", "exclude_domains"):
                if isinstance(policy.get(key), list):
                    policy[key] = policy[key][:20]


# ---- research decision ------------------------------------------------------------------


def _normalize_research_decision(decoded: dict[str, Any]) -> None:
    _null_only_options(decoded)
    choices = decoded.get("discovery_choices")
    if isinstance(choices, list):
        for choice in choices:
            if isinstance(choice, dict):
                _null_only_options(choice)
    if isinstance(decoded.get("query"), str):
        decoded["query"] = _trim_query(decoded["query"])
    if isinstance(decoded.get("revalidation_reason"), str):
        decoded["revalidation_reason"] = decoded["revalidation_reason"][:1000]
    if isinstance(decoded.get("section"), str):
        decoded["section"] = decoded["section"][:200]
    if isinstance(decoded.get("gaps"), list):
        decoded["gaps"] = decoded["gaps"][:20]
    _sanitize_provider_options(decoded.get("provider_options"))
    action = decoded.get("action")
    if action == "search_parallel":
        for key in _SEARCH_PARALLEL_CLEARS:
            if key in decoded:
                decoded[key] = None
        decoded["offset"] = 0
        if isinstance(choices, list):
            for choice in choices:
                if isinstance(choice, dict):
                    if isinstance(choice.get("query"), str):
                        choice["query"] = _trim_query(choice["query"])
                    if choice.get("discovery_capability_ref") != _TEST_REGISTRY:
                        choice["registry_options"] = None
                    _sanitize_provider_options(choice.get("provider_options"))
    elif action in {"inspect", "retrieve_knowledge", "finish"}:
        for key in _NON_DISCOVERY_CLEARS:
            if key in decoded:
                decoded[key] = None
        if "discovery_choices" in decoded:
            decoded["discovery_choices"] = []
    if action == "search":
        decoded["url"] = None
        decoded["offset"] = 0
        decoded["section"] = None
        decoded["knowledge_query"] = None
        if decoded.get("discovery_capability_ref") != _TEST_REGISTRY:
            decoded["registry_options"] = None
        if "recheck_denial" in decoded:
            decoded["recheck_denial"] = None
        if "discovery_choices" in decoded:
            decoded["discovery_choices"] = []
    elif action == "inspect":
        decoded["query"] = None
        decoded["knowledge_query"] = None
    elif action == "finish":
        decoded["query"] = None
        decoded["url"] = None
        decoded["offset"] = 0
        decoded["section"] = None
        decoded["knowledge_query"] = None
        if "recheck_denial" in decoded:
            decoded["recheck_denial"] = None


# ---- intent clarification -----------------------------------------------------------------


def _normalize_clarification(decoded: dict[str, Any]) -> None:
    """A select question without candidates can only be answered as free text."""
    decision = decoded.get("decision")
    if not (isinstance(decision, dict) and decision.get("kind") == "REQUEST_USER_INPUT"):
        return
    request = decision.get("request")
    if (
        isinstance(request, dict)
        and not request.get("candidates")
        and request.get("response_mode") in {"SINGLE_SELECT", "MULTI_SELECT"}
    ):
        request["response_mode"] = "FREE_TEXT"
        request["allow_free_text"] = True
        request["candidate_refs"] = []


# ---- independent review -------------------------------------------------------------------


def _observation_refs(refs: list[Any]) -> list[str]:
    """Tool receipts (``tool:…``) are not source observations and cannot support a claim."""
    return [ref for ref in refs if isinstance(ref, str) and not ref.startswith("tool:")]


def _normalize_review_references(decoded: dict[str, Any]) -> None:
    issues = decoded.get("issues")
    if isinstance(issues, list):
        for issue in issues:
            if isinstance(issue, dict) and isinstance(issue.get("observation_refs"), list):
                issue["observation_refs"] = _observation_refs(issue["observation_refs"])
    sufficiency = decoded.get("sufficiency")
    if not isinstance(sufficiency, dict):
        return
    requirements = sufficiency.get("requirements")
    if isinstance(requirements, list):
        for item in requirements:
            if isinstance(item, dict) and isinstance(item.get("observation_refs"), list):
                item["observation_refs"] = _observation_refs(item["observation_refs"])
                # "Established" with no source observation left is not established.
                if not item["observation_refs"] and item.get("status") in {
                    "ESTABLISHED",
                    "REPORTING_OMISSION_ESTABLISHED",
                }:
                    item["status"] = "UNINSPECTED"
    claims = sufficiency.get("claims")
    if isinstance(claims, list):
        for item in claims:
            if isinstance(item, dict) and isinstance(item.get("observation_refs"), list):
                item["observation_refs"] = _observation_refs(item["observation_refs"])
    origins = sufficiency.get("source_origins")
    if isinstance(origins, list):
        kept = []
        for item in origins:
            if isinstance(item, dict) and isinstance(item.get("observation_refs"), list):
                refs = _observation_refs(item["observation_refs"])
                if refs:
                    item["observation_refs"] = refs
                    kept.append(item)
        sufficiency["source_origins"] = kept


# ---- research proposal ----------------------------------------------------------------------


def _normalize_inconclusive_proposal(decoded: dict[str, Any]) -> None:
    """An INCONCLUSIVE outcome supports no findings: keep its claims only as limitations."""
    outcome = decoded.get("outcome")
    if not (isinstance(outcome, dict) and outcome.get("assessment") == "INCONCLUSIVE"):
        return
    if outcome.get("findings"):
        limitations = list(outcome.get("limitations") or [])
        for finding in outcome["findings"]:
            if isinstance(finding, dict) and isinstance(finding.get("claim"), str):
                if finding["claim"] not in limitations:
                    limitations.append(finding["claim"])
        outcome["limitations"] = limitations[:20]
        outcome["findings"] = []
    briefing = decoded.get("briefing")
    if isinstance(briefing, dict) and briefing.get("findings"):
        briefing["findings"] = []
    if isinstance(decoded.get("assessments"), list):
        decoded["assessments"] = [
            item
            for item in decoded["assessments"]
            if isinstance(item, dict)
            and isinstance(item.get("observation_ref"), str)
            and not item["observation_ref"].startswith("tool:")
        ]


# ---- tolerant parsing ----------------------------------------------------------------------


def _strip_trailing_commas(text: str) -> str:
    """Drop commas that directly precede ``}`` or ``]``, ignoring string contents."""
    out: list[str] = []
    in_string = escaped = False
    pending_comma: int | None = None
    for char in text:
        if in_string:
            out.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            pending_comma = None
            in_string = True
            out.append(char)
        elif char == ",":
            pending_comma = len(out)
            out.append(char)
        elif char in "}]":
            if pending_comma is not None:
                out.pop(pending_comma)
            pending_comma = None
            out.append(char)
        else:
            if not char.isspace():
                pending_comma = None
            out.append(char)
    return "".join(out)


def loads_structured_json(text: str) -> Any:
    """Parse model JSON; if strict parsing fails, retry once without trailing commas.

    Trailing commas are the most common slip when a provider does not enforce the JSON
    grammar. Nothing else is relaxed: any other syntax error still raises.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        repaired = _strip_trailing_commas(text)
        if repaired == text:
            raise
        return json.loads(repaired)
