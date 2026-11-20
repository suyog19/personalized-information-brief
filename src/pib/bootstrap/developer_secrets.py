"""Read-only verification before migrations or application startup; never repairs storage."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.provider_administration import PROVIDERS


async def verify() -> dict[str, bool]:
    store = EncryptedFileSecretStore(
        Path("/provider-credentials"), Path("/provider-key/master.key")
    )
    statuses = {provider: await store.status(provider) for provider in PROVIDERS}
    return {"openai_configured": statuses["openai"].configured}


def main(argv: tuple[str, ...] | list[str] = ()) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="Print presence metadata only")
    args = parser.parse_args(argv)
    try:
        summary = asyncio.run(verify())
    except Exception:
        raise SystemExit(
            "SecretStore verification failed. Preserve data and matching key; "
            "no replacement or fallback was attempted."
        ) from None
    print(
        json.dumps(summary) if args.summary else "Encrypted SecretStore and matching key verified."
    )


if __name__ == "__main__":
    main(sys.argv[1:])
