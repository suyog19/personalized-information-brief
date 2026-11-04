"""Preserve usage, never rejected text, across model policy fences."""

import asyncio
from collections.abc import Awaitable, Callable

from pydantic import BaseModel

from pib.core.errors import ControlError, ErrorCategory, ModelExecutionEvidence, PortError
from pib.model.execution_trace import trace_buffer_position, veto_trace_response
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort


def execution_failure(
    error: BaseException,
    request: ModelRequest,
    phase: str,
    response: ModelResponse | None = None,
) -> PortError:
    if isinstance(error, PortError):
        control = error.error
        if (
            control.model_execution is not None
            and control.model_execution.operation_ref == request.operation_ref
        ):
            return error  # Nested fences must not replace the inner dispatch evidence.
    else:
        control = ControlError(
            category=ErrorCategory.INVALID_OPERATION,
            code="MODEL_EXECUTION_INTERRUPTED",
            operation_ref=request.operation_ref,
        )
    evidence = ModelExecutionEvidence.model_validate(
        {
            "phase": phase,
            "operation_ref": request.operation_ref,
            **(
                {
                    "provider": response.provider,
                    "model": response.model,
                    "provider_response_ref": response.provider_response_ref,
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "cost_usd": response.usage.cost_usd,
                    "cache_read_input_tokens": response.usage.cache_read_input_tokens,
                    "cache_write_input_tokens": response.usage.cache_write_input_tokens,
                    "provider_effort": response.usage.provider_effort,
                }
                if response is not None
                else {}
            ),
        }
    )
    return PortError(
        control.model_copy(
            update={
                "model_execution": evidence,
                "operation_ref": request.operation_ref,
            }
        )
    )


async def guarded_model_call(
    provider: ModelPort,
    request: ModelRequest,
    output_type: type[BaseModel],
    before: Callable[[], Awaitable[None]],
    after: Callable[[ModelResponse], Awaitable[None]],
) -> ModelResponse:
    since = trace_buffer_position()
    try:
        await before()
    except Exception as error:
        raise execution_failure(error, request, "BEFORE_DISPATCH") from None
    try:
        response = await provider.generate(request, output_type)
    except Exception as error:
        raise execution_failure(error, request, "DISPATCH") from None
    try:
        await after(response)
    except (Exception, asyncio.CancelledError) as error:
        veto_trace_response(request.operation_ref, since=since)
        # Cancellation/timeout after a response also must retain its financial receipt.
        raise execution_failure(error, request, "AFTER_RESPONSE", response) from None
    return response
