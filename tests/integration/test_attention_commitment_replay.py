"""PostgreSQL/Runtime receipt and publication checks for a pinned reconsideration."""

import os

import pytest

from tests.integration.test_attention import (
    FixtureModel,
    evaluate,
    next_investigation,
    prepared,
    publish,
)
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


def test_pinned_reconsideration_replays_and_fulfils_only_after_publication():
    async def exercise():
        first = await prepared()
        owner, original = first[0][1], first[7]
        optional = original.model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        await evaluate(first, FixtureModel("DEFER", "SILENT"), "previous", optional)

        second = await next_investigation(first)
        values, _, launch, _, _, repository, service, need, gateway, _ = second
        expires_at = await repository.deadline(owner, values[5].run_ref)

        async def reconsider():
            return await service.evaluate(
                owner,
                (need,),
                model=gateway,
                operation_key="reconsider",
                runtime_run_ref=launch.start.agent_run_id,
                expires_at=expires_at,
                commitment_authority=True,
            )

        decision = await reconsider()
        (resolution,) = decision.proposal.commitments
        assert resolution.action == "RECONSIDER" and resolution.replacement_candidate_ref
        assert gateway.provider.calls[0].output_schema_version == (
            "attention-v0.1-commitment-authority-v0.1"
        )
        assert (await reconsider()).model_dump_json() == decision.model_dump_json()
        assert len(gateway.provider.calls) == 2
        tracking_refs = (need.tracking_ref,)
        exposure, outstanding, _ = await repository.history(owner, tracking_refs)
        continued = next(c for c in outstanding if c.commitment_ref == resolution.commitment_ref)
        assert not exposure and continued.state == "OPEN" and continued.publication_ref is None

        await publish(second, decision)
        exposure, outstanding, _ = await repository.history(owner, tracking_refs)
        assert len(exposure) == 1 and not outstanding

    run(exercise())
