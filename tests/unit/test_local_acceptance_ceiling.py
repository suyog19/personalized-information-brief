import asyncio
import json

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.model.execution import execution_failure
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint


def test_failed_response_retains_known_fee_without_settlement_content_or_replay(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "unit",
                "max_calls": 2,
                "max_usd": 1,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    request = ModelRequest(
        operation_ref="private-operation-identifier",
        instructions="private-instructions",
        input_json="private-input",
        prompt_version="unit",
        output_schema_version="unit",
        max_output_tokens=100,
    )

    class Provider:
        calls = 0

        async def generate(self, value, output_type):
            self.calls += 1
            raise execution_failure(
                PortError(
                    ControlError(
                        category=ErrorCategory.INVALID_STRUCTURED_OUTPUT, code="provider_incomplete"
                    )
                ),
                value,
                "AFTER_RESPONSE",
                ModelResponse(
                    output={"rejected": "private-output"},
                    provider="unit",
                    model="unit",
                    provider_response_ref="response:unit",
                    usage=ModelUsage(
                        input_tokens=10,
                        output_tokens=100,
                        cost_usd=0.001,
                        cache_read_input_tokens=3,
                        cache_write_input_tokens=0,
                        provider_effort="unit:high",
                    ),
                ),
            )

    provider = Provider()
    budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)
    with pytest.raises(PortError, match="provider_incomplete"):
        asyncio.run(budget.generate(request, PrivacyDecision))
    ledger = json.loads(path.read_text())
    entry = ledger["calls"][0]
    assert entry["status"] == "AMBIGUOUS_OR_FAILED"
    assert entry["charged_usd"] > 0.001
    assert entry["execution_evidence"]["cost_usd"] == 0.001
    assert entry["execution_evidence"]["input_tokens"] == 10
    assert entry["execution_evidence"]["phase"] == "AFTER_RESPONSE"
    assert entry["execution_evidence"]["cache_read_input_tokens"] == 3
    assert entry["execution_evidence"]["cache_write_input_tokens"] == 0
    assert entry["execution_evidence"]["provider_effort"] == "unit:high"
    assert "private-" not in path.read_text()
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        asyncio.run(budget.generate(request, PrivacyDecision))
    assert provider.calls == 1
    assert json.loads(path.read_text()) == ledger


@pytest.mark.parametrize("status", ["STARTED", "AMBIGUOUS_OR_FAILED", "COMPLETED"])
def test_single_attempt_allowance_blocks_every_dispatch_after_uncertain_usage(tmp_path, status):
    path = tmp_path / "budget.json"
    original = {
        "approval_ref": "unit-only",
        "max_calls": 16,
        "max_usd": 0.75,
        "single_attempt_per_operation": True,
        "calls": [{"status": status, "operation_hash": "old", "charged_usd": 0.1}],
    }
    path.write_text(json.dumps(original))

    class Provider:
        async def generate(self, *args):
            pytest.fail("uncertainty must stop new and repeated operations")

    request = ModelRequest(
        operation_ref="new",
        instructions="unit",
        input_json="{}",
        prompt_version="unit",
        output_schema_version="unit",
        max_output_tokens=100,
    )
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        asyncio.run(
            LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010).generate(
                request, PrivacyDecision
            )
        )
    assert json.loads(path.read_text()) == original


def test_single_attempt_allowance_blocks_duplicate_but_allows_new_settled_operation(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "unit-only",
                "max_calls": 16,
                "max_usd": 0.75,
                "single_attempt_per_operation": True,
                "calls": [
                    {
                        "status": "COMPLETED",
                        "operation_hash": fingerprint("old"),
                        "charged_usd": 0.00007,
                        "input_tokens": 10,
                        "output_tokens": 5,
                    }
                ],
            }
        )
    )

    class Provider:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            return ModelResponse(
                output={"decision": "DENY", "minimized_excerpt": ""},
                provider="unit",
                model="unit",
                usage=ModelUsage(input_tokens=10, output_tokens=5),
            )

    provider = Provider()

    def request(ref):
        return ModelRequest(
            operation_ref=ref,
            instructions="unit",
            input_json="{}",
            prompt_version="unit",
            output_schema_version="unit",
            max_output_tokens=100,
        )

    async def exercise():
        budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)
        with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_RETRY_DENIED"):
            await budget.generate(request("old"), PrivacyDecision)
        await budget.generate(request("new"), PrivacyDecision)

    asyncio.run(exercise())
    assert provider.calls == 1
    assert len(json.loads(path.read_text())["calls"]) == 2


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


@pytest.mark.parametrize("rate", [-1, 0, float("inf"), True, "0.000005"])
def test_fresh_allowance_cannot_lower_or_invalidate_its_tariff_ceiling(tmp_path, rate):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "unit-only",
                "max_calls": 1,
                "max_usd": 2,
                "calls": [],
                "input_token_price_ceiling_usd": rate,
            }
        )
    )

    class Provider:
        async def generate(self, *args):
            pytest.fail("invalid tariff must not dispatch")

    request = ModelRequest(
        operation_ref="fixture",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=100,
    )
    with pytest.raises(PortError, match="TARIFF_INVALID"):
        asyncio.run(
            LocalAcceptanceBudget(Provider(), path, 0.000002, 0.00001).generate(
                request, PrivacyDecision
            )
        )
    assert json.loads(path.read_text())["calls"] == []


def test_fresh_allowance_applies_conservative_ceiling_without_changing_provider_request(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "unit-only",
                "max_calls": 1,
                "max_usd": 2,
                "calls": [],
                "input_token_price_ceiling_usd": 0.000005,
                "output_token_price_ceiling_usd": 0.000020,
            }
        )
    )
    request = ModelRequest(
        operation_ref="fixture",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=100,
    )

    class Provider:
        async def generate(self, received, output_type):
            assert received is request
            return ModelResponse(
                output={"decision": "DENY", "minimized_excerpt": ""},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=100, output_tokens=50),
            )

    asyncio.run(
        LocalAcceptanceBudget(Provider(), path, 0.000002, 0.00001).generate(
            request, PrivacyDecision
        )
    )
    call = json.loads(path.read_text())["calls"][0]
    assert call["charged_usd"] == pytest.approx(0.0015)
    assert call["input_token_price_ceiling_usd"] == 0.000005
