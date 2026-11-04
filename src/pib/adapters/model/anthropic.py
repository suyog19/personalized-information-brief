"""Single first-party Messages attempt using the existing HTTP transport dependency.

No SDK retries, tools, cache breakpoints or endpoint overrides. The versioned
wire projection retains full local validation and both schema fingerprints.
Provider acceptance of each exact wire schema remains a separate live evidence gate.
"""

import hashlib
import json
import re
import time
from typing import Any, Literal

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from pib.adapters.model.anthropic_schema import WIRE_SCHEMA_VERSION, AnthropicSchema, digest
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, supported_model
from pib.application.provider_credentials import contains_credential
from pib.core.errors import ControlError, ErrorCategory, ModelFailureDiagnostics, PortError
from pib.model.capacity import check_capacity
from pib.model.execution import execution_failure
from pib.model.execution_trace import trace
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.schema import structured_schema

# Standard global first-party USD/token; cache writes are never requested.
# Source and update/retirement policy: docs/implementation/issue-129-llm-routing.md.
ANTHROPIC_PRICES = STANDARD_TOKEN_PRICES["anthropic"]


class AnthropicModelAdapter:
    def __init__(self, *, api_key: str, model: str, timeout_seconds: int = 120) -> None:
        if not api_key or not supported_model("anthropic", model):
            raise ValueError("Anthropic configuration unavailable")
        self.model = model
        self._credential = SecretStr(api_key)
        self.timeout_seconds = timeout_seconds
        self.effort = "high" if model == "claude-sonnet-5-5" else "medium"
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
            projection = AnthropicSchema(structured_schema(output_type))
            schema = projection.wire
            schema_evidence = {
                "version": WIRE_SCHEMA_VERSION,
                "domain_sha256": digest(projection.domain),
                "wire_sha256": digest(schema),
            }
            if request.max_output_tokens > 128000:
                raise PortError(
                    ControlError(
                        category=ErrorCategory.RESOURCE_LIMIT_REACHED,
                        code="PROVIDER_OUTPUT_CAPACITY",
                    )
                )
        except Exception as error:
            raise execution_failure(error, request, "BEFORE_DISPATCH") from None
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=False,
                transport=httpx.AsyncHTTPTransport(retries=0),
            ) as client:
                payload = {
                    "model": self.model,
                    "system": request.instructions,
                    "messages": [{"role": "user", "content": request.input_json}],
                    "max_tokens": request.max_output_tokens,
                    "output_config": {
                        "effort": self.effort,
                        "format": {"type": "json_schema", "schema": schema},
                    },
                }
                await trace(
                    "REQUEST",
                    artifact=payload,
                    credential=self._credential.get_secret_value(),
                    provider="anthropic",
                    model=self.model,
                    api_family="messages",
                    representation="submitted-json-object",
                )
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self._credential.get_secret_value(),
                        "anthropic-version": "2023-06-01",
                    },
                    json=payload,
                )
        except httpx.TimeoutException:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.TIMEOUT, "provider_timeout") from None
        except httpx.HTTPError:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.MODEL_UNAVAILABLE, "provider_connection") from None
        except Exception:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise failure(ErrorCategory.MODEL_UNAVAILABLE, "provider_transport_error") from None
        await trace(
            "RESPONSE",
            artifact=response.content,
            credential=self._credential.get_secret_value(),
            http_status=response.status_code,
            representation="http-response-body",
        )
        if response.status_code != 200:
            status = response.status_code
            self.last_response_metadata = self.http_failure_metadata(response)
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
            raw = data["usage"]

            def count(key: str, default: int | None = None) -> int:
                value = raw.get(key, default)
                if type(value) is not int or value < 0:
                    raise ValueError("Invalid usage")
                return value

            input_count, output_count = count("input_tokens"), count("output_tokens")
            reads, writes = (
                count("cache_read_input_tokens", 0),
                count("cache_creation_input_tokens", 0),
            )
            input_price, output_price = ANTHROPIC_PRICES[self.model]
            # Unexpected writes have no admitted tariff. Keep the charge uncertain.
            usage = ModelUsage(
                input_tokens=input_count + reads + writes,
                output_tokens=output_count,
                cache_read_input_tokens=reads,
                cache_write_input_tokens=writes,
                provider_effort="anthropic:" + self.effort,
                cost_usd=(input_count + reads * 0.05) * input_price + output_count * output_price
                if not writes
                else None,
                latency_ms=round((time.monotonic() - started) * 1000),
            )
            if data.get("model") != self.model or writes:
                # Numeric usage alone cannot settle a response under a different tariff.
                raise failure(ErrorCategory.VERSION_INCOMPATIBLE, "PROVIDER_TARIFF_CHANGED")
            receipt = ModelResponse(
                output={},
                provider="anthropic",
                model=self.model,
                usage=usage,
                schema_evidence=schema_evidence,
            )
            if contains_credential(data, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            ref = data.get("id")
            if not isinstance(ref, str) or not ref or len(ref) > 512:
                raise ValueError("Invalid response identity")
            receipt = receipt.model_copy(update={"provider_response_ref": ref})
            stop_reason = data.get("stop_reason")
            if stop_reason in {"end_turn", "refusal"}:
                completion_status = "completed"
            elif stop_reason == "max_tokens":
                completion_status = "incomplete"
                incomplete_reason = "max_output_tokens"
            self.last_response_metadata = {
                "response_id": ref,
                "model": self.model,
                "usage": {
                    "input_tokens": usage.input_tokens,
                    "output_tokens": output_count,
                    "cache_read_input_tokens": reads,
                    "cache_creation_input_tokens": writes,
                },
                "completion_status": completion_status,
                "incomplete_reason": incomplete_reason,
            }
            if data.get("stop_reason") != "end_turn":
                code = (
                    "provider_refusal"
                    if data.get("stop_reason") == "refusal"
                    else "provider_incomplete"
                )
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, code)
            content = data["content"]
            # Thinking is provider-specific and is never persisted or exposed.
            texts = [block["text"] for block in content if block["type"] == "text"]
            if len(texts) != 1 or any(
                block["type"] not in {"text", "thinking", "redacted_thinking"} for block in content
            ):
                raise ValueError("Unexpected content")
            wire_value = json.loads(texts[0])
            projection.validate_wire(wire_value)
            decoded = projection.decode(wire_value)
            if contains_credential(decoded, self._credential.get_secret_value()):
                raise failure(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo")
            value = output_type.model_validate_json(json.dumps(decoded), strict=True)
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

    def http_failure_metadata(self, response: httpx.Response) -> dict[str, object]:
        """Retain bounded diagnostic categories, never provider error prose/body.

        A rejected schema must be distinguishable from unavailable account/model
        configuration without replaying an uncertain charged request to obtain logs.
        Classification is diagnostic only: it never settles fees or permits retries.
        """
        metadata: dict[str, object] = {"http_status": response.status_code}
        if len(response.content) > 16384:
            return metadata
        request_id = response.headers.get("request-id", "")
        try:
            body = response.json()
        except (ValueError, RecursionError):
            return metadata
        if contains_credential([body, request_id], self._credential.get_secret_value()):
            return metadata
        if re.fullmatch(r"req_[A-Za-z0-9_]{8,120}", request_id):
            metadata["request_id"] = request_id
        if not isinstance(body, dict) or not isinstance(body.get("error"), dict):
            return metadata
        error = body["error"]
        error_type = error.get("type")
        if isinstance(error_type, str) and error_type in {
            "invalid_request_error",
            "authentication_error",
            "permission_error",
            "not_found_error",
            "rate_limit_error",
            "api_error",
            "overloaded_error",
        }:
            metadata["error_type"] = error_type
        message = error.get("message")
        if isinstance(message, str):
            text = message.casefold()
            for terms, category in (
                (("credit balance", "billing"), "account_billing"),
                (("schema", "compilation", "grammar"), "structured_schema"),
                (("output_config", "effort", "thinking"), "request_configuration"),
                (("model",), "model_availability"),
            ):
                if any(term in text for term in terms):
                    metadata["error_kind"] = category
                    break
        return metadata
