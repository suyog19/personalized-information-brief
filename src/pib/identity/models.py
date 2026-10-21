from pydantic import Field

from pib.core.types import Contract, Reference, Text


class Principal(Contract):
    """Only authenticated ingress may supply this; never populate from model output."""

    user_id: Text
    tenant_id: Text | None = None
    # Ephemeral, trusted authentication claims; never serialized into runs or IAM requests.
    roles: tuple[str, ...] = Field(default=(), exclude=True)


class AuthorizationRequest(Contract):
    principal: Principal
    action: Text
    resource_ref: Reference


class AuthorizationDecision(Contract):
    allowed: bool = Field(strict=True)
    policy_version: Text
    reason_code: Text
