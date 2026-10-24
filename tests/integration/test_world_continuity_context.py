"""Real PostgreSQL continuity boundaries with scripted judgments; no semantic acceptance."""

import asyncio
import json
import os

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.application.world import WorldKnowledge
from pib.core.errors import PortError
from pib.core.research_review import review_fingerprint
from pib.core.world import WorldProposal, WorldQuery
from tests.integration.test_research_storage import run
from tests.integration.test_world_knowledge import prepared
from tests.unit.test_research_agent import Model
from tests.unit.test_world import Policy, Rights, update

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


async def initial():
    values, sessions, intent, completion, repo = await prepared(updates=(update(kind="SIGNAL"),))
    await sessions.finish(values[1], values[5].run_ref, intent, completion)
    candidate = (await repo.find(values[1], WorldQuery()))[0]
    return values, candidate


async def assembled(owner, prior_runs=(), goal="pilot"):
    values, sessions, intent, completion, repo = await prepared(
        owner,
        updates=(),
        capability_versions={"world-continuity": "v0.1", "world-review": "v0.5"},
    )
    knowledge = WorldKnowledge(
        repo, Policy(True), Rights(), capabilities=PostgresCapabilities(repo.database)
    )
    context, epoch = await knowledge.assemble_continuity(owner, values[5].run_ref, prior_runs, goal)
    return values, sessions, intent, completion, repo, context, epoch


async def pin(values, context, epoch, *, missing=False, version="v0.5"):
    db = values[0]
    async with db.transaction() as cx:
        row = await (
            await cx.execute(
                "SELECT record FROM pii.runs WHERE run_id=%s", (values[5].runtime_run_ref,)
            )
        ).fetchone()
        body = row["record"]
        # Pin contracts at immutable launch admission, not only in mutable Runtime state.
        assert body["snapshot"]["versions"]["capability_versions"]["world-review"] == version
        assert body["snapshot"]["versions"]["capability_versions"]["world-continuity"] == "v0.1"
        body["working_state"]["world_context"] = [c.model_dump(mode="json") for c in context]
        if not missing:
            body["working_state"]["continuity_epoch"] = epoch
        await cx.execute(
            "UPDATE pii.runs SET record=%s WHERE run_id=%s",
            (Jsonb(body), values[5].runtime_run_ref),
        )


async def reviewed(values, intent, completion, context, judgment):
    prior = context[0]
    proposed = update(
        kind="SIGNAL", identity_ref=values[5].run_ref, evidence_refs=[values[7].observation_ref]
    )
    # New IDs must come from the actual run's allocation, as in production.
    from pib.core.world import allocated_world_refs

    proposed = proposed.model_copy(
        update={"identity_ref": allocated_world_refs(values[5].run_ref)[0]}
    )
    if judgment == "CONTINUES":
        proposed = proposed.model_copy(
            update={
                "identity_ref": prior.update.identity_ref,
                "expected_version": prior.revision,
                "previous_understanding": prior.update.understanding,
                "evolution": "CORROBORATE",
            }
        )
    proposal = completion.proposal.model_copy(
        update={"world_knowledge": WorldProposal(updates=(proposed,), context=context)}
    )
    wire = proposal.model_dump(mode="json")
    wire["world_knowledge"] = {"updates": wire["world_knowledge"]["updates"]}
    researcher = Model(wire)
    proposal = await ResearchAgent(model=researcher).propose(
        ResearchInput(
            intent=intent,
            run_ref=values[5].run_ref,
            remaining_actions=0,
            observed_at=proposal.outcome.evaluated_at,
            observations=(values[7],),
            world_knowledge_available=True,
            world_context=context,
            new_world_identity_refs=allocated_world_refs(values[5].run_ref),
        ),
        operation_ref="fixture:propose",
    )
    evaluator = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Scripted continuity judgment, not semantic evidence.",
            "continuity_checks": [
                {
                    "candidate_ref": c.update.identity_ref,
                    "candidate_version": c.revision,
                    "judgment": judgment,
                    "proposed_signal_refs": [proposed.identity_ref],
                    "rationale": "Fixture compares this exact candidate with the proposal.",
                }
                for c in context
                if c.update.kind == "SIGNAL"
            ],
        }
    )
    review = await ResearchReviewer(model=evaluator).review(
        intent,
        proposal,
        (values[7],),
        operation_ref="fixture:review",
        assessed_at=proposal.outcome.evaluated_at,
        world_knowledge_available=True,
        continuity_review=True,
    )
    researcher_context = json.loads(researcher.calls[0][0].input_json)["world_context"]
    reviewer_context = json.loads(evaluator.calls[0][0].input_json)["proposal"]["world_knowledge"][
        "context"
    ]
    assert researcher_context == reviewer_context == [c.model_dump(mode="json") for c in context]
    return completion.model_copy(
        update={
            "proposal": proposal,
            "review": review,
            "disposition": review.publication_disposition,
        }
    )


