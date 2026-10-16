"""Authorized world knowledge capability; no vendor or provider objects."""

from typing import Protocol

from pib.core.world import WorldQuery, WorldRevision
from pib.identity.models import Principal


class WorldRepository(Protocol):
    async def continuity_epoch(self, principal: Principal) -> int: ...
    async def continuity_identities(
        self,
        principal: Principal,
        source_runs: tuple[str, ...],
        *,
        include_relationships: bool = False,
    ) -> tuple[str, ...]: ...
    async def find(
        self,
        principal: Principal,
        query: WorldQuery,
        *,
        candidate_limit: int | None = None,
        related_to_refs: tuple[str, ...] = (),
    ) -> tuple[WorldRevision, ...]: ...
    async def validate_context(
        self, principal: Principal, context: tuple[WorldRevision, ...]
    ) -> None: ...
    async def tracking_ref(self, principal: Principal, run_ref: str) -> str: ...
    async def source_runs(self, principal: Principal, run_ref: str) -> tuple[str, ...]: ...
    async def bind(
        self, principal: Principal, run_ref: str, context: tuple[WorldRevision, ...]
    ) -> None: ...
