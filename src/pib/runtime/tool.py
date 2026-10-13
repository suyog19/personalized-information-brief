"""One bounded tool attempt on the existing ledger; uncertain dispatch never retries."""

import asyncio
import time
from collections.abc import Awaitable, Callable

from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from pib.tools.ports import ToolGate, ToolProvider


def tool_operation_ref(step_ref: str, action_ref: str) -> str:
    """Stable logical action identity: never a retry number or the query itself."""
    if not step_ref.strip() or not action_ref.strip():
        raise ValueError("logical step and action references required")
    return "tool:" + fingerprint([step_ref, action_ref])


class RuntimeTool:
    def __init__(
        self,
        *,
        provider: ToolProvider,
        repository: RuntimeOperationRepository,
        authorization: AuthorizationPort,
        gate: ToolGate,
        principal: Principal,
        agent_run_id: str,
        versions: VersionEnvelope,
        policy: ToolPolicy,
        telemetry: TelemetryPort,
        revalidate: Callable[[ToolRequest, ToolResponse], Awaitable[None]] | None = None,
    ) -> None:
        self.provider, self.repository = provider, repository
        self.authorization, self.gate = authorization, gate
        self.principal, self.agent_run_id = principal, agent_run_id
        self.versions, self.policy = (
            versions,
            ToolPolicy.model_validate_json(policy.model_dump_json()),
        )
        self.telemetry = telemetry
        self.revalidate = revalidate

    def _event(self, name: str, request: ToolRequest) -> None:
        self.telemetry.emit(
            TelemetryEvent(
                name="tool." + name,
                agent_run_id=self.agent_run_id,
                trace_ref=self.agent_run_id,
                attributes={"operation_ref": request.operation_ref, "tool": request.tool_name},
            )
        )

    async def execute(self, request: ToolRequest) -> ToolResponse:
        request = ToolRequest.model_validate_json(request.model_dump_json())
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=self.principal,
                action="pii.runtime.recover",
                resource_ref=self.agent_run_id,
            )
        )
        if not decision.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "TOOL_RECOVERY_DENIED")
        await self.gate.check()
        operation = RuntimeOperationRecord(
            agent_run_id=self.agent_run_id,
            operation_ref=request.operation_ref,
            kind=OperationKind.TOOL,
            status=OperationStatus.STARTED,
            request_fingerprint=fingerprint(
                {
                    "request": request.model_dump(mode="json"),
                    "principal": self.principal.model_dump(mode="json"),
                    "versions": self.versions.model_dump(mode="json"),
                    "policy": self.policy.model_dump(mode="json"),
                }
            ),
            # Keep arguments out of redundant snapshots and diagnostics.
            attribution={
                "tool": request.tool_name,
                "tool_version": request.tool_version,
                "cost_reservation": self.policy.max_cost_usd,
                "operation_timeout_seconds": self.policy.timeout_seconds,
            },
        )
        self._event("requested", request)
        claimed = await self.repository.begin_operation(self.principal, operation)
        if claimed.status == OperationStatus.SUCCEEDED:
            response = ToolResponse.model_validate(claimed.result)
            if self.revalidate is not None:
                await self.revalidate(request, response)
            self._event("replayed", request)
            return response
        self._event("reserved", request)
        # Revalidate resource authority after reservation, immediately before dispatch.
        # A crash/denial here retains STARTED exposure: recovery cannot assume no dispatch.
        await self.gate.check()
        started = time.monotonic()
        try:
            async with asyncio.timeout(self.policy.timeout_seconds):
                response = await self.provider.execute(request)
            response = ToolResponse.model_validate_json(response.model_dump_json())
        except TimeoutError:
            raise fail(ErrorCategory.TIMEOUT, "TOOL_TIMEOUT", request.operation_ref) from None
        except Exception:
            raise fail(
                ErrorCategory.INVALID_OPERATION, "TOOL_AMBIGUOUS", request.operation_ref
            ) from None
        if response.cost_usd > self.policy.max_cost_usd:
            error = fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED, "TOOL_TARIFF_EXCEEDED", request.operation_ref
            )
            # Known charges must survive a changed tariff. Do not retain content,
            # retry the call, or pretend the old reservation was the actual spend.
            await self.repository.finish_operation(
                self.principal,
                claimed.model_copy(
                    update={
                        "status": OperationStatus.FAILED,
                        "error": error.error,
                        "error_code": error.error.code,
                    }
                ),
                {
                    "cost_usd": response.cost_usd,
                    "latency_ms": round((time.monotonic() - started) * 1000),
                },
            )
            self._event("tariff_exceeded", request)
            raise error
        # Cancellation also leaves STARTED. Never wrap settlement
        # in provider retry handling: a failed commit must not issue a second call.
        if self.revalidate is not None:
            await self.revalidate(request, response)
        succeeded = claimed.model_copy(
            update={"status": OperationStatus.SUCCEEDED, "result": response.model_dump(mode="json")}
        )
        self._event("received", request)
        await self.repository.finish_operation(
            self.principal,
            succeeded,
            {
                "cost_usd": response.cost_usd,
                "latency_ms": round((time.monotonic() - started) * 1000),
            },
        )
        self._event("succeeded", request)
        return response
