"""Isolated synthetic TEST store, never a deployment backend."""

from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from pydantic import SecretStr

from pib.application.provider_credentials import (
    CredentialStatus,
    SecretConflict,
    validate_credential,
    validate_provider,
)


class MemorySecretStore:
    def __init__(self) -> None:
        self._values: dict[str, tuple[SecretStr | None, CredentialStatus]] = {}
        self._lock = Lock()

    async def get(self, provider: str) -> SecretStr | None:
        validate_provider(provider)
        with self._lock:
            return self._values.get(provider, (None, CredentialStatus()))[0]

    async def status(self, provider: str) -> CredentialStatus:
        validate_provider(provider)
        with self._lock:
            return self._values.get(provider, (None, CredentialStatus()))[1]

    def _change(self, provider: str, value: SecretStr | None, expected: str) -> CredentialStatus:
        validate_provider(provider)
        if value is not None:
            validate_credential(value.get_secret_value())
        with self._lock:
            if self._values.get(provider, (None, CredentialStatus()))[1].revision != expected:
                raise SecretConflict()
            result = CredentialStatus(value is not None, uuid4().hex, datetime.now(UTC).isoformat())
            self._values[provider] = value, result
            return result

    async def put(
        self, provider: str, credential: SecretStr, *, expected_revision: str
    ) -> CredentialStatus:
        return self._change(provider, credential, expected_revision)

    async def delete(self, provider: str, *, expected_revision: str) -> CredentialStatus:
        return self._change(provider, None, expected_revision)
