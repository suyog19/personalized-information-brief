"""Final TEST-only hold preservation probe; leaves its simulated unknown held.

Run after all model/browser journeys on the isolated TEST installation. This
deliberately injected in-process failure makes NO external provider call and
never deletes, settles or retries its retained financial operation.
"""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.adapters.postgres.database import Database
from pib.bootstrap.demo_users import ReviewedDemoUsers, run
from pib.bootstrap.research import load_research_configuration
from pib.core.errors import PortError
from pib.model.models import ModelRequest


async def check():
    class UnknownTransport:
        attempts = 0

        async def generate(self, *args):
            self.attempts += 1
            raise RuntimeError("Synthetic TEST transport failure after local reservation")

    configuration = load_research_configuration(Path("/demo/research.json"))
    transport = UnknownTransport()
    path = Path("/demo/accounting/model-ledger.json")
    budget = LocalAcceptanceBudget(
        transport,
        path,
        configuration.program.input_token_price_usd,
        configuration.program.output_token_price_usd,
        output_capacity_policy=configuration.effective_limits.output_capacity_policy,
    )
    request = ModelRequest(
        operation_ref="synthetic-unknown-hold-" + uuid4().hex,
        instructions="Unpaid synthetic transport failure probe",
        input_json="{}",
        prompt_version="test-only-v1",
        output_schema_version="test-only-v1",
        max_output_tokens=100,
    )
    try:
        await budget.generate(request, PrivacyDecision)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Expected synthetic unknown failure")
    assert transport.attempts == 1
    held = path.read_bytes()
    calls = json.loads(held)["calls"]
    assert calls[-1]["status"] == "AMBIGUOUS_OR_FAILED" and calls[-1]["charged_usd"] > 0
    assert await run("seed", "primary") == 0
    assert await run("reset", "primary") == 0
    assert await run("verify", "primary") == 0
    assert path.read_bytes() == held
    try:
        await budget.generate(
            request.model_copy(update={"operation_ref": "must-stay-blocked"}), PrivacyDecision
        )
    except PortError as error:
        assert error.error.code == "LOCAL_ACCEPTANCE_UNSETTLED"
    else:
        raise AssertionError("Unresolved hold no longer blocks dispatch")
    assert transport.attempts == 1 and path.read_bytes() == held
    service = ReviewedDemoUsers(
        Database(os.environ["PIB_POSTGRES_DSN"]), Path("/demo"), os.environ["PIB_DEV_INSTANCE"]
    )
    assert (await service.operate("user1", "verify"))["status"] == "VERIFIED"
    print(
        json.dumps(
            {
                "unknown_hold_check": "PASS",
                "synthetic_held_usd": calls[-1]["charged_usd"],
                "external_provider_calls": 0,
                "hold_released": False,
            }
        )
    )


if __name__ == "__main__":
    asyncio.run(check())
