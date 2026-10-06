from typing import Protocol

from pib.identity.models import Principal
from pib.memory.models import ContextRequest, ContextResult


class MemoryPort(Protocol):
    """Must authorize before reading and return only the bounded allowed subset."""

    async def lookup(self, principal: Principal, request: ContextRequest) -> ContextResult: ...
