"""Unpaid knowledge wiring diagnostics; never consent, dispatch or restore certification."""

import asyncio
import json
import os

from pib.adapters.postgres.database import Database
from pib.bootstrap.developer_runtime import UnavailableLocalModel
from pib.bootstrap.local_knowledge_configuration import load_local_knowledge_configuration
from pib.core.errors import PortError


async def readiness() -> dict[str, bool]:
    # Instantiate the configured policy factory without constructing a provider.
    # This verifies wiring only; the model rejects every attempt to dispatch.
    configuration = load_local_knowledge_configuration(
        Database(os.environ["PIB_POSTGRES_DSN"]), UnavailableLocalModel()
    )
    return await configuration.readiness()


def main() -> None:
    try:
        checks = asyncio.run(readiness())
    except (OSError, ValueError, KeyError, PortError):
        raise SystemExit("Knowledge configuration check failed; no provider call made.") from None
    print(json.dumps(checks, sort_keys=True))
    print("Configuration only; user IAM/consent and live execution readiness are separate.")
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
