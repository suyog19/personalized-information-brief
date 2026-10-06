import asyncio
import time

from pydantic import ValidationError

from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.models import ContextRequest, ContextResult
from pib.memory.ports import MemoryPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord


class DurableMemoryGateway:
    def __init__(
        self,
        *,
        provider: MemoryPort,
        repository: RuntimeOperationRepository,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
        principal: Principal,
        agent_run_id: str,
        step_ref: str,
        allowed_refs: tuple[str, ...],
        timeout_seconds: int,
        max_items: int = 20,
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.authorization = authorization
        self.telemetry = telemetry
        self.principal = principal
        self.agent_run_id = agent_run_id
        self.step_ref = step_ref
        self.allowed_refs = allowed_refs
        self.timeout_seconds = timeout_seconds
        self.max_items = max_items
        self.ordinal = 0

    async def lookup(self, principal: Principal, request: ContextRequest) -> ContextResult:
        if principal != self.principal:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONTEXT_PRINCIPAL_MISMATCH")
        refs = request.candidate_refs or self.allowed_refs
        if not set(refs).issubset(self.allowed_refs) or request.max_items > self.max_items:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONTEXT_SCOPE_DENIED")
        for ref in refs or (self.agent_run_id,):
            decision = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action="pii.context.read",
                    resource_ref=ref,
                )
            )
            if not decision.allowed:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, decision.reason_code)
        self.ordinal += 1
        request = ContextRequest.model_validate({**request.model_dump(), "candidate_refs": refs})
        operation_ref = f"{self.agent_run_id}:{self.step_ref}:context:{self.ordinal}"
        operation = RuntimeOperationRecord(
            agent_run_id=self.agent_run_id,
            operation_ref=operation_ref,
            kind=OperationKind.CONTEXT,
            status=OperationStatus.STARTED,
            request_fingerprint=fingerprint(
                {
                    "principal": principal.model_dump(mode="json"),
                    "request": request.model_dump(mode="json"),
                }
            ),
            attribution={"capability": "context-v0.1"},
        )
        claimed = await self.repository.begin_operation(principal, operation)
        started = time.monotonic()
        self.telemetry.emit(
            TelemetryEvent(
                name="capability.requested",
                agent_run_id=self.agent_run_id,
                trace_ref=self.agent_run_id,
                attributes={"operation_ref": operation_ref},
            )
        )
        if claimed.status == OperationStatus.SUCCEEDED:
            result = ContextResult.model_validate(claimed.result)
            name = "capability.replayed"
        else:
            # Read-only retrieval can be repeated only through a fresh operation;
            # STARTED ambiguity does not expose unrecorded data after recovery.
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    result = await self.provider.lookup(principal, request)
                result = ContextResult.model_validate_json(result.model_dump_json())
                if len(result.evidence) > request.max_items or any(
                    item.evidence_ref not in refs for item in result.evidence
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "CONTEXT_RESULT_SCOPE")
            except (TimeoutError, ValidationError, PortError) as error:
                control = (
                    error
                    if isinstance(error, PortError)
                    else fail(
                        ErrorCategory.TIMEOUT
                        if isinstance(error, TimeoutError)
                        else ErrorCategory.INVALID_OPERATION,
                        "CONTEXT_TIMEOUT"
                        if isinstance(error, TimeoutError)
                        else "CONTEXT_RESULT_SCHEMA",
                        operation_ref,
                    )
                )
                await self.repository.finish_operation(
                    principal,
                    RuntimeOperationRecord.model_validate(
                        {
                            **claimed.model_dump(),
                            "status": OperationStatus.FAILED,
                            "error": control.error,
                            "error_code": control.error.code,
                        }
                    ),
                    {"latency_ms": round((time.monotonic() - started) * 1000)},
                )
                self.telemetry.emit(
                    TelemetryEvent(
                        name="capability.failed",
                        agent_run_id=self.agent_run_id,
                        trace_ref=self.agent_run_id,
                        attributes={"operation_ref": operation_ref, "code": control.error.code},
                    )
                )
                raise control from None
            await self.repository.finish_operation(
                principal,
                RuntimeOperationRecord.model_validate(
                    {
                        **claimed.model_dump(),
                        "status": OperationStatus.SUCCEEDED,
                        "result": result.model_dump(mode="json"),
                    }
                ),
                {"latency_ms": round((time.monotonic() - started) * 1000)},
            )
            name = "capability.succeeded"
        self.telemetry.emit(
            TelemetryEvent(
                name=name,
                agent_run_id=self.agent_run_id,
                trace_ref=self.agent_run_id,
                attributes={"operation_ref": operation_ref, "capability": "context-v0.1"},
            )
        )
        return result
