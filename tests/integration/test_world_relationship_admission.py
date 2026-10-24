"""Focused relationship readiness on real PostgreSQL; semantic judgments are scripted."""

import os

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.application.world import WorldKnowledge
from pib.core.errors import PortError
from pib.core.world import WorldProposal, WorldQuery, allocated_world_refs
from tests.integration.test_research_storage import run
from tests.integration.test_world_continuity_context import pin
from tests.integration.test_world_historical_duplicates import continuation
from tests.integration.test_world_knowledge import prepared
from tests.unit.test_research_agent import Model
from tests.unit.test_world import Policy, Rights, update

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


async def evaluate(intent, proposal, observations, wire):
    model = Model(wire)
    reviewed = await ResearchReviewer(model=model).review(
        intent,
        proposal,
        observations,
        operation_ref="fixture:relationship-review",
        assessed_at=proposal.outcome.evaluated_at,
        continuity_review=True,
        continuity_review_version="v0.7",
    )
    return reviewed, model


async def seed():
    values, sessions, intent, completion, repo, before = await continuation(version="v0.7")
    signals = [r for r in before if r.update.kind == "SIGNAL"]
    relation = update(
        kind="RELATIONSHIP",
        identity_ref=allocated_world_refs(values[5].run_ref)[0],
        evidence_refs=[values[7].observation_ref],
        links=[
            {
                "target_ref": r.update.identity_ref,
                "target_version": r.revision,
                "relation": "RELATED",
                "status": "EVIDENCED",
                "rationale": "Qualified endpoint.",
            }
            for r in signals
        ],
    )
    proposal = completion.proposal.model_copy(
        update={"world_knowledge": WorldProposal(updates=(relation,), context=before)}
    )
    wire = {
        "verdict": "ACCEPT",
        "summary": "Scripted supported relationship.",
        "continuity_checks": [
            {**c.model_dump(), "judgment": "NO_UPDATE_NEEDED", "proposed_signal_refs": []}
            for c in completion.review.continuity_checks
        ],
        "historical_duplicates": [d.model_dump() for d in completion.review.historical_duplicates],
    }
    reviewed, _ = await evaluate(intent, proposal, (values[7],), wire)
    await sessions.finish(
        values[1],
        values[5].run_ref,
        intent,
        completion.model_copy(
            update={
                "proposal": proposal,
                "review": reviewed,
                "disposition": reviewed.publication_disposition,
            }
        ),
    )
    return values, repo, relation, wire


@pytest.mark.parametrize("proposal_kind", ["no_update", "duplicate", "distinct"])
def test_admission_retrieves_relationship_for_shared_independent_review_and_atomic_gate(
    proposal_kind,
):
    async def exercise():
        first, repo, relation, wire = await seed()
        values, sessions, intent, completion, repo = await prepared(
            first[1],
            updates=(),
            capability_versions={"world-continuity": "v0.1", "world-review": "v0.7"},
        )
        knowledge = WorldKnowledge(
            repo, Policy(True), Rights(), capabilities=PostgresCapabilities(repo.database)
        )
        context, epoch = await knowledge.assemble_continuity(
            values[1],
            values[5].run_ref,
            (first[5].run_ref,),
            "no-lexical-match",
            include_relationships=True,
        )
        # A prior relationship-only run supplies exact endpoints without lexical/semantic matching.
        assert {r.update.kind for r in context} == {"SIGNAL", "RELATIONSHIP", "EVENT"}
        assert next(r for r in context if r.update.kind == "RELATIONSHIP").update == relation
        updates = ()
        if proposal_kind != "no_update":
            proposed = relation.model_copy(
                update={
                    "identity_ref": allocated_world_refs(values[5].run_ref)[0],
                    "evidence_refs": (values[7].observation_ref,),
                    **(
                        {"understanding": "Different evidenced relationship meaning and scope."}
                        if proposal_kind == "distinct"
                        else {}
                    ),
                }
            )
            updates = (proposed,)
        proposed = completion.proposal.model_copy(
            update={"world_knowledge": WorldProposal(updates=updates, context=context)}
        )
        model_wire = proposed.model_dump(mode="json")
        model_wire["world_knowledge"] = {"updates": model_wire["world_knowledge"]["updates"]}
        researcher = Model(model_wire)
        proposed = await ResearchAgent(model=researcher).propose(
            ResearchInput(
                intent=intent,
                run_ref=values[5].run_ref,
                observed_at=proposed.outcome.evaluated_at,
                remaining_actions=0,
                observations=(values[7],),
                world_knowledge_available=True,
                world_context=context,
                new_world_identity_refs=allocated_world_refs(values[5].run_ref),
            ),
            operation_ref="fixture:relationship-synthesis",
        )
        if proposal_kind == "duplicate":
            wire = {
                **wire,
                "verdict": "REJECT",
                "issues": [
                    {
                        "severity": "MATERIAL",
                        "category": "duplicate_relationship",
                        "summary": "Scripted review: retained relationship already captures it.",
                        "observation_refs": [values[7].observation_ref],
                    }
                ],
            }
        reviewed, evaluator = await evaluate(intent, proposed, (values[7],), wire)
        import json

        synthesis_context = json.loads(researcher.calls[0][0].input_json)["world_context"]
        review_context = json.loads(evaluator.calls[0][0].input_json)["proposal"][
            "world_knowledge"
        ]["context"]
        assert synthesis_context == review_context == [r.model_dump(mode="json") for r in context]
        await pin(values, context, epoch, version="v0.7")
        await sessions.finish(
            values[1],
            values[5].run_ref,
            intent,
            completion.model_copy(
                update={
                    "proposal": proposed,
                    "review": reviewed,
                    "disposition": reviewed.publication_disposition,
                }
            ),
        )
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == (
            "WITHHELD" if proposal_kind == "duplicate" else "COMMITTED"
        )
        after = await repo.find(values[1], WorldQuery(include_history=True))
        assert len([r for r in after if r.update.kind == "RELATIONSHIP"]) == (
            2 if proposal_kind == "distinct" else 1
        )
        assert all(r.revision == 1 for r in after)

    run(exercise())


