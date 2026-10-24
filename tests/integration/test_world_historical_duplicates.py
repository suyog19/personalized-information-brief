"""Isolated SQL/application acknowledgment and publication fences; synthetic only."""

import os

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.errors import PortError
from pib.core.world import WorldProposal, WorldQuery
from tests.integration.test_research_storage import run
from tests.integration.test_world_continuity_context import pin
from tests.integration.test_world_knowledge import prepared
from tests.unit.test_research_agent import Model
from tests.unit.test_world import update

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


async def retained():
    def updates(source):
        original = update(
            kind="SIGNAL",
            identity_ref="situation:original",
            title="Original",
            evidence_refs=[source.observation_ref],
        )
        duplicate = update(
            kind="SIGNAL",
            identity_ref="situation:duplicate",
            title="Duplicate",
            evidence_refs=[source.observation_ref],
        )
        event = update(
            kind="EVENT",
            identity_ref="development:retained",
            title="Event",
            evidence_refs=[source.observation_ref],
            links=[
                {
                    "target_ref": duplicate.identity_ref,
                    "target_version": 1,
                    "relation": "PART_OF",
                    "status": "EVIDENCED",
                    "rationale": "Retained historical linkage.",
                }
            ],
        )
        return original, duplicate, event

    values, sessions, intent, completion, repo = await prepared(updates=updates)
    await sessions.finish(values[1], values[5].run_ref, intent, completion)
    records = await repo.find(values[1], WorldQuery(include_history=True))
    return values, records


async def continuation(judgment="ACKNOWLEDGED_DUPLICATE", issue=False, version="v0.6"):
    first, records = await retained()
    original = next(r for r in records if r.update.title == "Original")
    duplicate = next(r for r in records if r.update.title == "Duplicate")
    values, sessions, intent, completion, repo = await prepared(
        first[1],
        context=records,
        updates=(),
        capability_versions={"world-continuity": "v0.1", "world-review": version},
    )
    epoch = await repo.continuity_epoch(values[1])
    await pin(values, records, epoch, version=version)
    proposed = original.update.model_copy(
        update={
            "expected_version": 1,
            "previous_understanding": original.update.understanding,
            "evolution": "CORROBORATE",
            "evidence_refs": (values[7].observation_ref,),
        }
    )
    proposal = completion.proposal.model_copy(
        update={
            "world_knowledge": WorldProposal(
                updates=(proposed,),
                context=records,
            )
        }
    )
    wire = {
        "verdict": "ACCEPT",
        "summary": "Scripted retained identity judgment.",
        "continuity_checks": [
            {
                "candidate_ref": r.update.identity_ref,
                "candidate_version": r.revision,
                "judgment": "CONTINUES" if r == original else judgment,
                "proposed_signal_refs": [original.update.identity_ref],
                "rationale": "Synthetic comparison of retained exact scope and source lineage.",
            }
            for r in records
            if r.update.kind == "SIGNAL"
        ],
        "historical_duplicates": [
            {
                "duplicate_ref": duplicate.update.identity_ref,
                "duplicate_version": 1,
                "original_ref": original.update.identity_ref,
                "original_version": 1,
                "rationale": "Synthetic retained duplicate, no new replacement.",
            }
        ],
        "issues": [
            {
                "severity": "MATERIAL",
                "category": "UNSUPPORTED_EQUIVALENCE",
                "summary": "Identity equivalence lacks support.",
                "observation_refs": [values[7].observation_ref],
            }
        ]
        if issue
        else [],
    }
    review = await ResearchReviewer(model=Model(wire)).review(
        intent,
        proposal,
        (values[7],),
        operation_ref="fixture:historical-review",
        assessed_at=proposal.outcome.evaluated_at,
        world_knowledge_available=True,
        continuity_review=True,
        continuity_review_version=version,
    )
    return (
        values,
        sessions,
        intent,
        completion.model_copy(
            update={
                "proposal": proposal,
                "review": review,
                "disposition": review.publication_disposition,
            }
        ),
        repo,
        records,
    )


@pytest.mark.parametrize(
    "judgment,issue,status",
    [
        ("ACKNOWLEDGED_DUPLICATE", False, "COMMITTED"),
        ("ACKNOWLEDGED_DUPLICATE", True, "WITHHELD"),
        ("DUPLICATE", False, "WITHHELD"),
        ("UNRESOLVED", False, "WITHHELD"),
    ],
)
def test_acknowledgment_commits_only_reviewed_original_and_preserves_history(
    judgment, issue, status
):
    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation(judgment, issue)
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == status
        after = await repo.find(values[1], WorldQuery(include_history=True))
        for record in before:
            assert (
                record in after
            )  # exact Event linkage, sources, identities, reviews and revisions
        assert len(after) == len(before) + (status == "COMMITTED")
        assert {r.update.identity_ref for r in after} == {r.update.identity_ref for r in before}
        if status == "COMMITTED":
            current = next(r for r in after if r.revision == 2)
            assert current.update.title == "Original"
            assert set(current.source_run_refs) >= {r.run_ref for r in before}

    run(exercise())


def test_runtime_pinned_v06_rejects_v05_downgrade_before_any_commit():
    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation()
        # Even a v0.5-compatible, no-acknowledgment completion cannot satisfy this run.
        review = completion.review.model_copy(
            update={
                "assessment_version": "independent-research-review-v0.5",
                "historical_duplicates": None,
            }
        )
        with pytest.raises((ValueError, PortError)):
            await sessions.finish(
                values[1],
                values[5].run_ref,
                intent,
                completion.model_copy(update={"review": review}),
            )
        assert await sessions.completion(values[1], values[5].run_ref) is None
        assert await repo.find(values[1], WorldQuery(include_history=True)) == before

    run(exercise())


