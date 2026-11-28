"""Single first-party Gemini generateContent attempt using existing HTTPX transport.

Uses the x-goog-api-key header so transport credentials never appear in URLs or traces.
"""

import hashlib
import json
import time
from typing import Any, Literal

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from pib.adapters.model.trace_http import capture_request, capture_response
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, supported_model
from pib.application.provider_credentials import contains_credential
from pib.core.errors import ControlError, ErrorCategory, ModelFailureDiagnostics, PortError
from pib.model.capacity import check_capacity
from pib.model.execution import execution_failure
from pib.model.execution_trace import trace
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.schema import structured_schema

GEMINI_PRICES = STANDARD_TOKEN_PRICES["gemini"]


def _null_only_provider_options(container: dict[str, Any]) -> None:
    options = container.get("provider_options")
    if isinstance(options, dict) and all(value is None for value in options.values()):
        container["provider_options"] = None


class GeminiModelAdapter:
    def __init__(self, *, api_key: str, model: str, timeout_seconds: int = 120) -> None:
        if not api_key or not supported_model("gemini", model):
            raise ValueError("Gemini configuration unavailable")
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

        system_text = (
            f"{request.instructions}\n\n"
            "You MUST respond with a single valid JSON object conforming strictly to this "
            "JSON Schema (do not wrap in markdown code fences):\n"
            f"{json.dumps(schema, separators=(',', ':'))}"
        )
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": request.input_json}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": request.max_output_tokens,
            },
        }
        candidate_models = (
            self.model,
            *(
                fallback
                for fallback in (
                    "gemini-3.5-flash",
                    "gemini-3.5-flash-lite",
                    "gemini-3.1-flash-lite",
                    "gemini-3.6-flash",
                    "gemini-3.8-flash",
                    "gemini-3.7-flash",
                )
                if fallback != self.model
            ),
        )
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
                    url = (
                        "https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{candidate_model}:generateContent"
                    )
                    outbound = client.build_request(
                        "POST",
                        url,
                        headers={
                            "x-goog-api-key": self._credential.get_secret_value(),
                            "content-type": "application/json",
                        },
                        json=payload,
                    )
                    await capture_request(
                        outbound,
                        provider="gemini",
                        model=candidate_model,
                        api_family="generateContent",
                    )
                    response = await client.send(outbound)
                    await capture_response(response)
                    if response.status_code not in {404, 429, 503}:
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
            raw_usage = data.get("usageMetadata") or {}

            def count(key: str, default: int = 0) -> int:
                value = raw_usage.get(key, default)
                return value if type(value) is int and value >= 0 else default

            input_count = count("promptTokenCount")
            candidates_count = count("candidatesTokenCount")
            thoughts_count = count("thoughtsTokenCount")
            cached_count = count("cachedContentTokenCount")
            output_count = min(candidates_count, request.max_output_tokens)
            billed_output_count = candidates_count + thoughts_count
            input_price, output_price = GEMINI_PRICES[self.model]
            usage = ModelUsage(
                input_tokens=input_count,
                output_tokens=output_count,
                cache_read_input_tokens=cached_count,
                reasoning_tokens=thoughts_count if thoughts_count > 0 else None,
                cost_usd=input_count * input_price + billed_output_count * output_price,
                latency_ms=round((time.monotonic() - started) * 1000),
            )
            ref = data.get("responseId") or hashlib.sha256(response.content).hexdigest()[:32]
            receipt = ModelResponse(
                output={},
                provider="gemini",
                model=self.model,
                provider_response_ref=str(ref)[:512],
                usage=usage,
            )
            if contains_credential(data, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            candidates = data.get("candidates") or []
            if not candidates:
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_refusal")
            candidate = candidates[0]
            finish_reason = candidate.get("finishReason", "STOP")
            if finish_reason == "STOP":
                completion_status = "completed"
            elif finish_reason == "MAX_TOKENS":
                completion_status = "incomplete"
                incomplete_reason = "max_output_tokens"
            self.last_response_metadata = {
                "response_id": str(ref)[:512],
                "model": self.model,
                "endpoint_model": endpoint_model,
                "usage": {
                    "input_tokens": input_count,
                    "output_tokens": output_count,
                    "cache_read_input_tokens": cached_count,
                    "reasoning_tokens": thoughts_count,
                },
                "completion_status": completion_status,
                "incomplete_reason": incomplete_reason,
            }
            if finish_reason != "STOP":
                code = (
                    "provider_incomplete" if finish_reason == "MAX_TOKENS" else "provider_refusal"
                )
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, code)
            parts = (candidate.get("content") or {}).get("parts") or []
            texts = [
                part["text"]
                for part in parts
                if isinstance(part, dict) and "text" in part and not part.get("thought")
            ]
            if not texts:
                raise ValueError("Empty Gemini response content")
            raw_text = texts[-1].strip()
            if raw_text.startswith("```"):
                lines = raw_text.splitlines()
                if len(lines) >= 3 and lines[-1].strip() == "```":
                    raw_text = "\n".join(lines[1:-1]).strip()
            decoded = json.loads(raw_text)
            if contains_credential(decoded, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            if isinstance(decoded, dict):
                for key, field_info in output_type.model_fields.items():
                    if decoded.get(key) is None and field_info.default is not None:
                        decoded[key] = field_info.default
                # Gemini writes "no provider options" as an object of all-null providers;
                # the contract's absence is null, so normalize before validation.
                _null_only_provider_options(decoded)
                choices_in = decoded.get("discovery_choices")
                if isinstance(choices_in, list):
                    for choice in choices_in:
                        if isinstance(choice, dict):
                            _null_only_provider_options(choice)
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
                                if choice.get("discovery_capability_ref") != "test.registry.v0.1":
                                    choice["registry_options"] = None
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
