"""USD0 Source Directory A/B serving adapter over existing domain fixtures.

Both arms use the same AI passages, scripted model and independent review.
Only advisory directory input/output differs. No live semantic effectiveness claim.
"""

import asyncio
import os
from pathlib import Path
from unittest.mock import patch

import uvicorn

from pib.agents.research.models import DirectoryResearchDecision, ResearchDecision
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.source_directory import SourceDirectory
from tests.research_local_server import Authentication
from tests.runtime import res_module_support as module
from tests.runtime.integrated_research_support import install
from tests.standard_local_server import Surface

LIMITATION = (
    "Controlled synthetic passages only; no live paper verification or "
    "matched-population comparison."
)


class DirectoryModel(module.ModuleModel):
    async def generate(self, request, output_type):
        # Reuse the identical existing script for substantive actions in both arms.
        response = await super().generate(
            request, ResearchDecision if output_type is DirectoryResearchDecision else output_type
        )
        if output_type is DirectoryResearchDecision:
            response = response.model_copy(
                update={
                    "output": {
                        **response.output,
                        "curated_source_ids": ["ai-arxiv", "ai-pmlr"],
                    }
                }
            )
        return response

    def proposal(self, value, operation_ref):
        output = super().proposal(value, operation_ref)
        output["outcome"]["limitations"] = [LIMITATION]
        output["briefing"]["limitations"] = [LIMITATION]
        return output


async def main() -> None:
    if os.environ.get("PIB_TEST_DAPR") != "1":
        raise ValueError("Isolated unpaid TEST Dapr configuration required")
    arm = os.environ["PIB_TEST_DIRECTORY_ARM"]
    if arm not in {"A", "B"}:
        raise ValueError("A or B required")
    os.environ["PIB_TEST_RES_MODULE_CASE"] = "ai"
    os.environ["PIB_TEST_PORTFOLIO_CASE"] = "sequential-complement"
    os.environ["PIB_TEST_RES_PLATFORM_POLICY"] = "1"
    if os.environ.get("PIB_TEST_RES_FINAL_FLOW") == "1":
        raise ValueError("One-shot comparison only")
    directory = SourceDirectory(
        Path("config/source-directory/curated-sources-v0.1.json"),
        expected_digest="ce2f0399a746bdcbf505e5b23ef10267860b89583c85bf050db8b9a8203e92b6",
        enabled=arm == "B",
    )
    with (
        patch.object(module, "ModuleModel", DirectoryModel),
        patch.object(module.portfolio.base, "fixture_source_directory", lambda _: directory),
    ):
        app, research, program = module.application(os.environ["PIB_TEST_POSTGRES_DSN"])
    await app.database.migrate_all(Path("migrations"))
    await install(app, program)
    authentication = Authentication()
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    product.workbench.dev_owners = frozenset(authentication.owners.values())
    api = RuntimeAPI(app, authentication, product=product)
    print(
        f"CONTROLLED TEST arm {arm}: simulated models/providers/identity; external USD0.",
        flush=True,
    )
    await uvicorn.Server(
        uvicorn.Config(Surface(api), host="0.0.0.0", port=8000, access_log=False, loop="none")
    ).serve()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
