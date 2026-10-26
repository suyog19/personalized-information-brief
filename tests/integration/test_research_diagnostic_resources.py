"""Retained incident's admission arithmetic over disposable PostgreSQL; no providers."""

from pathlib import Path

import pytest

from pib.core.errors import PortError
from pib.runtime.models import ResourceLimits, RunStatus
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from tests.integration.test_postgres_runtime import DSN, admitted, run
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.mark.parametrize("diagnostic", [False, True])
def test_october24_review_admission_and_replay(database, principal, diagnostic):
    async def exercise():
        limits = ResourceLimits.model_validate_json(
            Path("config/research-e2e-diagnostic-v0.1.limits.json").read_text(encoding="utf-8")
        )
        if not diagnostic:
            limits = limits.model_copy(
                update={"max_total_tokens": 100000, "max_output_tokens": 4000}
            )
        repo, start, snapshot = await admitted(database, principal, limits)
        record = await repo.get(principal, start.agent_run_id)
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={
                            "status": RunStatus.RUNNING,
                            "revision": 1,
                            "usage": snapshot.usage.model_copy(
                                update={
                                    "model_calls": 4,
                                    "tool_calls": 3,
                                    "input_tokens": 38259,
                                    "output_tokens": 2422,
                                    "cost_usd": 0.107738,
                                }
                            ),
                        }
                    )
                }
            ),
            0,
        )
        output = min(5000, limits.max_output_tokens)
        review = RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref="diagnostic:independent-review",
            kind=OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint="synthetic-retained-size-not-historical-content",
            attribution={
                "max_output_tokens": output,
                "token_reservation": 57933 + output,
                "cost_reservation": 57933 * 0.000002 + output * 0.000010,
            },
        )
        if not diagnostic:
            with pytest.raises(PortError, match="TOKEN_LIMIT"):
                await repo.begin_operation(principal, review)
            assert await repo.operation(principal, start.agent_run_id, review.operation_ref) is None
            return
        claimed = await repo.begin_operation(principal, review)
        assert claimed.attempt_count == 1
        usage = {"input_tokens": 12000, "output_tokens": 1000, "cost_usd": 0.034}
        await repo.finish_operation(
            principal,
            claimed.model_copy(update={"status": OperationStatus.SUCCEEDED, "usage": usage}),
            usage,
        )
        replay = await repo.begin_operation(principal, review)
        assert replay.status == OperationStatus.SUCCEEDED and replay.attempt_count == 1
        current = await repo.get(principal, start.agent_run_id)
        assert current.snapshot.usage.model_calls == 5
        assert current.snapshot.usage.reserved_tokens == 0
        assert current.snapshot.usage.cost_usd == pytest.approx(0.141738)
        # The relaxed profile still refuses cost reservations beyond the same $2 ceiling.
        expensive = review.model_copy(
            update={
                "operation_ref": "diagnostic:over-budget",
                "attribution": {**review.attribution, "cost_reservation": 2.0},
            }
        )
        with pytest.raises(PortError, match="COST_LIMIT"):
            await repo.begin_operation(principal, expensive)

    run(exercise())
