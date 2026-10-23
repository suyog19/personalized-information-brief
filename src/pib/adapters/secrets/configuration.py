"""Explicit credential backend selection; encrypted mode never falls back to environment."""

import os
from pathlib import Path

from pydantic import SecretStr

from pib.application.provider_credentials import (
    CredentialStatus,
    SecretStore,
    SecretUnavailable,
    validate_provider,
)


class EnvironmentCredentials:
    async def get(self, provider: str) -> SecretStr | None:
        validate_provider(provider)
        value = os.environ.get(provider.upper() + "_API_KEY")
        return SecretStr(value) if value else None

    async def status(self, provider: str) -> CredentialStatus:
        # Environment deployments are deliberately not ADMIN-manageable.
        raise SecretUnavailable()

    async def put(
        self, provider: str, credential: SecretStr, *, expected_revision: str
    ) -> CredentialStatus:
        raise SecretUnavailable()

    async def delete(self, provider: str, *, expected_revision: str) -> CredentialStatus:
        raise SecretUnavailable()


def configured_secret_store() -> SecretStore:
    backend = os.environ.get("PIB_SECRET_BACKEND", "environment")
    if backend == "environment":
        return EnvironmentCredentials()
    if backend != "encrypted_file":
        raise ValueError("Unsupported credential backend")
    if os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
        raise ValueError("Encrypted-file credentials require explicit DEV deployment")
    from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore

    return EncryptedFileSecretStore(
        Path(os.environ.get("PIB_SECRET_DIRECTORY", "/provider-credentials")),
        Path(os.environ.get("PIB_SECRET_KEY_FILE", "/provider-key/master.key")),
    )


async def credential_configured(provider: str) -> bool:
    """Unpaid readiness projection, never external credential validation.

    Encrypted diagnostics inspect metadata only. Legacy environment deployments
    remain non-ADMIN-manageable, so their presence check stays inside that backend.
    Neither unavailable storage nor invalid backend selection permits fallback.
    """
    try:
        store = configured_secret_store()
        if isinstance(store, EnvironmentCredentials):
            return await store.get(provider) is not None
        return (await store.status(provider)).configured
    except (SecretUnavailable, ValueError):
        return False
