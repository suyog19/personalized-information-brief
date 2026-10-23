"""Provider credential v0.1 contracts. Only execution can read saved values."""

from dataclasses import dataclass
from typing import Protocol
from uuid import uuid4

from pydantic import Field, SecretStr, field_validator

from pib.application.models import ProductError
from pib.application.provider_administration import PROVIDERS, is_admin
from pib.core.types import Contract
from pib.identity.models import Principal


class SecretUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("Credential storage unavailable")


class SecretConflict(Exception):
    def __init__(self) -> None:
        super().__init__("Credential revision changed")


def validate_provider(provider: str) -> None:
    if provider not in PROVIDERS:
        raise ProductError("INVALID_REQUEST")


def validate_credential(value: str) -> str:
    # Header-safe opaque provider token; no provider-specific prefixes or validity calls.
    if not 1 <= len(value) <= 4096 or any(not 33 <= ord(c) <= 126 for c in value):
        raise ValueError("Invalid credential")
    return value


def contains_credential(value: object, credential: str) -> bool:
    """Inspect decoded leaves, so JSON quoting never defeats the exposure fence."""
    if isinstance(value, str):
        return credential in value
    if isinstance(value, dict):
        return any(
            contains_credential(key, credential) or contains_credential(item, credential)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(contains_credential(item, credential) for item in value)
    return False


@dataclass(frozen=True)
class CredentialStatus:
    configured: bool = False
    revision: str = "0"
    changed_at: str | None = None

    def projection(self, provider: str) -> dict[str, object]:
        return {
            "provider": provider,
            "status": "configured" if self.configured else "not_configured",
            "revision": self.revision,
            "changed_at": self.changed_at,
        }


class SecretStore(Protocol):
    async def get(self, provider: str) -> SecretStr | None: ...
    async def status(self, provider: str) -> CredentialStatus: ...
    async def put(
        self, provider: str, credential: SecretStr, *, expected_revision: str
    ) -> CredentialStatus: ...
    async def delete(self, provider: str, *, expected_revision: str) -> CredentialStatus: ...


class CredentialMutation(Contract):
    expected_revision: str = Field(pattern=r"^(0|[a-f0-9]{32})$", max_length=32)


class CredentialUpdate(CredentialMutation):
    credential: SecretStr = Field(repr=False)

    @field_validator("credential")
    @classmethod
    def valid_credential(cls, value: SecretStr) -> SecretStr:
        validate_credential(value.get_secret_value())
        return value


class CredentialAudit(Protocol):
    async def record(
        self,
        operation_id: str,
        provider: str,
        actor: str,
        action: str,
        phase: str,
        revision: str,
    ) -> None: ...


class ProviderCredentials:
    def __init__(self, store: SecretStore, audit: CredentialAudit) -> None:
        self.store, self.audit = store, audit

    @staticmethod
    def authorize(principal: Principal, provider: str) -> None:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        validate_provider(provider)

    async def status(self, principal: Principal, provider: str) -> dict[str, object]:
        self.authorize(principal, provider)
        try:
            return (await self.store.status(provider)).projection(provider)
        except SecretUnavailable:
            return {"provider": provider, "status": "unavailable"}

    async def mutate(
        self,
        principal: Principal,
        provider: str,
        value: CredentialMutation,
    ) -> dict[str, object]:
        self.authorize(principal, provider)
        operation_id = uuid4().hex
        action = "put" if isinstance(value, CredentialUpdate) else "delete"
        # Commit a metadata-only intent before crossing the separate file boundary.
        # Unknown/pending intents survive cancellation, process death and ambiguous commits.
        try:
            await self.audit.record(
                operation_id,
                provider,
                principal.user_id,
                action,
                "requested",
                value.expected_revision,
            )
            if isinstance(value, CredentialUpdate):
                result = await self.store.put(
                    provider, value.credential, expected_revision=value.expected_revision
                )
            else:
                result = await self.store.delete(
                    provider, expected_revision=value.expected_revision
                )
            await self.audit.record(
                operation_id, provider, principal.user_id, action, "completed", result.revision
            )
        except SecretConflict:
            raise ProductError("CONFLICT") from None
        except Exception:
            # Do not roll back: replacement may already be durable. Never expose errors.
            raise ProductError("CREDENTIAL_CHANGE_UNCONFIRMED") from None
        return result.projection(provider)
