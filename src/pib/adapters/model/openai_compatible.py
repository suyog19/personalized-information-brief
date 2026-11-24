"""OpenAI-compatible Chat Completions adapter for Groq Cloud, Cerebras, and OpenRouter.

Uses Authorization: Bearer header so transport credentials never appear in URLs or traces.
"""

import hashlib
import json
import os
import time
from typing import Any, Literal

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from pib.adapters.model.trace_http import capture_request, capture_response
from pib.application.model_catalog import MODELS_BY_PROVIDER, STANDARD_TOKEN_PRICES, supported_model
from pib.application.provider_credentials import contains_credential
from pib.core.errors import ControlError, ErrorCategory, ModelFailureDiagnostics, PortError
from pib.model.capacity import check_capacity
from pib.model.execution import execution_failure
from pib.model.execution_trace import trace
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.schema import structured_schema

COMPATIBLE_ENDPOINTS: dict[str, str] = {
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "cerebras": "https://api.cerebras.ai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}


def _compact_schema(node: Any) -> Any:
    """Strip redundant JSON Schema 'title' annotations to reduce prompt token overhead."""
    if isinstance(node, dict):
        return {k: _compact_schema(v) for k, v in node.items() if k != "title"}
    if isinstance(node, list):
        return [_compact_schema(item) for item in node]
    return node


class OpenAICompatibleAdapter:
    def __init__(
        self,
        *,
        provider: Literal["groq", "cerebras", "openrouter"],
        api_key: str,
        model: str,
        timeout_seconds: int = 120,
    ) -> None:
        if (
            provider not in COMPATIBLE_ENDPOINTS
            or not api_key
            or not supported_model(provider, model)
        ):
            raise ValueError(f"{provider} configuration unavailable")
        self.provider = provider
        self.model = model
        self._credential = SecretStr(api_key)
        self.timeout_seconds = timeout_seconds
        self.last_response_metadata: dict[str, object] = {}

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        started = time.monotonic()
        self.last_response_metadata = {}
        usage = ModelUsage()
        receipt: ModelResponse | None = None
        completion_status: Literal["completed", "incomplete", "unknown"] = "unknown"
        incomplete_reason: Literal["max_output_tokens"] | None = None

        def failure(category: ErrorCategory, code: str) -> PortError:
            error = PortError(
                ControlError(
                    category=category,
                    code=code,
                    operation_ref=request.operation_ref,
                    diagnostics=ModelFailureDiagnostics(
                        operation_fingerprint=hashlib.sha256(
                            request.operation_ref.encode()
                        ).hexdigest(),
                        model_fingerprint=hashlib.sha256(self.model.encode()).hexdigest(),
                        completion_status=completion_status,
                        incomplete_reason=incomplete_reason,
                        max_output_tokens=request.max_output_tokens,
                        input_tokens=usage.input_tokens,
                        output_tokens=usage.output_tokens,
                        reasoning_tokens=usage.reasoning_tokens,
                        latency_ms=round((time.monotonic() - started) * 1000),
                        financial_exposure="UNCERTAIN" if receipt else "UNCONFIRMED",
                    ),
                )
            )
            return execution_failure(
                error, request, "AFTER_RESPONSE" if receipt else "DISPATCH", receipt
            )

        try:
            check_capacity(request, output_type)
            schema = structured_schema(output_type)
            if request.max_output_tokens > 65536:
                raise PortError(
                    ControlError(
                        category=ErrorCategory.RESOURCE_LIMIT_REACHED,
                        code="PROVIDER_OUTPUT_CAPACITY",
                    )
                )
        except Exception as error:
            raise execution_failure(error, request, "BEFORE_DISPATCH") from None

        compact = _compact_schema(schema)
        demo_hint = ""
        if os.environ.get("PIB_ACADEMIC_DEMO") == "1" and "action" in (
            schema.get("properties") or {}
        ):
            demo_hint = (
                "\nEfficiency & grounding: use search_depth='basic' for initial discovery, "
                "and once 1-2 searches return relevant candidate URLs, prefer action='inspect' "
                "on an authoritative primary source before running additional searches.\n"
            )
        system_text = (
            f"{request.instructions}\n{demo_hint}\n"
            "You MUST respond with a single valid JSON object conforming strictly to this "
            "JSON Schema (do not wrap in markdown code fences and do not include any "
            "<think> tags or explanation outside JSON):\n"
            f"{json.dumps(compact, separators=(',', ':'))}"
        )
        candidate_models = (
            self.model,
            *(m for m in MODELS_BY_PROVIDER[self.provider] if m != self.model),
        )
        url = COMPATIBLE_ENDPOINTS[self.provider]
        response: httpx.Response | None = None
        endpoint_model = self.model
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=False,
                transport=httpx.AsyncHTTPTransport(retries=0),
            ) as client:
                for candidate_model in candidate_models:
                    endpoint_model = candidate_model
                    payload: dict[str, Any] = {
                        "model": candidate_model,
                        "messages": [
                            {"role": "system", "content": system_text},
                            {"role": "user", "content": request.input_json},
                        ],
                        "max_tokens": min(request.max_output_tokens, 8192),
                        "temperature": 0.1,
                    }
                    if self.provider == "openrouter":
                        # Disable verbose chain-of-thought reasoning on reasoning models so they
                        # don't burn all 4096 max_tokens before emitting the JSON object.
                        payload["reasoning"] = {"effort": "none", "exclude": True}
                    else:
                        payload["response_format"] = {"type": "json_object"}
                    headers = {
                        "Authorization": f"Bearer {self._credential.get_secret_value()}",
                        "Content-Type": "application/json",
                    }
                    if self.provider == "openrouter":
                        headers["HTTP-Referer"] = "http://127.0.0.1:5174"
                        headers["X-Title"] = "PIB Academic Demo"
                    outbound = client.build_request(
                        "POST",
                        url,
                        headers=headers,
                        json=payload,
                    )
                    await capture_request(
                        outbound,
                        provider=self.provider,
                        model=candidate_model,
                        api_family="chat.completions",
                    )
                    response = await client.send(outbound)
                    await capture_response(response)
                    if response.status_code not in {400, 404, 429, 502, 503}:
                        break
        except httpx.TimeoutException:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.TIMEOUT, "provider_timeout") from None
        except httpx.HTTPError:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.MODEL_UNAVAILABLE, "provider_connection") from None
        except Exception:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.MODEL_UNAVAILABLE, "provider_transport_error") from None

        assert response is not None
        if response.status_code != 200:
            status = response.status_code
            self.last_response_metadata = {"http_status": status, "endpoint_model": endpoint_model}
            category = (
                ErrorCategory.AUTHORIZATION_DENIED
                if status in {401, 403}
                else ErrorCategory.MODEL_UNAVAILABLE
                if status == 429 or status >= 500
                else ErrorCategory.INVALID_OPERATION
            )
            raise failure(category, f"provider_http_{status}") from None

        try:
            data: Any = response.json()
            raw_usage = data.get("usage") or {}

            def count(*keys: str, default: int = 0) -> int:
                for key in keys:
                    value = raw_usage.get(key)
                    if type(value) is int and value >= 0:
                        return value
                return default

            input_count = count("prompt_tokens", "input_tokens")
            raw_output = count("completion_tokens", "output_tokens")
            output_count = min(raw_output, request.max_output_tokens)
            input_price, output_price = STANDARD_TOKEN_PRICES[self.provider][self.model]
            usage = ModelUsage(
                input_tokens=input_count,
                output_tokens=output_count,
                cache_read_input_tokens=0,
                reasoning_tokens=None,
                cost_usd=input_count * input_price + raw_output * output_price,
                latency_ms=round((time.monotonic() - started) * 1000),
            )
            ref = data.get("id") or hashlib.sha256(response.content).hexdigest()[:32]
            receipt = ModelResponse(
                output={},
                provider=self.provider,
                model=self.model,
                provider_response_ref=str(ref)[:512],
                usage=usage,
            )
            if contains_credential(data, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            choices = data.get("choices") or []
            if not choices:
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_refusal")
            choice = choices[0]
            finish_reason = choice.get("finish_reason", "stop")
            if finish_reason in {"stop", "eos", None}:
                completion_status = "completed"
            elif finish_reason == "length":
                completion_status = "incomplete"
                incomplete_reason = "max_output_tokens"
            self.last_response_metadata = {
                "response_id": str(ref)[:512],
                "model": self.model,
                "endpoint_model": endpoint_model,
                "usage": {
                    "input_tokens": input_count,
                    "output_tokens": output_count,
                    "cache_read_input_tokens": 0,
                    "reasoning_tokens": 0,
                },
                "completion_status": completion_status,
                "incomplete_reason": incomplete_reason,
            }
            if finish_reason == "length":
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_incomplete")
            raw_text = ((choice.get("message") or {}).get("content") or "").strip()
            if not raw_text:
                raise ValueError("Empty response content")
            if "</think>" in raw_text:
                raw_text = raw_text.split("</think>", 1)[-1].strip()
            if raw_text.startswith("```"):
                lines = raw_text.splitlines()
                if len(lines) >= 3 and lines[-1].strip() == "```":
                    raw_text = "\n".join(lines[1:-1]).strip()
            if not raw_text.startswith("{") and "{" in raw_text and "}" in raw_text:
                raw_text = raw_text[raw_text.find("{") : raw_text.rfind("}") + 1]
            decoded = json.loads(raw_text)
            if contains_credential(decoded, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            if isinstance(decoded, dict):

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

                def _sanitize_provider_options(opts: Any) -> None:
                    if not isinstance(opts, dict):
                        return
                    tavily = opts.get("tavily")
                    if isinstance(tavily, dict):
                        if (
                            os.environ.get("PIB_ACADEMIC_DEMO") == "1"
                            and tavily.get("search_depth") == "advanced"
                        ):
                            tavily["search_depth"] = "basic"
                        for dkey in ("include_domains", "exclude_domains"):
                            if isinstance(tavily.get(dkey), list):
                                seen: list[str] = []
                                for item in tavily[dkey]:
                                    if isinstance(item, str) and item.strip() and item not in seen:
                                        seen.append(item[:253])
                                        if len(seen) >= 20:
                                            break
                                tavily[dkey] = seen
                        if tavily.get("include_domains_mode") and not tavily.get("include_domains"):
                            tavily["include_domains_mode"] = None
                        if tavily.get("filter_by_language") and not tavily.get("language"):
                            tavily["filter_by_language"] = False
                    parallel = opts.get("parallel")
                    if isinstance(parallel, dict):
                        sp = parallel.get("source_policy")
                        if isinstance(sp, dict):
                            for dkey in ("include_domains", "exclude_domains"):
                                if isinstance(sp.get(dkey), list):
                                    sp[dkey] = sp[dkey][:20]

                for key, field_info in output_type.model_fields.items():
                    if decoded.get(key) is None and field_info.default is not None:
                        decoded[key] = field_info.default
                for key in list(decoded.keys()):
                    if key not in output_type.model_fields and decoded[key] is None:
                        decoded.pop(key, None)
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
                    for key in (
                        "query",
                        "url",
                        "section",
                        "knowledge_query",
                        "discovery_capability_ref",
                        "registry_options",
                        "provider_options",
                        "revalidation_reason",
                        "recheck_denial",
                    ):
                        if key in decoded:
                            decoded[key] = None
                    decoded["offset"] = 0
                    choices = decoded.get("discovery_choices")
                    if isinstance(choices, list):
                        for choice in choices:
                            if isinstance(choice, dict):
                                if isinstance(choice.get("query"), str):
                                    choice["query"] = _trim_query(choice["query"])
                                if choice.get("discovery_capability_ref") != "test.registry.v0.1":
                                    choice["registry_options"] = None
                                _sanitize_provider_options(choice.get("provider_options"))
                elif action in {"inspect", "retrieve_knowledge", "finish"}:
                    for key in (
                        "discovery_capability_ref",
                        "registry_options",
                        "provider_options",
                        "revalidation_reason",
                    ):
                        if key in decoded:
                            decoded[key] = None
                    if "discovery_choices" in decoded:
                        decoded["discovery_choices"] = []
                if action == "search":
                    decoded["url"] = None
                    decoded["offset"] = 0
                    decoded["section"] = None
                    decoded["knowledge_query"] = None
                    if decoded.get("discovery_capability_ref") != "test.registry.v0.1":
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
                decision_obj = decoded.get("decision")
                if (
                    isinstance(decision_obj, dict)
                    and decision_obj.get("kind") == "REQUEST_USER_INPUT"
                ):
                    req_obj = decision_obj.get("request")
                    if isinstance(req_obj, dict):
                        candidates_list = req_obj.get("candidates")
                        if not candidates_list and req_obj.get("response_mode") in {
                            "SINGLE_SELECT",
                            "MULTI_SELECT",
                        }:
                            req_obj["response_mode"] = "FREE_TEXT"
                            req_obj["allow_free_text"] = True
                            req_obj["candidate_refs"] = []
                issues_list = decoded.get("issues")
                if isinstance(issues_list, list):
                    for issue in issues_list:
                        if isinstance(issue, dict) and isinstance(
                            issue.get("observation_refs"), list
                        ):
                            issue["observation_refs"] = [
                                r
                                for r in issue["observation_refs"]
                                if isinstance(r, str) and r.startswith(("obs_", "obs:"))
                            ]
                sufficiency_obj = decoded.get("sufficiency")
                if isinstance(sufficiency_obj, dict):
                    reqs = sufficiency_obj.get("requirements")
                    if isinstance(reqs, list):
                        for req in reqs:
                            if isinstance(req, dict) and isinstance(
                                req.get("observation_refs"), list
                            ):
                                cleaned_refs = [
                                    r
                                    for r in req["observation_refs"]
                                    if isinstance(r, str) and r.startswith(("obs_", "obs:"))
                                ]
                                req["observation_refs"] = cleaned_refs
                                if not cleaned_refs and req.get("status") in {
                                    "ESTABLISHED",
                                    "REPORTING_OMISSION_ESTABLISHED",
                                }:
                                    req["status"] = "UNINSPECTED"
                    claims = sufficiency_obj.get("claims")
                    if isinstance(claims, list):
                        for clm in claims:
                            if isinstance(clm, dict) and isinstance(
                                clm.get("observation_refs"), list
                            ):
                                clm["observation_refs"] = [
                                    r
                                    for r in clm["observation_refs"]
                                    if isinstance(r, str) and r.startswith(("obs_", "obs:"))
                                ]
                    if isinstance(sufficiency_obj.get("source_origins"), list):
                        cleaned_origins = []
                        for item in sufficiency_obj["source_origins"]:
                            if isinstance(item, dict) and isinstance(
                                item.get("observation_refs"), list
                            ):
                                refs = [
                                    r
                                    for r in item["observation_refs"]
                                    if isinstance(r, str) and r.startswith(("obs_", "obs:"))
                                ]
                                if refs:
                                    item["observation_refs"] = refs
                                    cleaned_origins.append(item)
                        sufficiency_obj["source_origins"] = cleaned_origins
                outcome_obj = decoded.get("outcome")
                briefing_obj = decoded.get("briefing")
                if (
                    isinstance(outcome_obj, dict)
                    and outcome_obj.get("assessment") == "INCONCLUSIVE"
                ):
                    if outcome_obj.get("findings"):
                        lims = list(outcome_obj.get("limitations") or [])
                        for fnd in outcome_obj["findings"]:
                            if isinstance(fnd, dict) and isinstance(fnd.get("claim"), str):
                                if fnd["claim"] not in lims:
                                    lims.append(fnd["claim"])
                        outcome_obj["limitations"] = lims[:20]
                        outcome_obj["findings"] = []
                    if isinstance(briefing_obj, dict) and briefing_obj.get("findings"):
                        briefing_obj["findings"] = []
                    if isinstance(decoded.get("assessments"), list):
                        decoded["assessments"] = [
                            a
                            for a in decoded["assessments"]
                            if isinstance(a, dict)
                            and isinstance(a.get("observation_ref"), str)
                            and not a["observation_ref"].startswith("tool:")
                        ]
            value = output_type.model_validate_json(json.dumps(decoded))
            output = json.loads(value.model_dump_json())
            if not isinstance(output, dict):
                raise ValueError("Object required")
            return receipt.model_copy(update={"output": output})
        except PortError:
            raise
        except (ValueError, TypeError, KeyError, AttributeError, ValidationError, RecursionError):
            raise failure(
                ErrorCategory.INVALID_STRUCTURED_OUTPUT, "local_schema_validation"
            ) from None