@pytest.mark.parametrize(
    "judgment,status",
    [
        ("CONTINUES", "COMMITTED"),
        ("DISTINCT", "COMMITTED"),
        ("DUPLICATE", "WITHHELD"),
        ("UNRESOLVED", "WITHHELD"),
    ],
)
def test_skipped_agent_retrieval_still_supplies_shared_reviewed_candidates(judgment, status):
    async def exercise():
        first, candidate = await initial()
        values, sessions, intent, completion, repo, context, epoch = await assembled(
            first[1], (first[5].run_ref,), goal="unmatchedterm"
        )
        assert context == (candidate,)  # exact known identity wins over lexical miss
        await pin(values, context, epoch)
        completion = await reviewed(values, intent, completion, context, judgment)
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == status
        records = await repo.find(values[1], WorldQuery(include_history=True))
        assert len(records) == (2 if status == "COMMITTED" else 1)
        if judgment == "CONTINUES":
            assert {r.update.identity_ref for r in records} == {candidate.update.identity_ref}

    run(exercise())


@pytest.mark.parametrize("defect", ["review_omission", "candidate_omission", "assembly_omission"])
def test_missing_continuity_evaluation_never_commits(defect):
    async def exercise():
        first, _ = await initial()
        values, sessions, intent, completion, repo, context, epoch = await assembled(first[1])
        await pin(values, context, epoch, missing=defect == "assembly_omission")
        completion = await reviewed(values, intent, completion, context, "DISTINCT")
        if defect == "review_omission":
            completion = completion.model_copy(
                update={"review": completion.review.model_copy(update={"continuity_checks": ()})}
            )
        if defect == "candidate_omission":
            proposal = completion.proposal.model_copy(
                update={
                    "world_knowledge": completion.proposal.world_knowledge.model_copy(
                        update={"context": ()}
                    )
                }
            )
            review = completion.review.model_copy(
                update={
                    "continuity_checks": (),
                    "input_fingerprint": review_fingerprint(
                        intent,
                        proposal,
                        (values[7],),
                        historical_context_fingerprint=completion.review.historical_context_fingerprint,
                        continuity_review=True,
                    ),
                }
            )
            completion = completion.model_copy(update={"proposal": proposal, "review": review})
        with pytest.raises((ValueError, PortError)):
            await sessions.finish(values[1], values[5].run_ref, intent, completion)
        assert await sessions.completion(values[1], values[5].run_ref) is None
        assert len(await repo.find(values[1], WorldQuery())) == 1

    run(exercise())


