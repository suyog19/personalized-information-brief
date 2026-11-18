"""Actual Dapr Workflow/Runtime + PostgreSQL, with authored semantic transports."""

import asyncio
import os

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from tests.integration.test_gap_correction_publication import GAP, GOAL, GapScript
from tests.integration.test_personalized_correction_sequence import fixture
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1",
    reason="isolated PostgreSQL and real Dapr required",
)


@pytest.mark.parametrize("deny", [False, True])
def test_dapr_personalized_correction_uses_privacy_accounting_and_publication_veto(deny):
    async def exercise():
        app, research, service, owner, launch, _ = await fixture(
            model_factory=GapScript,
            goal=GOAL,
            dapr=True,
            privacy_mode="deny" if deny else "permit",
        )
        try:
            async with asyncio.timeout(120):
                while True:
                    await app.runtime.reconcile()
                    current = await service.repository.get(owner, launch.start.agent_run_id)
                    if current.snapshot.status in {"COMPLETED", "FAILED"}:
                        break
                    await asyncio.sleep(0.2)
            briefs = await PostgresFinalBriefs(app.database).list(
                owner, launch.admission.tracking_ref
            )
            financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
            assert not financial.unresolved_operation_count
            assert not financial.unsettled_operation_count
            if deny:
                assert current.snapshot.status == "FAILED" and not briefs
            else:
                assert current.snapshot.status == "COMPLETED", current.snapshot.error
                assert len(briefs) == 1
                assert GAP in briefs[0].content.unresolved_requirements
                assert financial.exact_settlement_complete
        finally:
            await asyncio.to_thread(app.runtime.stop_worker)

    run(exercise())
