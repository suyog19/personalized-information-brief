"""Fresh review binding and atomic World commitment after one scripted omission repair."""

import os

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.research_review import research_revision_allowed
from pib.core.world import WorldProposal, WorldQuery, allocated_world_refs
from tests.integration.test_research_storage import run
from tests.integration.test_world_historical_duplicates import continuation
from tests.unit.test_research_agent import Model
from tests.unit.test_world import update

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize("persistent", [False, True])
def test_omission_repair_requires_fresh_review_and_retains_original_world(persistent):
    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation(version="v0.7")
        missing = completion.proposal.model_copy(
            update={"world_knowledge": WorldProposal(context=before, updates=())}
        )
        wire = {
            "verdict": "REJECT",
            "summary": "Scripted material missing relationship; no semantic quality claim.",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "missing_reconciliation",
                    "summary": "Needed supported reusable relationship omitted.",
                    "observation_refs": [values[7].observation_ref],
                }
            ],
            "continuity_checks": [
                {**c.model_dump(), "judgment": "NO_UPDATE_NEEDED", "proposed_signal_refs": []}
                for c in completion.review.continuity_checks
            ],
            "historical_duplicates": [
                d.model_dump() for d in completion.review.historical_duplicates
            ],
        }

        async def evaluate(proposal, output, suffix):
            return await ResearchReviewer(model=Model(output)).review(
                intent,
                proposal,
                (values[7],),
                operation_ref="review:" + suffix,
                assessed_at=proposal.outcome.evaluated_at,
                world_knowledge_available=True,
                continuity_review=True,
                continuity_review_version="v0.7",
            )

        veto = await evaluate(missing, wire, "first")
        assert research_revision_allowed(veto, revisions=0, remaining_actions=3)
        assert await sessions.completion(values[1], values[5].run_ref) is None
        assert await sessions.world_commit_status(values[1], values[5].run_ref) is None
        assert await repo.find(values[1], WorldQuery(include_history=True)) == before
        signals = [r for r in before if r.update.kind == "SIGNAL"]
        relation = update(
            kind="RELATIONSHIP",
            identity_ref=allocated_world_refs(values[5].run_ref)[0],
            evidence_refs=[values[7].observation_ref],
            understanding="Scripted qualified relationship between exact retained situations.",
            links=[
                {
                    "target_ref": r.update.identity_ref,
                    "target_version": r.revision,
                    "relation": "RELATED",
                    "status": "EVIDENCED",
                    "rationale": "Exact retained endpoint with qualified scope.",
                }
                for r in signals
            ],
        )
        corrected = missing.model_copy(
            update={"world_knowledge": WorldProposal(context=before, updates=(relation,))}
        )
        with pytest.raises(ValueError):
            await sessions.finish(
                values[1],
                values[5].run_ref,
                intent,
                completion.model_copy(
                    update={"proposal": corrected, "review": veto, "disposition": "WITHHELD"}
                ),
            )
        assert await sessions.completion(values[1], values[5].run_ref) is None
        final_wire = wire if persistent else {**wire, "verdict": "ACCEPT", "issues": []}
        reviewed = await evaluate(corrected, final_wire, "corrected")
        assert not research_revision_allowed(reviewed, revisions=1, remaining_actions=3)
        await sessions.finish(
            values[1],
            values[5].run_ref,
            intent,
            completion.model_copy(
                update={
                    "proposal": corrected,
                    "review": reviewed,
                    "disposition": reviewed.publication_disposition,
                }
            ),
        )
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == (
            "WITHHELD" if persistent else "COMMITTED"
        )
        found = await repo.find(
            values[1],
            WorldQuery(kinds=("RELATIONSHIP",), related_to=signals[0].update.identity_ref),
        )
        assert [r.update for r in found] == ([] if persistent else [relation])
        after = await repo.find(values[1], WorldQuery(include_history=True))
        assert all(r in after for r in before)
        assert [r.revision for r in after if r.update.kind in {"SIGNAL", "EVENT"}] == [1, 1, 1]

    run(exercise())
