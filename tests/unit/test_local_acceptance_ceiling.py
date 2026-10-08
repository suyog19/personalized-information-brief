import asyncio
import json

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.core.errors import PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


def test_reservations_survive_failure_restart_and_do_not_store_content(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps({"approval_ref": "unit-only", "max_calls": 2, "max_usd": 0.10, "calls": []})
    )

    class Provider:
        async def generate(self, request, output_type):
            if request.operation_ref == "failed":
                raise RuntimeError("ambiguous")
            return ModelResponse(
                output={"decision": "DENY", "minimized_excerpt": ""},
                provider="unit",
                model="unit",
                usage=ModelUsage(input_tokens=10, output_tokens=5),
            )

    def request(ref):
        return ModelRequest(
            operation_ref=ref,
            instructions="unit instructions",
            input_json='{"text":"private input"}',
            prompt_version="unit",
            output_schema_version="unit",
            max_output_tokens=100,
        )

    async def exercise():
        first = LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010)
        with pytest.raises(RuntimeError):
            await first.generate(request("failed"), PrivacyDecision)
        restarted = LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010)
        await restarted.generate(request("completed"), PrivacyDecision)
        with pytest.raises(PortError):
            await restarted.generate(request("over-ceiling"), PrivacyDecision)

    asyncio.run(exercise())
    ledger = json.loads(path.read_text())
    assert len(ledger["calls"]) == 2
    assert ledger["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"
    assert ledger["calls"][0]["charged_usd"] > 0
    assert ledger["calls"][1]["charged_usd"] == pytest.approx(0.00007)
    assert "private input" not in path.read_text()


def test_cost_reservation_ceiling_precedes_provider_call(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps({"approval_ref": "unit-only", "max_calls": 12, "max_usd": 0.00001, "calls": []})
    )

    class Provider:
        async def generate(self, request, output_type):
            pytest.fail("must not spend")

    request = ModelRequest(
        operation_ref="unit",
        instructions="unit",
        input_json="{}",
        prompt_version="unit",
        output_schema_version="unit",
        max_output_tokens=100,
    )
    with pytest.raises(PortError):
        asyncio.run(
            LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010).generate(
                request, PrivacyDecision
            )
        )
    assert json.loads(path.read_text())["calls"] == []
