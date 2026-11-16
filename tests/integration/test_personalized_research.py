"""Real persistence/privacy/publication fences; synthetic judgments, no live models."""

import os

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.personal_research import PostgresPersonalResearch
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.personalization import AuthorizedPersonalization
from pib.application.research_capabilities import research_capability_snapshot
from pib.application.user_understanding import UserUnderstandingService
from pib.core.errors import PortError
from pib.core.final_brief import FinalBriefContent, composition_input
from pib.core.research_review import review_fingerprint
from pib.runtime.policy import fingerprint
from tests.integration.test_feedback_learning import Authority
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
    program,
)
from tests.integration.test_research_storage import run
from tests.runtime.support import TestLearningPrivacy, TestRestoreFence
from tests.unit.test_final_brief import accepted

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"),
    reason="disposable PostgreSQL required",
)


async def personal_fixture(*, reader=False, reader_version="v0.2"):
    approved = program().model_copy(update={"personalization_approval_ref": "unpaid-fixture"})
    values, sessions, launch, canonical, permit = await integrated_fixture(
        approved,
        enable_composition=reader,
        research_capabilities=research_capability_snapshot(
            reader_composition_version=reader_version
        )
        if reader
        else None,
        capability_versions={"brief-qualification-rendering": "v0.1"} if reader else None,
    )
    db, owner, tracking, _, record, admission, _, observation, proposal = values
    await sessions.store_source(owner, admission.run_ref, observation, permit)
    knowledge = PostgresUserKnowledgeRepository(db)
    await knowledge.set_controls(owner, learning=True, personalization=True)
    await knowledge.commit(
        owner,
        narrative_id="priority",
        prose="Prefer primary studies.",
        expected_version=None,
        idempotency_key="synthetic-seed",
    )
    capability = AuthorizedKnowledgeCapability(
        UserUnderstandingService(knowledge, TestLearningPrivacy()),
        Authority(),
        TestRestoreFence(),
        TrackingTaskScope(tracking),
    )
    personal = AuthorizedPersonalization(capability)
    context = await personal.retrieve(owner, record.id, "research")
    state = PostgresPersonalResearch(db, personal)
    await state.bind(owner, launch, context)
    sessions.private_context_check = state.authorized_check
    return values, sessions, launch, canonical, context, state, knowledge


def test_private_checkpoint_read_and_revocation_preserve_inspected_facts():
    async def exercise():
        values, sessions, launch, _, context, state, knowledge = await personal_fixture()
        db, owner, _, _, _, admission, _, observation, _ = values
        raw = {
            "run_ref": admission.run_ref,
            "iteration": 2,
            "history": [{"summary": "Private source priority from memory"}],
            "candidates": [{"query": "Private strategy"}],
            "objections": ["Private rationale"],
            "observation_refs": [observation.observation_ref],
        }
        checkpoint = await state.checkpoint(owner, raw)
        assert not {"history", "candidates", "objections"} & checkpoint.keys()
        assert "Private" not in str(checkpoint)
        assert (await state.restore(owner, checkpoint))["history"] == raw["history"]
        await knowledge.set_controls(owner, learning=True, personalization=False)
        with pytest.raises(PortError):
            await state.restore(owner, checkpoint)
        with pytest.raises(PortError):
            await state.check(owner, admission.run_ref, context)
        # Source-grounded facts and their separate rights are not personal history.
        assert await sessions.observations(owner, admission.run_ref) == (observation,)
        async with db.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            first = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,'personal-purge')",
                    (owner_scope(owner),),
                )
            ).fetchone()
        async with db.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            repeat = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,'personal-purge')",
                    (owner_scope(owner),),
                )
            ).fetchone()
        assert first == repeat
        assert await sessions.observations(owner, admission.run_ref) == (observation,)

    run(exercise())


@pytest.mark.parametrize("change", ["mismatch", "consent", "valid"])
def test_exact_review_binding_publication_fence_and_factual_final_history(change):
    async def exercise():
        values, sessions, launch, canonical, context, state, knowledge = await personal_fixture()
        db, owner, _, _, record, admission, _, observation, proposal = values
        completion = completion_fixture(canonical, proposal, observation)
        digest = fingerprint(context.model_payload())
        review = completion.review.model_copy(
            update={
                "personalization_context_fingerprint": "f" * 64 if change == "mismatch" else digest,
            }
        )
        review = review.model_copy(
            update={
                "input_fingerprint": review_fingerprint(
                    canonical,
                    proposal,
                    (observation,),
                    personalization_context_fingerprint=review.personalization_context_fingerprint,
                )
            }
        )
        completion = completion.model_copy(update={"review": review})
        content = FinalBriefContent(
            title="Factual final fixture",
            summary={
                "text": proposal.briefing.summary,
                "finding_refs": [f.finding_ref for f in proposal.outcome.findings],
            },
            findings=proposal.briefing.findings,
            limitations=proposal.briefing.limitations,
            unresolved_requirements=proposal.outcome.unmet_requirements,
            uncertainties=tuple(f.uncertainty for f in proposal.outcome.findings if f.uncertainty),
        )
        composition = accepted(composition_input(canonical, completion, (observation,)), content)
        if change == "consent":
            await knowledge.set_controls(owner, learning=True, personalization=False)
        if change != "valid":
            with pytest.raises(PortError):
                await sessions.finish(owner, admission.run_ref, canonical, completion, composition)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
        else:
            await sessions.finish(owner, admission.run_ref, canonical, completion, composition)
            original = await PostgresFinalBriefs(db).list(owner, record.id)
            await knowledge.clear_all(owner)
            with pytest.raises(PortError):
                await sessions.completion(owner, admission.run_ref)
            assert await PostgresFinalBriefs(db).list(owner, record.id) == original

    run(exercise())


def test_external_origin_access_is_checked_on_private_read_even_with_unchanged_generation():
    async def exercise():
        values, sessions, _, _, _, state, _ = await personal_fixture()
        _, owner, _, _, _, admission, _, _, _ = values
        await sessions.events(owner, admission.run_ref)
        original = state.personalization.revalidate

        async def denied(*args):
            return False

        state.personalization.revalidate = denied
        with pytest.raises(PortError):
            await sessions.events(owner, admission.run_ref)
        state.personalization.revalidate = original
        await sessions.events(owner, admission.run_ref)

    run(exercise())