def test_relationships_discovered_by_authorized_candidate_endpoints_without_prior_run():
    async def exercise():
        first, _, relation, _ = await seed()
        values, _, _, _, repo = await prepared(first[1], updates=())
        context, _ = await WorldKnowledge(
            repo, Policy(True), Rights(), capabilities=PostgresCapabilities(repo.database)
        ).assemble_continuity(values[1], values[5].run_ref, (), "pilot", include_relationships=True)
        assert relation in [r.update for r in context]

    run(exercise())


@pytest.mark.parametrize("failure", ["authorization", "missing"])
def test_known_missing_or_unauthorized_relationship_admission_fails_before_semantic_calls(failure):
    async def exercise():
        first, _, relation, _ = await seed()
        values, sessions, _, _, repo = await prepared(first[1], updates=())
        if failure == "missing":
            # Controlled test port, no historical record deletion or rewritten expiry.
            original = repo.find

            async def without_relationship(principal, query, **kwargs):
                return tuple(
                    r
                    for r in await original(principal, query, **kwargs)
                    if r.update.identity_ref != relation.identity_ref
                )

            repo.find = without_relationship
        with pytest.raises(PortError):
            await WorldKnowledge(
                repo,
                Policy(failure != "authorization"),
                Rights(),
                capabilities=PostgresCapabilities(repo.database),
            ).assemble_continuity(
                values[1],
                values[5].run_ref,
                (first[5].run_ref,),
                "pilot",
                include_relationships=True,
            )
        assert await sessions.completion(values[1], values[5].run_ref) is None
        assert await sessions.world_commit_status(values[1], values[5].run_ref) is None

    run(exercise())


def test_exact_historical_relationship_endpoint_and_current_revision_are_both_retained():
    async def exercise():
        first, repo, relation, wire = await seed()
        before = await repo.find(first[1], WorldQuery(include_history=True))
        original_ref = wire["historical_duplicates"][0]["original_ref"]
        original = next(r for r in before if r.update.identity_ref == original_ref)
        values, sessions, intent, completion, repo = await prepared(
            first[1],
            context=before,
            updates=(),
            capability_versions={"world-continuity": "v0.1", "world-review": "v0.7"},
        )
        refined = original.update.model_copy(
            update={
                "expected_version": 1,
                "previous_understanding": original.update.understanding,
                "evolution": "CORROBORATE",
                "evidence_refs": (values[7].observation_ref,),
            }
        )
        proposed = completion.proposal.model_copy(
            update={"world_knowledge": WorldProposal(context=before, updates=(refined,))}
        )
        changed_wire = {
            **wire,
            "continuity_checks": [
                {
                    **c,
                    "judgment": "CONTINUES"
                    if c["candidate_ref"] == original_ref
                    else "ACKNOWLEDGED_DUPLICATE",
                    "proposed_signal_refs": [original_ref],
                }
                for c in wire["continuity_checks"]
            ],
        }
        reviewed, _ = await evaluate(intent, proposed, (values[7],), changed_wire)
        await pin(values, before, await repo.continuity_epoch(values[1]), version="v0.7")
        await sessions.finish(
            values[1],
            values[5].run_ref,
            intent,
            completion.model_copy(
                update={
                    "proposal": proposed,
                    "review": reviewed,
                    "disposition": reviewed.publication_disposition,
                }
            ),
        )
        consumer, _, _, _, repo = await prepared(first[1], updates=())
        context, _ = await WorldKnowledge(
            repo, Policy(True), Rights(), capabilities=PostgresCapabilities(repo.database)
        ).assemble_continuity(
            consumer[1],
            consumer[5].run_ref,
            (first[5].run_ref,),
            "no-lexical-match",
            include_relationships=True,
        )
        keys = {(r.update.identity_ref, r.revision) for r in context}
        assert {(original_ref, 1), (original_ref, 2), (relation.identity_ref, 1)} <= keys

    run(exercise())
