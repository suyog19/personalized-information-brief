"""Durable model boundary beneath the existing Agent. No workflow/provider SDK."""

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable

from pydantic import BaseModel, ValidationError

from pib.core.errors import ErrorCategory, ModelFailureDiagnostics, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.model.binding import ModelBinding, model_binding
from pib.model.capacity import OutputCapacityPolicy, check_capacity
from pib.model.execution import execution_failure
from pib.model.execution_trace import (
    Invocation,
    current_invocation,
    flush_trace,
    invocation_context,
    prepare_trace,
    trace,
)
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.prospective import ProspectiveModelTail, prospective_model_scope
from pib.model.reservation import quote_model_request
from pib.model.schema import structured_schema
from pib.model.wire_schema import wire_schema_evidence
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.feasibility import RemainingSequence
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import authority_unavailable, fail, fingerprint, retryable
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
        parent_operation: dict[str, str] | None = None,
        funded_sequence_roles: Callable[[ModelRequest, type[BaseModel]], dict[str, int]]
        | None = None,
        admission_check: Callable[
            [ModelRequest, type[BaseModel]], Awaitable[RemainingSequence | None]
        ]
        | None = None,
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
        self.parent_operation = parent_operation
        self.funded_sequence_roles = funded_sequence_roles
        self.admission_check = admission_check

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
        parent = current_invocation()
        owns_buffer = parent is None or not parent.defer_io
        with invocation_context(
            Invocation(
                principal=self.principal,
                run_id=self.agent_run_id,
                conversation_id=self.conversation_id,
                operation_ref=request.operation_ref,
                prompt_version=request.prompt_version,
                schema_version=request.output_schema_version,
                versions=self.versions.model_dump(mode="json"),
                defer_io=True,
                pending=parent.pending if parent is not None and parent.defer_io else [],
            )
        ):
            if owns_buffer:
                await prepare_trace()
            try:
                result = await self._generate(request, output_type)
                await trace("RETURNED", usage=result.usage.model_dump(mode="json"))
                return result
            except PortError as error:
                await trace(
                    "OPERATION_FAILED",
                    error_code=error.error.code,
                    category=error.error.category.value,
                )
                raise
            except Exception:
                await trace("OPERATION_FAILED", category="UNKNOWN")
                raise
            finally:
                if owns_buffer:
                    await flush_trace()

    async def _generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if self.output_capacity_policy:
            request = self.output_capacity_policy.prepare(request, output_type)
        check_capacity(request, output_type)
        request = ModelRequest.model_validate_json(request.model_dump_json())
        sequence = (
            await self.admission_check(request, output_type)
            if self.admission_check is not None
            else None
        )
        funded_tail = None
        if sequence is not None and self.funded_sequence_roles is not None:
            if self.output_capacity_policy is None:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_FUNDED_UNKNOWN"
                )
            funded_tail = ProspectiveModelTail(
                role_calls=self.funded_sequence_roles(request, output_type),
                policy=self.output_capacity_policy,
                input_price_usd=self.input_token_price_usd,
                output_price_usd=self.output_token_price_usd,
                cost_usd=sequence.tail_cost_usd,
            )
            if funded_tail.calls != sequence.tail_model_calls:
                raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_FUNDED_TAIL_MISMATCH")
        quote = quote_model_request(
            request,
            output_type,
            self.versions.model_provider,
            self.input_token_price_usd,
            self.output_token_price_usd,
        )
        try:
            input_value = json.loads(request.input_json)
        except ValueError:
            raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_INPUT_JSON") from None
        provider_schema = wire_schema_evidence(output_type, self.versions.model_provider)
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
                    **({"provider_schema": provider_schema} if provider_schema else {}),
                }
            ),
            attribution={
                **({"model_parent": self.parent_operation} if self.parent_operation else {}),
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
                **({"provider_schema": provider_schema} if provider_schema else {}),
                "max_output_tokens": request.max_output_tokens,
                **(
                    {
                        "capacity_policy_ref": request.capacity_policy_ref,
                        "capacity_role": request.capacity_role,
                    }
                    if request.capacity_policy_ref
                    else {}
                ),
                "token_reservation": quote.tokens,
                "cost_reservation": quote.cost_usd,
                **({"remaining_sequence": sequence.model_dump(mode="json")} if sequence else {}),
            },
        )
        while True:
            context = current_invocation()
            if context is not None:
                context.fingerprint = operation.request_fingerprint
            try:
                claimed = await self.repository.begin_operation(self.principal, operation)
            except PortError as error:
                self._event("failed", request.operation_ref, 0)
                raise error
            if claimed.status == OperationStatus.SUCCEEDED:
                await trace("REPLAYED", receipt_attempt=claimed.attempt_count)
                try:
                    recorded_response = ModelResponse.model_validate(claimed.result)
                    output_type.model_validate(recorded_response.output)
                except ValidationError:
                    raise fail(
                        ErrorCategory.INVALID_STRUCTURED_OUTPUT, "RECORDED_MODEL_SCHEMA"
                    ) from None
                self._event("replayed", request.operation_ref, claimed.attempt_count)
                return recorded_response
            if claimed.status == OperationStatus.FAILED:
                await trace("RETAINED_FAILURE", receipt_attempt=claimed.attempt_count)
                # Return only the retained error after accounting reconciliation,
                # never the rejected output and never another provider attempt.
                assert claimed.error is not None
                raise PortError(claimed.error)
            self._event("requested", request.operation_ref, claimed.attempt_count)
            if context is not None:
                context.attempt = claimed.attempt_count
                context.response_received = False
            await trace("ATTEMPT_STARTED", reserved_usd=claimed.attribution.get("cost_reservation"))
            started = time.monotonic()
            response = None
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    with (
                        prospective_model_scope(funded_tail),
                        model_binding(
                            ModelBinding(
                                self.versions.model_provider,
                                self.versions.model,
                                self.input_token_price_usd,
                                self.output_token_price_usd,
                            )
                        ),
                    ):
                        response = await self.provider.generate(request, output_type)
                output_type.model_validate(response.output)
            except (TimeoutError, ValidationError) as error:
                if (
                    isinstance(error, TimeoutError)
                    and context is not None
                    and not context.response_received
                ):
                    await trace("NO_RESPONSE_RECEIVED", financial_exposure="UNKNOWN")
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
                if response is not None:
                    control = execution_failure(control, request, "AFTER_RESPONSE", response)
                elif isinstance(error, TimeoutError):
                    # The deadline may interrupt the provider or an inner fence.
                    # Without a receipt, never infer that no dispatch occurred.
                    control = execution_failure(control, request, "DISPATCH")
                await self._failure(claimed, control, round((time.monotonic() - started) * 1000))
                raise control from None
            except PortError as error:
                await self._failure(claimed, error, round((time.monotonic() - started) * 1000))
                if not retryable(error.error):
                    raise
                await trace("RETRY_SCHEDULED")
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
                        **(
                            {"provider_schema": response.schema_evidence.model_dump(mode="json")}
                            if response.schema_evidence
                            else {}
                        ),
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
            await trace(
                "ACCOUNTED",
                settled_accounting_usd=cost,
                provider_usage=response.usage.model_dump(mode="json"),
                financial_outcome="SETTLED",
                status="SUCCEEDED",
            )
            self._event("succeeded", request.operation_ref, claimed.attempt_count)
            return response

    async def _failure(
        self, operation: RuntimeOperationRecord, error: PortError, latency_ms: int
    ) -> None:
        if error.error.diagnostics is None and error.error.model_execution is None:
            diagnostic = ModelFailureDiagnostics(
                operation_fingerprint=hashlib.sha256(operation.operation_ref.encode()).hexdigest(),
                model_fingerprint=hashlib.sha256(self.versions.model.encode()).hexdigest(),
                completion_status="unknown",
                financial_exposure="UNCONFIRMED",
                max_output_tokens=int(str(operation.attribution["max_output_tokens"])),
                latency_ms=latency_ms,
            )
            error = PortError(error.error.model_copy(update={"diagnostics": diagnostic}))
        usage: dict[str, int | float] = {"latency_ms": latency_ms}
        attribution = dict(operation.attribution)
        evidence = error.error.model_execution
        if evidence is not None:
            if evidence.operation_ref != operation.operation_ref:
                raise fail(ErrorCategory.INVALID_OPERATION, "MODEL_RECEIPT_IDENTITY")
            attribution["model_execution_phase"] = evidence.phase
            if evidence.phase == "BEFORE_DISPATCH":
                usage["cost_usd"] = 0.0  # Proven by the guard, not inferred from a missing result.
                attribution["financial_outcome"] = "NOT_DISPATCHED"
            else:
                cost = evidence.cost_usd
                if (
                    cost is None
                    and evidence.input_tokens is not None
                    and evidence.output_tokens is not None
                    and self.input_token_price_usd > 0
                    and self.output_token_price_usd > 0
                ):
                    cost = (
                        evidence.input_tokens * self.input_token_price_usd
                        + evidence.output_tokens * self.output_token_price_usd
                    )
                if cost is not None:
                    usage["cost_usd"] = cost
                    attribution["financial_outcome"] = "RECORDED"
                else:
                    attribution["financial_outcome"] = "UNRESOLVED"
                for key in ("input_tokens", "output_tokens"):
                    value = getattr(evidence, key)
                    if value is not None:
                        usage[key] = value
                if evidence.provider_response_ref is not None:
                    attribution["provider_response_ref"] = evidence.provider_response_ref
        failed = RuntimeOperationRecord.model_validate(
            {
                **operation.model_dump(),
                "status": OperationStatus.DEFERRED
                if (
                    self.versions.capability_versions.get("platform-iam") == "v0.3"
                    and authority_unavailable(error.error)
                    and evidence is not None
                    and evidence.phase == "BEFORE_DISPATCH"
                )
                else OperationStatus.FAILED,
                "error": error.error,
                "error_code": error.error.code,
                "attribution": attribution,
            }
        )
        if failed.status == OperationStatus.DEFERRED:
            # Keep both reservations. No paid dispatch or financial disposition
            # occurred; the exact claim may continue after fresh authorization.
            usage.pop("cost_usd", None)
        await self.repository.finish_operation(self.principal, failed, usage)
        await trace(
            "ACCOUNTED",
            settled_accounting_usd=usage.get("cost_usd"),
            financial_outcome=attribution.get("financial_outcome", "UNKNOWN"),
            status=failed.status.value,
            error_code=error.error.code,
            execution_phase=evidence.phase if evidence else "UNKNOWN",
        )
        if (
            error.error.diagnostics is not None
            or error.error.model_execution is not None
            or error.error.authorization is not None
        ):
            self.telemetry.emit(
                TelemetryEvent(
                    name="model.failure_diagnostics",
                    agent_run_id=self.agent_run_id,
                    trace_ref=self.agent_run_id,
                    attributes={
                        "failure_code": error.error.code,
                        "operation_ref": operation.operation_ref,
                        "diagnostics": error.error.diagnostics.model_dump(mode="json")
                        if error.error.diagnostics
                        else None,
                        "model_execution": error.error.model_execution.model_dump(mode="json")
                        if error.error.model_execution
                        else None,
                        "authorization": error.error.authorization.model_dump(mode="json")
                        if error.error.authorization
                        else None,
                    },
                )
            )
        self._event("failed", operation.operation_ref, operation.attempt_count)
