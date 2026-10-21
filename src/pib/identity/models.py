from pydantic import Field

from pib.core.types import Contract, Reference, Text


class Principal(Contract):
    """Only authenticated ingress may supply this; never populate from model output."""

    user_id: Text
    tenant_id: Text | None = None
    # Ephemeral, trusted authentication claims; never serialized into runs or IAM requests.
    roles: tuple[str, ...] = Field(default=(), exclude=True)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Principal):
            return NotImplemented
        return self.user_id == other.user_id and self.tenant_id == other.tenant_id

    def __hash__(self) -> int:
        return hash((self.user_id, self.tenant_id))


class AuthorizationRequest(Contract):
    principal: Principal
    action: Text
    resource_ref: Reference


class AuthorizationDecision(Contract):
    allowed: bool = Field(strict=True)
    policy_version: Text
    reason_code: Text
