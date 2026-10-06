from typing import Protocol

from pydantic import Field

from pib.core.types import Contract, Reference, Text


class Principal(Contract):
    """Only authenticated ingress may supply this; never populate from model output."""

    user_id: Text
    tenant_id: Text | None = None


class AuthorizationRequest(Contract):
    principal: Principal
    action: Text
    resource_ref: Reference


class AuthorizationDecision(Contract):
    allowed: bool = Field(strict=True)
    policy_version: Text
    reason_code: Text


class AuthorizationPort(Protocol):
    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision: ...
