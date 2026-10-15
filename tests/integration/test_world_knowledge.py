"""Disposable PostgreSQL longitudinal controls; no real-model quality claim."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.core.errors import PortError
from pib.core.research import ResearchAssessment, StopReason
from pib.core.research_review import review_fingerprint, review_history_fingerprint
from pib.core.world import WorldProposal, WorldQuery, allocated_world_refs
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.runtime.models import RunStatus
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
    program,
)
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.unit.test_world import update

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


async def prepared(principal=None, context=(), updates=None, lifetime=None, store_current=True):
    approved = program().model_copy(update={"world_knowledge_approval_ref": "fixture-unpaid-only"})
    values, sessions, launch, intent, permit = await integrated_fixture(approved, principal)
    db, owner, _, _, _, admission, _, source, proposal = values
    permit = permit.model_copy(
        update={
            "attribution_notice": "Synthetic fixture original source",
            **({"expires_at": datetime.now(UTC) + timedelta(seconds=lifetime)} if lifetime else {}),
        }
    )
    if store_current:
        await sessions.store_source(owner, admission.run_ref, source, permit)
    else:
        proposal = proposal.model_copy(
            update={
                "outcome": proposal.outcome.model_copy(
                    update={
                        "assessment": ResearchAssessment.INCONCLUSIVE,
                        "stop_reason": StopReason.EVIDENCE_INSUFFICIENT,
                        "findings": (),
                        "unmet_requirements": ("Current source inspection unavailable.",),
                    }
                ),
                "briefing": proposal.briefing.model_copy(
                    update={
                        "title": "Investigation remained inconclusive",
                        "findings": (),
                        "summary": "No current conclusion could be established.",
                        "limitations": ("Current source inspection unavailable.",),
                    }
                ),
                "assessments": (),
            }
        )
    repository = PostgresWorldRepository(db)
    if context:
        await repository.bind(owner, admission.run_ref, context)
    updates = updates(source) if callable(updates) else updates
    updates = (update(evidence_refs=[source.observation_ref]),) if updates is None else updates
    identities = {
        u.identity_ref: ref
        for u, ref in zip(
            (u for u in updates if u.expected_version == 0),
            allocated_world_refs(admission.run_ref),
            strict=False,
        )
    }
    updates = tuple(
        u.model_copy(
            update={
                "identity_ref": identities.get(u.identity_ref, u.identity_ref),
                "links": tuple(
                    link.model_copy(
                        update={"target_ref": identities.get(link.target_ref, link.target_ref)}
                    )
                    for link in u.links
                ),
            }
        )
        for u in updates
    )
    proposal = proposal.model_copy(
        update={"world_knowledge": WorldProposal(updates=updates, context=context)}
    )
    completion = completion_fixture(intent, proposal, source)
    history = review_history_fingerprint(())
    runtime = PostgresRuntimeRepository(db, launch.start.versions)
    conversation = values[4].start.input["conversation_id"]
    created = await runtime.create(
        launch.start,
        conversation,
        ConversationEvidence(
            evidence_ref="world:fixture:" + uuid4().hex,
            conversation_id=conversation,
            role="user",
            original_expression="Synthetic world fixture",
        ),
        {"historical_fingerprint": history},
    )
    created = await runtime.get(owner, launch.start.agent_run_id)
    await runtime.checkpoint(
        created.model_copy(
            update={
                "updated_at": datetime.now(UTC),
                "snapshot": created.snapshot.model_copy(
                    update={"status": RunStatus.COMPLETED, "revision": 1}
                ),
            }
        ),
        0,
    )
    review = completion.review.model_copy(
        update={
            "assessment_version": "independent-research-review-v0.3",
            "historical_context_fingerprint": history,
            "input_fingerprint": review_fingerprint(
                intent,
                proposal,
                (source,) if store_current else (),
                historical_context_fingerprint=history,
            ),
        }
    )
    return values, sessions, intent, completion.model_copy(update={"review": review}), repository


def test_natural_language_retrieval_ranks_overlap_without_requiring_every_query_word():
    async def exercise():
        values, sessions, intent, completion, repository = await prepared()
        _, owner, _, _, _, admission, *_ = values
        await sessions.finish(owner, admission.run_ref, intent, completion)
        original = (await repository.find(owner, WorldQuery()))[0]
        other, other_sessions, other_intent, other_completion, _ = await prepared(
            owner,
            updates=lambda source: (
                update(
                    title="Calibration note",
                    understanding="The pilot instrument was calibrated.",
                    evidence_refs=[source.observation_ref],
                ),
            ),
        )
        await other_sessions.finish(owner, other[5].run_ref, other_intent, other_completion)
        matches = await repository.find(
            owner,
            WorldQuery(text="adults pilot findings, contraindications and long-term follow-up"),
        )
        assert len(matches) == 2
        assert matches[0] == original
        assert await repository.find(owner, WorldQuery(text="oceanography bathymetry")) == ()
        assert await repository.find(owner, WorldQuery(text=" ' | ! % ")) == ()
        assert (
            await repository.find(
                owner,
                WorldQuery(text="pilot", identity_refs=("wld_" + "f" * 32,)),
            )
            == ()
        )
        assert await repository.find(Principal(user_id="foreign"), WorldQuery(text="pilot")) == ()

    run(exercise())


def test_knowledge_is_reusable_across_investigations_with_exact_history_and_replay():
    async def exercise():
        values, sessions, intent, completion, repository = await prepared()
        db, owner, _, _, _, admission, *_ = values
        await asyncio.gather(
            *(sessions.finish(owner, admission.run_ref, intent, completion) for _ in range(3))
        )
        first = (await repository.find(owner, WorldQuery(text="pilot")))[0]
        assert first.revision == 1 and first.sources[0].source_url
        with pytest.raises(PortError, match="WORLD_CONSUMER_FINALIZED"):
            await repository.bind(owner, admission.run_ref, (first,))
        corrected = update(
            identity_ref=first.update.identity_ref,
            expected_version=1,
            evolution="CORRECT",
            previous_understanding=first.update.understanding,
            understanding="Correction: pilot result remains uncertain.",
            change_kinds=["KNOWLEDGE_CHANGE", "SOURCE_CORRECTION"],
            evidence_refs=list(first.update.evidence_refs),
        )
        next_values, next_sessions, next_intent, next_completion, _ = await prepared(
            owner, (first,), (corrected,)
        )
        next_run = next_values[5].run_ref
        assert next_values[4].id != values[4].id
        await next_sessions.finish(owner, next_run, next_intent, next_completion)
        current = await repository.find(
            owner, WorldQuery(identity_refs=(first.update.identity_ref,))
        )
        assert len(current) == 1 and current[0].revision == 2
        assert current[0].source_run_refs == tuple(sorted([admission.run_ref, next_run]))
        history = await repository.find(owner, WorldQuery(include_history=True))
        assert {x.revision for x in history} == {1, 2}
        assert (await repository.find(owner, WorldQuery(recorded_before=first.recorded_at)))[
            0
        ] == first
        assert await next_sessions.world_commit_status(owner, next_run) == "COMMITTED"
        assert await repository.find(Principal(user_id="foreign"), WorldQuery()) == ()
        assert (
            await repository.find(owner.model_copy(update={"tenant_id": "foreign"}), WorldQuery())
            == ()
        )
        with pytest.raises(PortError):
            await repository.validate_context(Principal(user_id="foreign"), (first,))
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.world_revisions SET body='{}' WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )

    run(exercise())


def test_context_only_inconclusive_research_needs_no_promotion_or_new_source_permit():
    async def exercise():
        values, sessions, intent, completion, repo = await prepared()
        owner, first_run = values[1], values[5].run_ref
        await sessions.finish(owner, first_run, intent, completion)
        prior = (await repo.find(owner, WorldQuery()))[0]
        child, child_sessions, child_intent, child_completion, _ = await prepared(
            owner, context=(prior,), updates=(), store_current=False
        )
        child_run = child[5].run_ref
        await child_sessions.finish(owner, child_run, child_intent, child_completion)
        result = await child_sessions.completion(owner, child_run)
        assert result.proposal.outcome.assessment == "INCONCLUSIVE"
        assert result.disposition == "QUALIFIED" and result.proposal.outcome.findings == ()
        assert result.proposal.world_knowledge.updates == ()
        assert await child_sessions.observations(owner, child_run) == ()
        assert await repo.find(owner, WorldQuery()) == (prior,)
        await child_sessions.finish(owner, child_run, child_intent, child_completion)

    run(exercise())


def test_concurrent_batches_have_one_winner_and_no_partial_or_duplicate_commits():
    async def exercise():
        values, sessions, intent, completion, repository = await prepared()
        owner, first_run = values[1], values[5].run_ref
        await sessions.finish(owner, first_run, intent, completion)
        prior = (await repository.find(owner, WorldQuery()))[0]
        revision = update(
            identity_ref=prior.update.identity_ref,
            expected_version=1,
            evolution="REFINE",
            previous_understanding=prior.update.understanding,
            evidence_refs=list(prior.update.evidence_refs),
        )
        batches = [
            await prepared(
                owner,
                (prior,),
                (
                    revision,
                    update(
                        identity_ref="knowledge:side:" + str(i),
                        evidence_refs=list(prior.update.evidence_refs),
                    ),
                ),
            )
            for i in range(2)
        ]
        await asyncio.gather(
            *(
                s.finish(v[1], v[5].run_ref, intent, completion)
                for v, s, intent, completion, _ in batches
            )
        )
        statuses = [await s.world_commit_status(v[1], v[5].run_ref) for v, s, _, _, _ in batches]
        assert sorted(statuses) == ["COMMITTED", "CONFLICT"]
        assert len(await repository.find(owner, WorldQuery())) == 2
        for v, s, intent, completion, _ in batches:
            assert await s.completion(owner, v[5].run_ref)
            await s.finish(owner, v[5].run_ref, intent, completion)
        assert len(await repository.find(owner, WorldQuery(include_history=True))) == 3

    run(exercise())


@pytest.mark.parametrize("withdrawal", ["revoke", "remove", "expire"])
def test_source_withdrawal_hides_and_purges_all_derived_knowledge_and_research(withdrawal):
    async def exercise():
        values, sessions, intent, completion, repository = await prepared(
            lifetime=2 if withdrawal == "expire" else None
        )
        db, owner, tracking, _, record, admission, *_ = values
        await sessions.finish(owner, admission.run_ref, intent, completion)
        first = (await repository.find(owner, WorldQuery()))[0]
        corrected = update(
            identity_ref=first.update.identity_ref,
            expected_version=1,
            evolution="CORRECT",
            previous_understanding=first.update.understanding,
            evidence_refs=list(first.update.evidence_refs),
        )
        child, child_sessions, child_intent, child_completion, _ = await prepared(
            owner, (first,), (corrected,)
        )
        await child_sessions.finish(owner, child[5].run_ref, child_intent, child_completion)
        if withdrawal == "remove":
            await tracking.remove(owner, record.id)
        elif withdrawal == "expire":
            await asyncio.sleep(2.1)
        else:
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.research_runs SET revoked_at=now() "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
        assert await repository.find(owner, WorldQuery()) == ()
        with pytest.raises(PortError):
            await child_sessions.retained_record(owner, child[5].run_ref)
        await PostgresResearchRetention(db, RetentionPolicy()).expire(owner, "world:" + uuid4().hex)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.world_revisions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
            assert row["n"] == 0
            versions = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.world_versions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
            assert versions["n"] == 2

    run(exercise())


def test_retrieval_obeys_freshness_kind_relationship_and_effective_time_constraints():
    async def exercise():
        now = datetime.now(UTC)

        def batch(source):
            situation = update(
                identity_ref="signal:fixture",
                kind="SIGNAL",
                temporal={
                    "state": "EFFECTIVE",
                    "effective_from": now - timedelta(days=5),
                    "qualification": "Effective day known; exact hour is a fixture convention.",
                },
                revalidate_after=now - timedelta(seconds=1),
                evidence_refs=[source.observation_ref],
            )
            event = update(
                identity_ref="event:fixture",
                kind="EVENT",
                links=[
                    {
                        "target_ref": situation.identity_ref,
                        "target_version": 1,
                        "relation": "PART_OF",
                        "status": "EVIDENCED",
                        "rationale": "Fixture situation evolves.",
                    }
                ],
                evidence_refs=[source.observation_ref],
                temporal={
                    "state": "PLANNED",
                    "planned_for": now + timedelta(days=1),
                    "qualification": "Scheduled, not yet effective.",
                },
            )
            return situation, event

        values, sessions, intent, completion, repo = await prepared(updates=batch)
        owner, run_ref = values[1], values[5].run_ref
        await sessions.finish(owner, run_ref, intent, completion)
        assert len(await repo.find(owner, WorldQuery())) == 2
        assert len(await repo.find(owner, WorldQuery(require_fresh=True))) == 1
        assert (
            len(
                await repo.find(
                    owner,
                    WorldQuery(
                        related_to=completion.proposal.world_knowledge.updates[0].identity_ref
                    ),
                )
            )
            == 1
        )
        assert len(await repo.find(owner, WorldQuery(kinds=("SIGNAL",)))) == 1
        assert len(await repo.find(owner, WorldQuery(effective_at=now))) == 1
        assert await repo.find(owner, WorldQuery(effective_at=now - timedelta(days=10))) == ()

    run(exercise())
