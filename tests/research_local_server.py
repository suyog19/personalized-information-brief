"""Unpaid real HTTP/Dapr/PostgreSQL browser fixture, never live semantic evidence."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import uvicorn

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal
from tests.runtime.integrated_research_support import application, install
from tests.standard_local_server import Surface


class Authentication:
    def __init__(self) -> None:
        suffix = uuid4().hex
        self.owners = {
            token: Principal(user_id="runtime-test:research-browser:" + token + ":" + suffix)
            for token in ("consent-owner", "consent-decline")
        }

    async def authenticate(self, token: str) -> Principal:
        if token not in self.owners:
            raise ValueError("Synthetic browser owner required")
        return self.owners[token]


async def main() -> None:
    mode = os.environ.get("PIB_TEST_RESEARCH_CASE", "supported")
    if mode not in {
        "supported",
        "partial",
        "inconclusive",
        "veto",
        "source-only",
        "brief-supported",
        "brief-partial",
        "brief-inconclusive",
        "brief-reject",
        "brief-failed",
    }:
        raise ValueError("Unknown unpaid research fixture")
    app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], mode)
    await app.database.migrate_all(Path("migrations"))
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    product.workbench.dev_owners = frozenset(authentication.owners.values())
    api = RuntimeAPI(app, authentication, product=product)
    config = uvicorn.Config(
        Surface(api),
        host="0.0.0.0",
        port=int(os.environ.get("PIB_TEST_BROWSER_PORT", "18146")),
        access_log=False,
        loop="none",
    )
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
