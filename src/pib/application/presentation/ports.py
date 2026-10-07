from typing import Protocol

from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationContext,
    PresentationFidelityReview,
    PresentationKey,
    RenderResult,
    ReviewResult,
    StoredPresentation,
)
from pib.core.canonicalization import CanonicalIntent
from pib.identity.models import Principal


class IntentPresentationRendererPort(Protocol):
    @property
    def version(self) -> str: ...

    async def render(
        self,
        canonical_intent: CanonicalIntent,
        context: PresentationContext,
        attribution: PresentationKey,
        *,
        candidate: PresentationCandidate | None = None,
        review: PresentationFidelityReview | None = None,
    ) -> RenderResult: ...


class IntentPresentationFidelityPort(Protocol):
    @property
    def version(self) -> str: ...

    async def review(
        self,
        canonical_intent: CanonicalIntent,
        context: PresentationContext,
        candidate: PresentationCandidate,
    ) -> ReviewResult: ...


class IntentPresentationRepository(Protocol):
    """Owner-scoped derived state. Fenced leases deduplicate background workers."""

    async def get(
        self,
        principal: Principal,
        key: PresentationKey,
    ) -> StoredPresentation | None: ...

    async def request(self, principal: Principal, key: PresentationKey) -> None: ...

    async def claim(self, principal: Principal, key: PresentationKey) -> str | None: ...

    async def put(
        self,
        principal: Principal,
        value: StoredPresentation,
        lease: str,
    ) -> bool: ...
