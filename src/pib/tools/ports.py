from typing import Protocol

from pib.tools.models import ToolRequest, ToolResponse


class ToolProvider(Protocol):
    async def execute(self, request: ToolRequest) -> ToolResponse: ...


class ToolGate(Protocol):
    """Application-owned resource/eligibility fence, independent of Runtime policy."""

    async def check(self) -> None: ...
