import asyncio
import importlib.util
from pathlib import Path

import pytest

from pib.application.presentation.models import PresentationFidelityReview
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.intent_execution import IntentStartInput
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage

spec = importlib.util.spec_from_file_location(
    "presentation_smoke",
    Path("scripts/run_intent_presentation_smoke.py"),
)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def test_plan_is_three_cases_no_corpus_and_explicitly_bounded():
    assert len(smoke.PLAN["cases"]) == 3
    assert smoke.PLAN["expected_calls"]["total"] == 10
    assert smoke.MAX_CALLS == 24 and smoke.MAX_COST == 2
    assert smoke.PLAN["grader_calls"] == 0


def test_smoke_admission_policy_matches_the_zero_clarification_ceiling():
    orchestrator = smoke.SmokeOrchestrator(None, deployed_versions("test", "test"))
    record = orchestrator.create_record(Principal(user_id="runtime-test:smoke"), smoke.NEW)
    value = IntentStartInput.model_validate(record.start.input)
    assert value.policy.clarification_budget == record.start.limits.max_clarifications == 0


def test_budget_reserves_before_call_and_refuses_excess_without_provider_call(tmp_path):
    class Provider:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            assert ledger["calls"][-1]["status"] == "RESERVED"
            return ModelResponse(
                output={"status": "PASS", "findings": []},
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=5, output_tokens=5),
            )

    ledger = {"calls": []}
    provider = Provider()
    budget = smoke.BudgetedModel(provider, ledger, tmp_path / "ledger.json")
    request = ModelRequest(
        operation_ref="presentation:one",
        instructions="Review",
        input_json="{}",
        prompt_version="v0.1",
        output_schema_version="v0.1",
        max_output_tokens=100,
    )

    async def exercise():
        await budget.generate(request, PresentationFidelityReview)
        ledger["calls"].extend([{"kind": "presentation", "cost_usd": 0}] * 11)
        with pytest.raises(PortError, match="SMOKE_BUDGET"):
            await budget.generate(request, PresentationFidelityReview)
        ledger["calls"] = [{"kind": "formation", "cost_usd": 2}]
        with pytest.raises(PortError, match="SMOKE_BUDGET"):
            await budget.generate(request, PresentationFidelityReview)

    asyncio.run(exercise())
    assert provider.calls == 1
