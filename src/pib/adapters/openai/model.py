import hashlib
import json
import time
from math import isfinite
from typing import Any

import httpx
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    PermissionDeniedError,
)
from pydantic import BaseModel, SecretStr, ValidationError

from pib.adapters.model.trace_http import capture_request, capture_response
from pib.adapters.openai.http_failure import http_failure
from pib.application.provider_credentials import contains_credential
from pib.core.errors import ControlError, ErrorCategory, ModelFailureDiagnostics, PortError
from pib.model.binding import current_binding
from pib.model.capacity import check_capacity
from pib.model.execution import execution_failure
from pib.model.execution_trace import trace
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.schema import structured_schema
from pib.model.structured_normalize import normalize_structured_output


class OpenAIModelAdapter:
    """One Responses API attempt. SDK retries are explicitly disabled."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: int = 120,
        standard_pricing: bool = False,
        disable_cache_writes: bool = False,
    ) -> None:
        if not model.strip():
            raise ValueError("PIB_MODEL must be configured")
        if not api_key.strip():
            raise ValueError("OPENAI_API_KEY must be configured")
        self._model = model
        self._credential = SecretStr(api_key)
        self._standard_pricing = standard_pricing
        self._disable_cache_writes = disable_cache_writes
        self.last_response_metadata: dict[str, object] = {}
        self._client = AsyncOpenAI(api_key=api_key, max_retries=0, timeout=timeout_seconds)

        async def observe_request(request: httpx.Request) -> None:
            await capture_request(
                request, provider="openai", model=self._model, api_family="responses"
            )

        # The pinned SDK uses this HTTP client. Hooks observe the actual encoded
        # body without changing SDK defaults, credentials, pooling or retries.
        self._trace_hook_installed = False
        try:
            self._client._client.event_hooks["request"].append(observe_request)
            self._trace_hook_installed = True
        except Exception:
            pass  # Diagnostic installation must not prevent provider construction.

    async def aclose(self) -> None:
        await self._client.close()

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        started = time.monotonic()
        self.last_response_metadata = {}
        check_capacity(request, output_type)

        def fail(category: ErrorCategory, code: str) -> PortError:
            metadata = self.last_response_metadata
            usage = metadata.get("usage")
            usage = usage if isinstance(usage, dict) else {}
            details = usage.get("output_tokens_details") or {}

            def count(value: object) -> int | None:
                return value if type(value) is int and value >= 0 else None

            diagnostics = ModelFailureDiagnostics(
                operation_fingerprint=hashlib.sha256(request.operation_ref.encode()).hexdigest(),
                model_fingerprint=hashlib.sha256(self._model.encode()).hexdigest(),
                response_fingerprint=hashlib.sha256(
                    str(metadata["response_id"]).encode()
                ).hexdigest()
                if metadata.get("response_id")
                else None,
                completion_status=metadata.get("completion_status", "unknown"),
                incomplete_reason=metadata.get("incomplete_reason"),
                input_tokens=count(usage.get("input_tokens")),
                output_tokens=count(usage.get("output_tokens")),
                reasoning_tokens=count(details.get("reasoning_tokens"))
                if isinstance(details, dict)
                else None,
                max_output_tokens=request.max_output_tokens,
                latency_ms=round((time.monotonic() - started) * 1000),
                financial_exposure="UNCERTAIN" if metadata.get("response_id") else "UNCONFIRMED",
                http_failure=metadata.get("http_failure"),
            )
            return PortError(
                ControlError(
                    category=category,
                    code=code,
                    operation_ref=request.operation_ref,
                    diagnostics=diagnostics,
                )
            )

        def rejected_before_generation(error: PortError) -> PortError:
            return execution_failure(
                error,
                request,
                "AFTER_RESPONSE",
                ModelResponse(
                    output={},
                    provider="openai",
                    model=self._model,
                    usage=ModelUsage(input_tokens=0, output_tokens=0, cost_usd=0),
                ),
            )

        try:
            # No SDK parse helper: that helper may rewrite schemas. Submit the
            # exact Pydantic-produced schema and validate locally with the type.
            payload: dict[str, Any] = dict(
                model=self._model,
                instructions=request.instructions,
                input=request.input_json,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": output_type.__name__,
                        "schema": structured_schema(output_type),
                        "strict": True,
                    }
                },
                max_output_tokens=request.max_output_tokens,
                store=False,
                service_tier="default" if self._standard_pricing else "auto",
                # Explicit mode with no breakpoints creates no cache writes.
                # Use extra_body for compatibility with older supported SDKs.
                extra_body={"prompt_cache_options": {"mode": "explicit"}}
                if self._disable_cache_writes
                else None,
            )
            if not self._trace_hook_installed:
                await trace(
                    "REQUEST",
                    provider="openai",
                    model=self._model,
                    capture_status="CAPTURE_FAILED",
                    capture_reason="TRANSPORT_HOOK_UNAVAILABLE",
                )
            raw_response = await self._client.responses.with_raw_response.create(**payload)
            await capture_response(raw_response)
            response = raw_response.parse()
        except APITimeoutError:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise execution_failure(
                fail(ErrorCategory.TIMEOUT, "provider_timeout"), request, "DISPATCH"
            ) from None
        except APIConnectionError:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise execution_failure(
                fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_connection"), request, "DISPATCH"
            ) from None
        except (AuthenticationError, PermissionDeniedError) as error:
            await capture_response(error.response)
            raise rejected_before_generation(
                fail(ErrorCategory.AUTHORIZATION_DENIED, "provider_access_denied")
            ) from None
        except BadRequestError as error:
            await capture_response(error.response)
            code = (
                "provider_schema_rejected"
                if error.code == "invalid_json_schema"
                else ("provider_invalid_request")
            )
            failure = fail(ErrorCategory.INVALID_OPERATION, code)
            if code == "provider_schema_rejected":
                raise rejected_before_generation(failure) from None
            raise failure from None
        except APIStatusError as error:
            await capture_response(error.response)
            diagnostic = http_failure(
                error.status_code,
                error.body,
                error.response.headers,
                self._credential.get_secret_value(),
            )
            self.last_response_metadata = {"http_failure": diagnostic.model_dump(mode="json")}
            category = (
                ErrorCategory.MODEL_UNAVAILABLE
                if error.status_code == 429 or error.status_code >= 500
                else ErrorCategory.INVALID_OPERATION
            )
            failure = fail(category, f"provider_http_{error.status_code}")
            if diagnostic.recovery_condition == "RESTORE_PROVIDER_CAPACITY":
                raise rejected_before_generation(failure) from None
            raise failure from None
        except APIError:
            await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
            raise execution_failure(
                fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_api_error"), request, "DISPATCH"
            ) from None

        self.last_response_metadata = {
            "response_id": response.id,
            "model": response.model,
            "service_tier": response.service_tier,
            "usage": response.usage.model_dump(mode="json") if response.usage else None,
            "completion_status": response.status
            if response.status in {"completed", "incomplete", "failed", "cancelled"}
            else "unknown",
            "incomplete_reason": None,
        }
        try:
            decoded_output = json.loads(response.output_text)
        except (ValueError, TypeError):
            decoded_output = response.output_text
        if contains_credential(
            [self.last_response_metadata, decoded_output], self._credential.get_secret_value()
        ):
            # Withhold output/identifiers before any response fingerprint or validation
            # location can retain a credential. Numeric usage remains financial evidence.
            def safe_count(value: object) -> int | None:
                return value if type(value) is int and value >= 0 else None

            usage = ModelUsage(
                input_tokens=safe_count(response.usage.input_tokens) if response.usage else None,
                output_tokens=safe_count(response.usage.output_tokens) if response.usage else None,
                reasoning_tokens=safe_count(
                    getattr(
                        getattr(response.usage, "output_tokens_details", None),
                        "reasoning_tokens",
                        None,
                    )
                ),
                latency_ms=round((time.monotonic() - started) * 1000),
            )
            self.last_response_metadata = {
                "completion_status": "unknown",
                "usage": {
                    "input_tokens": usage.input_tokens,
                    "output_tokens": usage.output_tokens,
                    "output_tokens_details": {"reasoning_tokens": usage.reasoning_tokens},
                },
            }
            safe_response = ModelResponse(
                output={}, provider="openai", model=self._model, usage=usage
            )
            raise execution_failure(
                fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_credential_echo"),
                request,
                "AFTER_RESPONSE",
                safe_response,
            ) from None
        details = getattr(response, "incomplete_details", None)
        if details is not None:
            reason = getattr(details, "reason", None)
            self.last_response_metadata["incomplete_reason"] = (
                reason if reason in {"max_output_tokens", "content_filter"} else "other"
            )
        input_details = getattr(response.usage, "input_tokens_details", None)
        cache_write_tokens = getattr(input_details, "cache_write_tokens", None)
        usage = ModelUsage(
            input_tokens=response.usage.input_tokens if response.usage else None,
            output_tokens=response.usage.output_tokens if response.usage else None,
            cache_read_input_tokens=getattr(input_details, "cached_tokens", None),
            reasoning_tokens=getattr(
                getattr(response.usage, "output_tokens_details", None), "reasoning_tokens", None
            ),
            latency_ms=round((time.monotonic() - started) * 1000),
        )

        binding = current_binding()
        if (
            self._standard_pricing
            and self._disable_cache_writes
            and response.service_tier == "default"
            and (
                cache_write_tokens is None
                or type(cache_write_tokens) is int
                and cache_write_tokens == 0
            )
            and binding is not None
            and binding.provider == "openai"
            and binding.model == self._model == response.model
            and isfinite(binding.input_price_usd)
            and isfinite(binding.output_price_usd)
            and binding.input_price_usd > 0
            and binding.output_price_usd > 0
            and usage.input_tokens is not None
            and usage.output_tokens is not None
        ):
            # Use the dispatch tariff at undiscounted rates.
            cost = (
                usage.input_tokens * binding.input_price_usd
                + usage.output_tokens * binding.output_price_usd
            )
            if isfinite(cost):
                usage = usage.model_copy(update={"cost_usd": cost})

        def response_failure(code: str) -> PortError:
            error = fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, code)
            if usage.cost_usd is None:
                return execution_failure(error, request, "AFTER_RESPONSE")
            return execution_failure(
                error,
                request,
                "AFTER_RESPONSE",
                ModelResponse(
                    output={},
                    provider="openai",
                    model=response.model,
                    provider_response_ref=response.id,
                    usage=usage,
                ),
            )

        if response.status != "completed":
            raise response_failure("provider_incomplete")
        if any(
            item.type == "message" and any(part.type == "refusal" for part in item.content)
            for item in response.output
        ):
            raise response_failure("provider_refusal")

        try:
            try:
                decoded = json.loads(response.output_text)
            except ValueError:
                decoded = None
            if decoded is None:
                # Keep Pydantic's own json_invalid diagnostics for unparseable text.
                value = output_type.model_validate_json(response.output_text)
            else:
                decoded = normalize_structured_output(decoded, output_type)
                value = output_type.model_validate_json(json.dumps(decoded))
            output = json.loads(value.model_dump_json())
            if not isinstance(output, dict):
                raise ValueError("structured output must be an object")
        except ValidationError as error:
            self.last_response_metadata["validation_errors"] = [
                {
                    "location": list(item["loc"][:-1]) + ["UNEXPECTED_FIELD"]
                    if item["type"] == "extra_forbidden"
                    else list(item["loc"]),
                    "type": item["type"],
                }
                for item in error.errors(include_input=False, include_context=False)
            ]
            raise response_failure("local_schema_validation") from None
        except (ValueError, TypeError):
            raise response_failure("local_schema_validation") from None
        return ModelResponse(
            output=output,
            provider="openai",
            model=response.model,
            provider_response_ref=response.id,
            usage=usage,
        )
