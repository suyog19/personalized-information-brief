"""Private research derivation storage contract, separate from factual publications."""

from typing import Any, Protocol

from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext
from pib.persistence.research_execution import ResearchLaunch


class PersonalResearchState(Protocol):
    async def bind(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        context: AdvisoryContext,
    ) -> None: ...
    async def check(
        self,
        principal: Principal,
        run_ref: str,
        context: AdvisoryContext,
    ) -> None: ...
    async def restore(
        self,
        principal: Principal,
        working: dict[str, Any],
    ) -> dict[str, Any]: ...
    async def checkpoint(
        self,
        principal: Principal,
        working: dict[str, Any],
    ) -> dict[str, Any]: ...
