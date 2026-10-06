from typing import Protocol

from pib.identity.models import AuthorizationDecision, AuthorizationRequest


class AuthorizationPort(Protocol):
    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision: ...
