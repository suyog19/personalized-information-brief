"""Durable model boundary beneath the existing Agent. No workflow/provider SDK."""

import asyncio
import hashlib
import json
import time

from pydantic import BaseModel, ValidationError

from pib.core.errors import ErrorCategory, ModelFailureDiagnostics, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.model.capacity import OutputCapacityPolicy, check_capacity
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint, retryable
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord


class DurableModelGateway:
    def __init__(
        self,
        *,
        provider: ModelPort,
        repository: RuntimeOperationRepository,
        principal: Principal,
        agent_run_id: str,
        conversation_id: str,
        versions: VersionEnvelope,
        telemetry: TelemetryPort,
        timeout_seconds: int = 120,
        backoff_seconds: float = 0.25,
        input_token_price_usd: float = 0,
        output_token_price_usd: float = 0,
        output_capacity_policy: OutputCapacityPolicy | None = None,
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.principal = principal
        self.agent_run_id = agent_run_id
        self.conversation_id = conversation_id
        self.versions = versions
        self.telemetry = telemetry
        self.timeout_seconds = timeout_seconds
        self.backoff_seconds = backoff_seconds
        self.input_token_price_usd = input_token_price_usd
        self.output_token_price_usd = output_token_price_usd
        self.output_capacity_policy = output_capacity_policy

    def _event(self, name: str, operation_ref: str, attempt: int) -> None:
        self.telemetry.emit(
            TelemetryEvent(
                name="model." + name,
                agent_run_id=self.agent_run_id,
                trace_ref=self.agent_run_id,
                attributes={
                    "operation_ref": operation_ref,
                    "conversation_id": self.conversation_id,
                    "attempt": attempt,
                },
            )
        )

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if self.output_capacity_policy:
            request = self.output_capacity_policy.prepare(request, output_type)
        check_capacity(request, output_type)
        request = ModelRequest.model_validate_json(request.model_dump_json())
        try:
            input_value = json.loads(request.input_json)
        except ValueError:
            raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_INPUT_JSON") from None
        operation = RuntimeOperationRecord(
            agent_run_id=self.agent_run_id,
            operation_ref=request.operation_ref,
            kind=OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint=fingerprint(
                {
                    "request": {**request.model_dump(mode="json"), "input_json": input_value},
                    "versions": self.versions.model_dump(mode="json"),
                    "principal": self.principal.model_dump(mode="json"),
                    "conversation_id": self.conversation_id,
                    "output_schema": structured_schema(output_type),
                }
            ),
            attribution={
                **({"specialization": request.specialization} if request.specialization else {}),
                **(
                    {"actor_specialization_context": list(request.actor_specialization_context)}
                    if request.actor_specialization_context
                    else {}
                ),
                "provider": self.versions.model_provider,
                "model": self.versions.model,
                "prompt_version": request.prompt_version,
                "schema_version": request.output_schema_version,
                "max_output_tokens": request.max_output_tokens,
                **(
                    {
                        "capacity_policy_ref": request.capacity_policy_ref,
                        "capacity_role": request.capacity_role,
                    }
                    if request.capacity_policy_ref
                    else {}
                ),
                "token_reservation": (
                    len(request.instructions.encode("utf-8"))
                    + len(request.input_json.encode("utf-8"))
                    + len(json.dumps(structured_schema(output_type)).encode("utf-8"))
                    + 1024
                    + request.max_output_tokens
                ),
                "cost_reservation": (
                    (
                        len(request.instructions.encode("utf-8"))
                        + len(request.input_json.encode("utf-8"))
                        + len(json.dumps(structured_schema(output_type)).encode("utf-8"))
                        + 1024
                    )
                    * self.input_token_price_usd
                    + request.max_output_tokens * self.output_token_price_usd
                ),
            },
        )
        while True:
            try:
                claimed = await self.repository.begin_operation(self.principal, operation)
            except PortError as error:
                self._event("failed", request.operation_ref, 0)
                raise error
            if claimed.status == OperationStatus.SUCCEEDED:
                try:
                    response = ModelResponse.model_validate(claimed.result)
                    output_type.model_validate(response.output)
                except ValidationError:
                    raise fail(
                        ErrorCategory.INVALID_STRUCTURED_OUTPUT, "RECORDED_MODEL_SCHEMA"
                    ) from None
                self._event("replayed", request.operation_ref, claimed.attempt_count)
                return response
            self._event("requested", request.operation_ref, claimed.attempt_count)
            started = time.monotonic()
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    response = await self.provider.generate(request, output_type)
                output_type.model_validate(response.output)
            except (TimeoutError, ValidationError) as error:
                category = (
                    ErrorCategory.TIMEOUT
                    if isinstance(error, TimeoutError)
                    else ErrorCategory.INVALID_STRUCTURED_OUTPUT
                )
                control = fail(
                    category,
                    "MODEL_TIMEOUT" if isinstance(error, TimeoutError) else "MODEL_OUTPUT_SCHEMA",
                    request.operation_ref,
                )
                await self._failure(claimed, control, round((time.monotonic() - started) * 1000))
                raise control from None
            except PortError as error:
                await self._failure(claimed, error, round((time.monotonic() - started) * 1000))
                if not retryable(error.error):
                    raise
                self._event("retried", request.operation_ref, claimed.attempt_count)
                await asyncio.sleep(min(self.backoff_seconds * 2 ** (claimed.attempt_count - 1), 5))
                continue
            reservation = claimed.attribution["token_reservation"]
            assert isinstance(reservation, int)
            input_tokens = response.usage.input_tokens
            if input_tokens is None:
                input_tokens = reservation - request.max_output_tokens
            output_tokens = response.usage.output_tokens
            if output_tokens is None:
                output_tokens = request.max_output_tokens
            succeeded = RuntimeOperationRecord.model_validate(
                {
                    **claimed.model_dump(),
                    "status": OperationStatus.SUCCEEDED,
                    "result": response.model_dump(mode="json"),
                    "attribution": {
                        **claimed.attribution,
                        "provider": response.provider,
                        "model": response.model,
                        "provider_response_ref": response.provider_response_ref,
                        "usage_estimated": response.usage.input_tokens is None
                        or response.usage.output_tokens is None,
                    },
                }
            )
            cost = response.usage.cost_usd
            if cost is None:
                cost = (
                    input_tokens * self.input_token_price_usd
                    + output_tokens * self.output_token_price_usd
                )
            # A persistence failure must never restart the provider attempt. Leave
            # STARTED ambiguous for operator/provider reconciliation instead.
            await self.repository.finish_operation(
                self.principal,
                succeeded,
                {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "cost_usd": cost,
                    "latency_ms": response.usage.latency_ms
                    or round((time.monotonic() - started) * 1000),
                },
            )
            self._event("succeeded", request.operation_ref, claimed.attempt_count)
            return response

    async def _failure(
        self, operation: RuntimeOperationRecord, error: PortError, latency_ms: int
    ) -> None:
        if error.error.diagnostics is None:
            diagnostic = ModelFailureDiagnostics(
                operation_fingerprint=hashlib.sha256(operation.operation_ref.encode()).hexdigest(),
                model_fingerprint=hashlib.sha256(self.versions.model.encode()).hexdigest(),
                completion_status="unknown",
                financial_exposure="UNCONFIRMED",
                max_output_tokens=int(str(operation.attribution["max_output_tokens"])),
                latency_ms=latency_ms,
            )
            error = PortError(error.error.model_copy(update={"diagnostics": diagnostic}))
        failed = RuntimeOperationRecord.model_validate(
            {
                **operation.model_dump(),
                "status": OperationStatus.FAILED,
                "error": error.error,
                "error_code": error.error.code,
            }
        )
        await self.repository.finish_operation(self.principal, failed, {"latency_ms": latency_ms})
        if error.error.diagnostics is not None:
            self.telemetry.emit(
                TelemetryEvent(
                    name="model.failure_diagnostics",
                    agent_run_id=self.agent_run_id,
                    trace_ref=self.agent_run_id,
                    attributes={
                        "failure_code": error.error.code,
                        "diagnostics": error.error.diagnostics.model_dump(mode="json"),
                    },
                )
            )
        self._event("failed", operation.operation_ref, operation.attempt_count)
