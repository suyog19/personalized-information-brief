"""Dapr activity threads and ASGI must share local gates across event loops."""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy, PrivacyDecision
from pib.adapters.model.local_model_lock import LocalModelLock
from pib.identity.models import Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


class Provider:
    def __init__(self):
        self.calls = 0

    async def generate(self, request, output_type):
        self.calls += 1
        await asyncio.sleep(0.04)
        return ModelResponse(
            output={"decision": "PERMIT", "minimized_excerpt": ""},
            provider="unit",
            model="unit",
            usage=ModelUsage(input_tokens=5, output_tokens=5),
        )


def across_activity_loops(operation):
    barrier = Barrier(4)

    def activity(index):
        async def run():
            barrier.wait(timeout=2)
            async with asyncio.timeout(2):
                return await operation(index)

        return asyncio.run(run())

    with ThreadPoolExecutor(max_workers=4) as executor:
        return list(executor.map(activity, range(4)))


def test_provider_budget_serializes_reservations_across_activity_event_loops(tmp_path):
    path = tmp_path / "budget.json"
    path.write_text(
        json.dumps({"approval_ref": "unit-only", "max_calls": 4, "max_usd": 0.60, "calls": []})
    )
    provider = Provider()
    budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)

    async def invoke(index):
        return await budget.generate(
            ModelRequest(
                operation_ref=f"unit-{index}",
                instructions="unit",
                input_json="{}",
                prompt_version="unit",
                output_schema_version="unit",
                max_output_tokens=100,
            ),
            PrivacyDecision,
        )

    assert len(across_activity_loops(invoke)) == 4
    ledger = json.loads(path.read_text())
    assert provider.calls == 4
    assert len(ledger["calls"]) == 4
    assert all(entry["status"] == "COMPLETED" for entry in ledger["calls"])


def test_privacy_cache_deduplicates_across_activity_event_loops():
    provider = Provider()
    policy = LocalKnowledgePrivacy(provider)

    async def invoke(index):
        return await policy.permit_narrative(
            Principal(user_id="unit-owner"), "Prefers plain-language explanations."
        )

    assert across_activity_loops(invoke) == [True] * 4
    assert provider.calls == 1


def test_cancelled_waiter_never_leaves_an_orphan_lock_holder():
    async def exercise():
        gate = LocalModelLock()

        async def wait():
            async with gate:
                pytest.fail("waiter must not acquire before cancellation")

        async with gate:
            waiter = asyncio.create_task(wait())
            await asyncio.sleep(0.04)
            assert not waiter.done()
            waiter.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiter
        async with asyncio.timeout(1), gate:
            pass

    asyncio.run(exercise())
