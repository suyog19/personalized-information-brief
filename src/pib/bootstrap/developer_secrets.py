"""Read-only verification before migrations or application startup; never repairs storage."""

import asyncio
from pathlib import Path

from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.provider_administration import PROVIDERS


async def verify() -> None:
    store = EncryptedFileSecretStore(
        Path("/provider-credentials"), Path("/provider-key/master.key")
    )
    for provider in PROVIDERS:
        await store.status(provider)


def main() -> None:
    try:
        asyncio.run(verify())
    except Exception:
        raise SystemExit(
            "SecretStore verification failed. Preserve data and matching key; "
            "no replacement or fallback was attempted."
        ) from None
    print("Encrypted SecretStore and matching key verified.")


if __name__ == "__main__":
    main()
