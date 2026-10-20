"""Durable operation contract consumed beneath semantic capabilities."""

from typing import Protocol

from pib.identity.models import Principal
from pib.runtime.records import RuntimeOperationRecord


class RuntimeOperationRepository(Protocol):
    async def mark_batch_dispatched(
        self,
        principal: Principal,
        run_id: str,
        batch_ref: str,
        operation_refs: tuple[str, ...],
    ) -> None: ...

    async def begin_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
    ) -> RuntimeOperationRecord: ...

    async def finish_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
        usage_delta: dict[str, int | float] | None = None,
    ) -> None: ...
