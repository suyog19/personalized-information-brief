"""Serve existing controlled RES fixtures in the actual UI; TEST only, USD0 external.

Reuses the generic browser surface/authentication and specialized integration
composition. No real identity, model, provider or source acquisition is exercised.
"""

import asyncio
import os
from pathlib import Path

import uvicorn

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from tests.research_local_server import Authentication
from tests.runtime.integrated_research_support import install
from tests.runtime.res_module_support import application
from tests.standard_local_server import Surface


async def main() -> None:
    if os.environ.get("PIB_TEST_DAPR") != "1":
        raise ValueError("Isolated unpaid TEST Dapr configuration required")
    os.environ["PIB_TEST_RES_MODULE_CASE"] = "cricket"
    os.environ["PIB_TEST_PORTFOLIO_CASE"] = "sequential-complement"
    os.environ["PIB_TEST_RES_PLATFORM_POLICY"] = "1"
    if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
        raise ValueError("Browser fixture is one-shot; recurring final-flow mode is excluded")
    app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"])
    await app.database.migrate_all(Path("migrations"))
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    product.workbench.dev_owners = frozenset(authentication.owners.values())
    api = RuntimeAPI(app, authentication, product=product)
    print(
        "CONTROLLED TEST: simulated model/providers/identity/sources; external spend USD0.",
        flush=True,
    )
    config = uvicorn.Config(
        Surface(api),
        host="0.0.0.0",
        port=int(os.environ.get("PIB_TEST_BROWSER_PORT", "18147")),
        access_log=False,
        loop="none",
    )
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
