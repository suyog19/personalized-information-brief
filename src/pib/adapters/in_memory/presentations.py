import time
from uuid import uuid4

from pib.application.presentation.models import PresentationKey, StoredPresentation
from pib.identity.models import Principal


class InMemoryIntentPresentationRepository:
    """Deterministic plumbing adapter; not durable or semantic quality evidence."""

    def __init__(self) -> None:
        self.values: dict[tuple[str | None, str, str], StoredPresentation] = {}
        self.leases: dict[tuple[str | None, str, str], tuple[str, float]] = {}
        self.requests: dict[tuple[str | None, str, str], PresentationKey] = {}

    async def request(self, principal: Principal, key: PresentationKey) -> None:
        self.requests[self.scope(principal, key)] = key

    def scope(self, principal: Principal, key: PresentationKey) -> tuple[str | None, str, str]:
        return principal.tenant_id, principal.user_id, key.fingerprint

    async def get(
        self,
        principal: Principal,
        key: PresentationKey,
    ) -> StoredPresentation | None:
        return self.values.get(self.scope(principal, key))

    async def claim(self, principal: Principal, key: PresentationKey) -> str | None:
        scope = self.scope(principal, key)
        if scope in self.values or self.leases.get(scope, ("", 0))[1] > time.monotonic():
            return None
        token = uuid4().hex
        self.leases[scope] = token, time.monotonic() + 600
        return token

    async def put(self, principal: Principal, value: StoredPresentation, lease: str) -> bool:
        value = StoredPresentation.model_validate_json(value.model_dump_json())
        scope = self.scope(principal, value.key)
        token, expires = self.leases.get(scope, ("", 0))
        if scope in self.values or token != lease or expires <= time.monotonic():
            return False
        self.values[scope] = value
        self.leases.pop(scope, None)
        return True
