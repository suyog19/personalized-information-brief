"""Real PostgreSQL reservation/diagnostic persistence; provider fixtures only."""

import json

import httpx
import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.core.errors import PortError
from pib.core.research_review import ResearchReviewResponse
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResourceLimits, RunStatus
from tests.integration.test_openai_adapter import make_adapter, request, response_body
from tests.integration.test_postgres_runtime import (
    DSN,
    admitted,
    run,
    versions,
)
from tests.integration.test_postgres_runtime import (
    database as database,
)
from tests.integration.test_postgres_runtime import (
    principal as principal,
)

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


async def prepared(database, principal, provider):
    policy = OutputCapacityPolicy()
    repository, start, snapshot = await admitted(
        database,
        principal,
        ResourceLimits(
            max_output_tokens=1600,
            max_model_calls=2,
            output_capacity_policy=policy,
        ),
    )
    record = await repository.get(principal, start.agent_run_id)
    await repository.checkpoint(
        record.model_copy(
            update={
                "snapshot": snapshot.model_copy(update={"status": RunStatus.RUNNING, "revision": 1})
            }
        ),
        0,
    )
    return (
        repository,
        start,
        DurableModelGateway(
            provider=provider,
            repository=repository,
            principal=principal,
            agent_run_id=start.agent_run_id,
            conversation_id="conversation:capacity",
            versions=versions(),
            telemetry=PostgresTelemetry(database.dsn),
            input_token_price_usd=0.000002,
            output_token_price_usd=0.000010,
            output_capacity_policy=policy,
        ),
    )


def test_postgres_reviewer_capacity_reservation_replay_and_changed_policy(database, principal):
    class Provider:
        calls = 0

        async def generate(self, req, output_type):
            self.calls += 1
            assert req.max_output_tokens == 6144
            return ModelResponse(
                output={"verdict": "ACCEPT", "summary": "Scoped fixture review."},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=20, output_tokens=2000),
            )

    async def exercise():
        provider = Provider()
        repo, start, gateway = await prepared(database, principal, provider)
        first = await gateway.generate(request(), ResearchReviewResponse)
        assert await gateway.generate(request(), ResearchReviewResponse) == first
        stored = await repo.operation(principal, start.agent_run_id, request().operation_ref)
        assert stored.attribution["max_output_tokens"] == 6144
        assert stored.usage["output_tokens"] == 2000
        assert provider.calls == 1
        changed = gateway.output_capacity_policy.model_dump(mode="json")
        changed["evaluation"]["max_output_tokens"] = 8192
        gateway.output_capacity_policy = OutputCapacityPolicy.model_validate(changed)
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await gateway.generate(request(), ResearchReviewResponse)
        with pytest.raises(PortError, match="CAPACITY_POLICY_CHANGED"):
            await gateway.generate(
                request().model_copy(update={"operation_ref": "other"}), ResearchReviewResponse
            )
        assert provider.calls == 1

    run(exercise())


def test_postgres_failure_receipt_persists_without_settling_or_replaying(
    monkeypatch, tmp_path, database, principal
):
    body = response_body("protected output must not be stored", status="incomplete")
    body["incomplete_details"] = {"reason": "max_output_tokens"}
    adapter, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=body))
    ledger = tmp_path / "ledger.json"
    ledger.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_usd": 1,
                "max_calls": 2,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    budget = LocalAcceptanceBudget(adapter, ledger, 0.000002, 0.000010)

    async def exercise():
        repo, start, gateway = await prepared(database, principal, budget)
        with pytest.raises(PortError, match="provider_incomplete"):
            await gateway.generate(request(), ResearchReviewResponse)
        stored = await repo.operation(principal, start.agent_run_id, request().operation_ref)
        assert stored.error.diagnostics.completion_status == "incomplete"
        assert stored.error.diagnostics.input_tokens == 2
        assert stored.error.diagnostics.max_output_tokens == 6144
        assert stored.result is None
        assert "protected output" not in stored.model_dump_json()
        with pytest.raises(PortError):
            await gateway.generate(request(), ResearchReviewResponse)
        assert len(calls) == 1
        assert json.loads(ledger.read_text())["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"
        await adapter.aclose()

    run(exercise())
