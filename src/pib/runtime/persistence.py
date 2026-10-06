"""Durable operation contract consumed beneath semantic capabilities."""

from typing import Protocol

from pib.identity.models import Principal
from pib.runtime.records import RuntimeOperationRecord


class RuntimeOperationRepository(Protocol):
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