@pytest.mark.parametrize("defect", ["missing_relationship", "new_duplicate", "unresolved"])
def test_database_guard_rejects_invalid_acknowledgment_even_if_application_gate_is_bypassed(
    monkeypatch, defect
):
    from contextlib import asynccontextmanager

    import psycopg
    from psycopg.rows import dict_row

    from pib.adapters.postgres import research_execution

    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation()
        changes = {"publication_disposition": "SUPPORTED"}
        if defect == "missing_relationship":
            changes["historical_duplicates"] = ()
        else:
            check = completion.review.continuity_checks[1].model_copy(
                update={
                    "judgment": "DUPLICATE" if defect == "new_duplicate" else "UNRESOLVED",
                }
            )
            changes["continuity_checks"] = (completion.review.continuity_checks[0], check)
        bad = completion.model_copy(update={"review": completion.review.model_copy(update=changes)})
        monkeypatch.setattr(
            research_execution, "validate_publication_review", lambda *a, **k: "SUPPORTED"
        )

        # Expose the trigger's actual exception in this defense-in-depth test.
        # Production Database.transaction intentionally maps psycopg errors to PortError.
        @asynccontextmanager
        async def raw_transaction():
            async with await psycopg.AsyncConnection.connect(
                values[0].dsn, row_factory=dict_row
            ) as cx:
                async with cx.transaction():
                    yield cx

        monkeypatch.setattr(values[0], "transaction", raw_transaction)
        with pytest.raises(psycopg.errors.RaiseException, match="world .*requires"):
            await sessions.finish(values[1], values[5].run_ref, intent, bad)
        assert await sessions.completion(values[1], values[5].run_ref) is None
        assert await repo.find(values[1], WorldQuery(include_history=True)) == before

    run(exercise())


def test_v07_review_commits_with_unchanged_v06_wire_shape():
    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation(version="v0.7")
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == "COMMITTED"
        after = await repo.find(values[1], WorldQuery(include_history=True))
        assert all(record in after for record in before)
        assert completion.review.assessment_version == "independent-research-review-v0.7"

    run(exercise())


def test_relationship_only_reconciliation_is_retrievable_without_signal_or_event_revision():
    from pib.core.world import allocated_world_refs

    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation(version="v0.7")
        original = next(r for r in before if r.update.title == "Original")
        duplicate = next(r for r in before if r.update.title == "Duplicate")
        relation = update(
            kind="RELATIONSHIP",
            identity_ref=allocated_world_refs(values[5].run_ref)[0],
            evidence_refs=[values[7].observation_ref],
            understanding="Qualified common-situation reconciliation of two retained identities.",
            links=[
                {
                    "target_ref": r.update.identity_ref,
                    "target_version": r.revision,
                    "relation": "RELATED",
                    "status": "EVIDENCED",
                    "rationale": "Exact endpoint of independently reviewed relationship.",
                }
                for r in (original, duplicate)
            ],
        )
        proposal = completion.proposal.model_copy(
            update={"world_knowledge": WorldProposal(updates=(relation,), context=before)}
        )
        checks = [
            {**c.model_dump(), "judgment": "NO_UPDATE_NEEDED", "proposed_signal_refs": []}
            for c in completion.review.continuity_checks
        ]
        review = await ResearchReviewer(
            model=Model(
                {
                    "verdict": "ACCEPT",
                    "summary": "Scripted supported relationship, no factual repetition update.",
                    "continuity_checks": checks,
                    "historical_duplicates": [
                        d.model_dump() for d in completion.review.historical_duplicates
                    ],
                }
            )
        ).review(
            intent,
            proposal,
            (values[7],),
            operation_ref="fixture:relationship-review",
            assessed_at=proposal.outcome.evaluated_at,
            continuity_review=True,
            continuity_review_version="v0.7",
        )
        await sessions.finish(
            values[1],
            values[5].run_ref,
            intent,
            completion.model_copy(
                update={
                    "proposal": proposal,
                    "review": review,
                    "disposition": review.publication_disposition,
                }
            ),
        )
        query = WorldQuery(related_to=original.update.identity_ref, kinds=("RELATIONSHIP",))
        found = await repo.find(values[1], query)
        assert len(found) == 1 and found[0].update == relation
        after = await repo.find(values[1], WorldQuery(include_history=True))
        assert all(record in after for record in before)
        assert [r.revision for r in after if r.update.kind in {"SIGNAL", "EVENT"}] == [1, 1, 1]

    run(exercise())


@pytest.mark.parametrize(
    "judgment,issue",
    [("DUPLICATE", False), ("UNRESOLVED", False), ("ACKNOWLEDGED_DUPLICATE", True)],
)
def test_v07_preserves_whole_batch_identity_and_material_objection_vetoes(judgment, issue):
    async def exercise():
        values, sessions, intent, completion, repo, before = await continuation(
            judgment=judgment, issue=issue, version="v0.7"
        )
        await sessions.finish(values[1], values[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(values[1], values[5].run_ref) == "WITHHELD"
        assert await repo.find(values[1], WorldQuery(include_history=True)) == before

    run(exercise())