def test_withdrawal_after_assembly_prevents_context_reuse_and_commit():
    async def exercise():
        first, _ = await initial()
        values, sessions, intent, completion, repo, context, epoch = await assembled(first[1])
        await pin(values, context, epoch)
        completion = await reviewed(values, intent, completion, context, "DISTINCT")
        from pib.adapters.postgres.database import owner_scope

        async with values[0].transaction() as cx:
            await cx.execute(
                "UPDATE pii.research_runs SET revoked_at=now() WHERE owner_scope=%s AND run_ref=%s",
                (owner_scope(first[1]), first[5].run_ref),
            )
        with pytest.raises(PortError):
            await sessions.finish(values[1], values[5].run_ref, intent, completion)
        with pytest.raises(PortError):
            await sessions.completion(values[1], values[5].run_ref)
        async with values[0].transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_completions WHERE run_ref=%s", (values[5].run_ref,)
                )
            ).fetchone()
        assert await repo.find(values[1], WorldQuery()) == ()

    run(exercise())


def test_concurrent_new_signal_invalidates_selection_without_partial_batch_or_replay_change():
    async def exercise():
        first, _ = await initial()
        children = [await assembled(first[1]) for _ in range(2)]
        for values, _, _, _, _, context, epoch in children:
            await pin(values, context, epoch)
        completions = [
            await reviewed(v, i, c, context, "DISTINCT") for v, _, i, c, _, context, _ in children
        ]
        await asyncio.gather(
            *(
                s.finish(v[1], v[5].run_ref, i, c)
                for (v, s, i, _, _, _, _), c in zip(children, completions, strict=True)
            )
        )
        statuses = [
            await s.world_commit_status(v[1], v[5].run_ref) for v, s, _, _, _, _, _ in children
        ]
        assert sorted(statuses) == ["COMMITTED", "CONFLICT"]
        for (v, s, i, _, _, _, _), c in zip(children, completions, strict=True):
            await s.finish(v[1], v[5].run_ref, i, c)
        assert len(await children[0][4].find(first[1], WorldQuery())) == 2

    run(exercise())


def test_discovery_is_authorized_bounded_and_does_not_require_historical_match():
    async def exercise():
        first, candidate = await initial()
        values, _, _, _, repo, context, _ = await assembled(first[1])
        assert context == (candidate,)
        denied = WorldKnowledge(
            repo, Policy(False), Rights(), capabilities=PostgresCapabilities(repo.database)
        )
        with pytest.raises(PortError, match="WORLD_CONTEXT_DENIED"):
            await denied.assemble_continuity(
                first[1], values[5].run_ref, (first[5].run_ref,), "pilot"
            )
        other, _, _, _, _, empty, _ = await assembled(type(first[1])(user_id="different-owner"))
        assert empty == ()
        assert other[1] != first[1]

    run(exercise())


def test_candidate_limit_exhaustion_is_explicit_not_silent_omission():
    async def exercise():
        first, _ = await initial()
        values, sessions, intent, completion, _ = await prepared(
            first[1],
            updates=tuple(update(kind="SIGNAL", identity_ref=f"situation:{n}") for n in range(12)),
        )
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        with pytest.raises(PortError, match="WORLD_CONTINUITY_BOUND"):
            await assembled(first[1])

    run(exercise())


def test_known_event_and_its_signal_are_supplied_for_historical_deduplication():
    async def exercise():
        signal = update(kind="SIGNAL", identity_ref="situation:known")
        event = update(
            kind="EVENT",
            identity_ref="event:known",
            links=[
                {
                    "target_ref": signal.identity_ref,
                    "target_version": 1,
                    "relation": "PART_OF",
                    "status": "EVIDENCED",
                    "rationale": "The inspected source names the same situation.",
                }
            ],
        )
        values, sessions, intent, completion, _ = await prepared(updates=(signal, event))
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        _, _, _, _, _, context, _ = await assembled(
            values[1], (values[5].run_ref,), "unmatchedterm"
        )
        assert {c.update.kind for c in context} == {"SIGNAL", "EVENT"}
        assert len(context) == 2

    run(exercise())


