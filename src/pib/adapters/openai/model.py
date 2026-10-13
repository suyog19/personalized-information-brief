import json
import time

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
from pydantic import BaseModel, ValidationError

from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.schema import structured_schema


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
        self._standard_pricing = standard_pricing
        self._disable_cache_writes = disable_cache_writes
        self.last_response_metadata: dict[str, object] = {}
        self._client = AsyncOpenAI(api_key=api_key, max_retries=0, timeout=timeout_seconds)

    async def aclose(self) -> None:
        await self._client.close()

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        started = time.monotonic()
        self.last_response_metadata = {}

        def fail(category: ErrorCategory, code: str) -> PortError:
            return PortError(
                ControlError(category=category, code=code, operation_ref=request.operation_ref)
            )

        try:
            # No SDK parse helper: that helper may rewrite schemas. Submit the
            # exact Pydantic-produced schema and validate locally with the type.
            response = await self._client.responses.create(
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
        except APITimeoutError:
            raise fail(ErrorCategory.TIMEOUT, "provider_timeout") from None
        except APIConnectionError:
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_connection") from None
        except (AuthenticationError, PermissionDeniedError):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "provider_access_denied") from None
        except BadRequestError as error:
            code = (
                "provider_schema_rejected"
                if error.code == "invalid_json_schema"
                else ("provider_invalid_request")
            )
            raise fail(ErrorCategory.INVALID_OPERATION, code) from None
        except APIStatusError as error:
            category = (
                ErrorCategory.MODEL_UNAVAILABLE
                if error.status_code == 429 or error.status_code >= 500
                else ErrorCategory.INVALID_OPERATION
            )
            raise fail(category, f"provider_http_{error.status_code}") from None
        except APIError:
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_api_error") from None

        self.last_response_metadata = {
            "response_id": response.id,
            "model": response.model,
            "service_tier": response.service_tier,
            "usage": response.usage.model_dump(mode="json") if response.usage else None,
        }
        if response.status != "completed":
            raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_incomplete")
        if any(
            item.type == "message" and any(part.type == "refusal" for part in item.content)
            for item in response.output
        ):
            raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_refusal")
        try:
            value = output_type.model_validate_json(response.output_text)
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
            raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "local_schema_validation") from None
        except (ValueError, TypeError):
            raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "local_schema_validation") from None
        return ModelResponse(
            output=output,
            provider="openai",
            model=response.model,
            provider_response_ref=response.id,
            usage=ModelUsage(
                input_tokens=response.usage.input_tokens if response.usage else None,
                output_tokens=response.usage.output_tokens if response.usage else None,
                latency_ms=round((time.monotonic() - started) * 1000),
            ),
        )
