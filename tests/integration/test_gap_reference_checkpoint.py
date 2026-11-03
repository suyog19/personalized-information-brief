"""Stable references cross actual PostgreSQL checkpoints without changing paid identities."""

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.core.errors import PortError
from pib.core.evidence_gap_recovery import material_gap_references
from pib.core.research_review import IndependentResearchReview
from pib.runtime.models import RunStatus
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from tests.integration.test_postgres_runtime import DSN, admitted, run, versions
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal
from tests.unit.test_gap_requirement_references import stable_fixture

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


def test_review_identity_checkpoint_and_ambiguous_operation_fence(database, principal, monkeypatch):
    async def exercise():
        execution, fixture_record, _, _, _ = await stable_fixture(monkeypatch, "finish")
        first = await execution.step(fixture_record)
        baseline = first.working_state["gap_recovery_original"]
        review = IndependentResearchReview.model_validate(baseline["review"])
        refs = material_gap_references(review)
        repo, start, snapshot = await admitted(database, principal)
        record = await repo.get(principal, start.agent_run_id)
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={"revision": 1, "status": RunStatus.RUNNING}
                    ),
                    "working_state": first.working_state,
                }
            ),
            0,
        )
        operation = RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref="recovery:decision",
            kind=OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint="immutable-request-fingerprint",
        )
        claimed = await repo.begin_operation(principal, operation)
        restarted = PostgresRuntimeRepository(database, versions())
        restored = await restarted.get(principal, start.agent_run_id)
        retained = IndependentResearchReview.model_validate(
            restored.working_state["gap_recovery_original"]["review"]
        )
        assert material_gap_references(retained) == refs
        assert restored.working_state == first.working_state
        assert (
            await restarted.operation(principal, start.agent_run_id, operation.operation_ref)
            == claimed
        )
        with pytest.raises(PortError):
            await restarted.begin_operation(
                principal, operation.model_copy(update={"request_fingerprint": "rewritten-request"})
            )
        from pib.identity.models import Principal

        with pytest.raises(PortError):
            await restarted.get(Principal(user_id="other-owner"), start.agent_run_id)

    run(exercise())