@pytest.mark.parametrize("before_version", [23, 24])
def test_append_only_upgrade_preserves_history_and_does_not_reapply_v4_guard(
    monkeypatch, before_version
):
    from pathlib import Path

    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.world import PostgresWorldRepository
    from tests.integration import test_research_storage as storage
    from tests.integration.test_research_migration_compatibility import isolated_database

    class BeforeContinuity(Database):
        async def migrate_all(self, directory):
            for path in sorted(directory.glob("*.sql")):
                if int(path.name.split("_", 1)[0]) <= before_version:
                    await self.migrate(path)

    async def exercise(dsn):
        monkeypatch.setattr(storage, "DSN", dsn)
        monkeypatch.setattr(storage, "Database", BeforeContinuity)
        # Seed historical rows through the actual old schema's SQL guards. Current
        # application adapters require Admin tables/columns that did not exist yet.
        from datetime import UTC, datetime

        from pib.adapters.postgres.database import owner_scope
        from pib.core.canonicalization import CanonicalIntent
        from pib.core.research_review import review_history_fingerprint
        from pib.core.world import WorldRevision, WorldSource, allocated_world_refs
        from pib.persistence.research_execution import ResearchLaunch, SourcePermit
        from pib.runtime.policy import fingerprint
        from tests.integration.test_integrated_research_storage import completion_fixture, program

        values = await storage.setup()
        db, owner, _, _, record, admission, repository, source, publication = values
        source = source.model_copy(update={"source_origin_ref": "fixture-original-content-rights"})
        values = (*values[:7], source, publication)
        await repository.admit(owner, admission)
        await repository.store_observation(owner, admission.run_ref, source)
        approved = program().model_copy(
            update={"world_knowledge_approval_ref": "fixture-unpaid-only"}
        )
        launch = ResearchLaunch(
            admission=admission,
            start=record.start.model_copy(
                update={
                    "agent_run_id": admission.runtime_run_ref,
                    "idempotency_key": admission.idempotency_key,
                    "input": {"run_ref": admission.run_ref},
                    "limits": approved.limits,
                }
            ),
            program=approved,
        )
        permit = SourcePermit(
            observation_ref=source.observation_ref,
            rights_ref="fixture-original-content-rights",
            expires_at=approved.expires_at,
            display_excerpt=True,
            offset=0,
            source_type="text/html",
            truncated=False,
            source_lineage=(str(source.source_url),),
            lineage_rights_refs=("fixture-original-content-rights",),
        )
        proposed = update(
            kind="SIGNAL",
            identity_ref=allocated_world_refs(admission.run_ref)[0],
            evidence_refs=(source.observation_ref,),
        )
        publication = publication.model_copy(
            update={"world_knowledge": WorldProposal(updates=(proposed,))}
        )
        scope = owner_scope(owner)
        async with db.transaction() as cx:
            canonical = await (
                await cx.execute(
                    "SELECT body FROM pii.canonical_versions WHERE owner_scope=%s "
                    "AND conversation_id=%s",
                    (scope, record.start.input["conversation_id"]),
                )
            ).fetchone()
            intent = CanonicalIntent.model_validate(canonical["body"])
            completion = completion_fixture(intent, publication, source)
            history = review_history_fingerprint(())
            completion = completion.model_copy(
                update={
                    "review": completion.review.model_copy(
                        update={
                            "assessment_version": "independent-research-review-v0.3",
                            "historical_context_fingerprint": history,
                            "input_fingerprint": review_fingerprint(
                                intent,
                                publication,
                                (source,),
                                historical_context_fingerprint=history,
                            ),
                        }
                    )
                }
            )
            for query, params in (
                (
                    "INSERT INTO pii.research_programs(program_ref,fingerprint,body) "
                    "VALUES(%s,%s,%s)",
                    (
                        approved.program_ref,
                        fingerprint(approved.model_dump(mode="json")),
                        Jsonb(approved.model_dump(mode="json")),
                    ),
                ),
                (
                    "INSERT INTO pii.research_launches VALUES(%s,%s,%s,%s,%s)",
                    (
                        scope,
                        admission.run_ref,
                        approved.program_ref,
                        fingerprint(launch.model_dump(mode="json")),
                        Jsonb(launch.model_dump(mode="json")),
                    ),
                ),
                (
                    "INSERT INTO pii.research_source_permits VALUES(%s,%s,%s,%s)",
                    (
                        scope,
                        admission.run_ref,
                        source.observation_ref,
                        Jsonb(permit.model_dump(mode="json")),
                    ),
                ),
                (
                    "INSERT INTO pii.research_completions VALUES(%s,%s,%s,%s)",
                    (
                        scope,
                        admission.run_ref,
                        fingerprint(completion.model_dump(mode="json")),
                        Jsonb(completion.model_dump(mode="json")),
                    ),
                ),
            ):
                await cx.execute(query, params)
            retained = await (
                await cx.execute(
                    "SELECT expires_at FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s",
                    (scope, admission.run_ref),
                )
            ).fetchone()
            candidate = WorldRevision(
                update=proposed,
                revision=1,
                run_ref=admission.run_ref,
                source_run_refs=(admission.run_ref,),
                recorded_at=datetime.now(UTC),
                observed_at=publication.outcome.evaluated_at,
                expires_at=min(retained["expires_at"], permit.expires_at),
                review_ref=completion.review.assessment_ref,
                sources=(
                    WorldSource(
                        observation_ref=source.observation_ref,
                        source_url=source.source_url,
                        observed_at=source.retrieved_at,
                        origin_ref=permit.rights_ref,
                        attribution="Synthetic fixture original source",
                    ),
                ),
            )
            await cx.execute(
                "INSERT INTO pii.world_revisions VALUES(%s,%s,1,%s,%s,%s)",
                (
                    scope,
                    proposed.identity_ref,
                    admission.run_ref,
                    proposed.kind,
                    Jsonb(candidate.model_dump(mode="json")),
                ),
            )
            await cx.execute(
                "INSERT INTO pii.world_commits VALUES(%s,%s,%s,'COMMITTED')",
                (
                    scope,
                    admission.run_ref,
                    fingerprint(publication.world_knowledge.model_dump(mode="json")),
                ),
            )
            await cx.execute(
                "INSERT INTO pii.research_publications VALUES(%s,%s,%s)",
                (scope, admission.run_ref, Jsonb(publication.model_dump(mode="json"))),
            )
            await cx.execute(
                "UPDATE pii.research_runs SET published_at=now(),publication_fingerprint=%s "
                "WHERE owner_scope=%s AND run_ref=%s",
                (fingerprint(publication.model_dump(mode="json")), scope, admission.run_ref),
            )
        database = Database(dsn)
        await database.migrate_all(Path("migrations"))
        await database.migrate_all(Path("migrations"))
        repo = PostgresWorldRepository(database)
        assert (await repo.find(values[1], WorldQuery())) == (candidate,)
        assert await repo.continuity_epoch(values[1]) == 1
        async with database.transaction() as cx:
            guard = await (
                await cx.execute(
                    "SELECT pg_get_functiondef('pii.guard_world_revision()'::regprocedure) AS body"
                )
            ).fetchone()
            assert "independent-research-review-v0.5" in guard["body"]
            assert "independent-research-review-v0.6" in guard["body"]
            versions = await (
                await cx.execute(
                    "SELECT version FROM pii.schema_migrations "
                    "WHERE version IN (23,24,25) ORDER BY version"
                )
            ).fetchall()
            assert [r["version"] for r in versions] == [23, 24, 25]
        child = await assembled(values[1])
        v, sessions, intent, completion, _, context, epoch = child
        await pin(v, context, epoch)
        completion = await reviewed(v, intent, completion, context, "DISTINCT")
        await sessions.finish(v[1], v[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(v[1], v[5].run_ref) == "COMMITTED"

    run(isolated_database(exercise))
