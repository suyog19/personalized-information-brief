"""Disposable PostgreSQL gates, capture epochs, consent and known financial receipts."""

import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.adapters.postgres.research_content import PostgresResearchRuntimeRepository
from pib.application.world import WorldKnowledge
from pib.core.errors import PortError
from pib.core.world import WorldQuery
from pib.memory.user_knowledge import KnowledgeDenied
from tests.capability_support import set_capabilities
from tests.integration.test_feedback_learning import LearningWire, captured, runtime_for
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
    program,
)
from tests.integration.test_personalized_research import personal_fixture
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.integration.test_world_knowledge import prepared as world_prepared
from tests.unit.test_world import Rights

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="Disposable PostgreSQL required"
)


def test_feedback_off_capture_retained_without_learning_or_attention_backlog_after_on():
    async def scenario():
        db, owner, knowledge, feedback, attention, sources, brief = await captured(adaptation=False)
        assert (await sources.load(owner, feedback.feedback_ref)).expression == feedback.expression
        await set_capabilities(db, enable_feedback_adaptation=True)
        model = LearningWire()
        _, learning = await runtime_for(db, sources, model)
        with pytest.raises(KnowledgeDenied, match="adaptation"):
            await learning.consider(owner, feedback.feedback_ref, 0)
        assert not model.calls and not await knowledge.list_active(owner)
        _, _, history = await attention.history(owner, (brief.tracking_ref,))
        assert feedback.feedback_ref not in {f.feedback_ref for f in history}
        # A genuinely new origin in this epoch is eligible, without rewriting old feedback.
        new = feedback.model_copy(update={"feedback_ref": "atf_" + uuid4().hex})
        await attention.feedback(owner, new)
        await sources.load(owner, new.feedback_ref, learning=True)
        await set_capabilities(db, enable_feedback_adaptation=False)
        await set_capabilities(db, enable_feedback_adaptation=True)
        with pytest.raises(KnowledgeDenied, match="adaptation"):
            await sources.load(owner, new.feedback_ref, learning=True)
        assert (await sources.load(owner, new.feedback_ref)).expression == new.expression

    run(scenario())


def test_feedback_disable_during_model_retains_known_usage_and_blocks_learning_commit():
    async def scenario():
        db, owner, knowledge, feedback, _, sources, _ = await captured()

        async def disable():
            await set_capabilities(db, enable_feedback_adaptation=False)

        wire = LearningWire(during=disable)
        runtime, learning = await runtime_for(db, sources, wire)
        # Use the same application-owned persistence composition as production.
        runtime.repository = PostgresFeedbackRuntimeRepository(
            db, runtime.repository.deployed_versions
        )
        _, event = await learning.consider(owner, feedback.feedback_ref, 0)
        await runtime.advance(event)
        assert not await knowledge.list_active(owner)
        async with db.transaction() as cx:
            rows = await (
                await cx.execute("SELECT record FROM pii.operations WHERE run_id=%s", (event,))
            ).fetchall()
        paid = [r["record"] for r in rows if r["record"]["kind"] == "MODEL"]
        assert paid and paid[0]["status"] == "FAILED" and paid[0]["result"] is None
        assert paid[0]["usage"]["input_tokens"] == 100
        assert paid[0]["usage"]["output_tokens"] == 100
        assert paid[0]["usage"]["cost_usd"] == 0

    run(scenario())


@pytest.mark.parametrize("reenable", [False, True])
def test_disable_during_minimization_prevents_new_learning_evidence(reenable):
    async def scenario():
        db, owner, _, feedback, _, sources, _ = await captured()

        async def sanitize(principal, evidence):
            await set_capabilities(db, enable_feedback_adaptation=False)
            if reenable:
                await set_capabilities(db, enable_feedback_adaptation=True)
            return evidence.original_expression

        sources.sanitizer.sanitize = sanitize
        wire = LearningWire()
        _, learning = await runtime_for(db, sources, wire)
        with pytest.raises(KnowledgeDenied, match="adaptation"):
            await learning.consider(owner, feedback.feedback_ref, 0)
        async with db.transaction() as cx:
            assert not (
                await (
                    await cx.execute(
                        "SELECT 1 FROM pii.learning_evidence "
                        "WHERE owner_scope=%s AND source_ref=%s",
                        (owner_scope(owner), feedback.feedback_ref),
                    )
                ).fetchall()
            )
        assert not wire.calls

    run(scenario())


def test_feedback_effect_receipts_remain_readable_after_adaptation_disabled():
    async def scenario():
        from pib.bootstrap.feedback_learning import FeedbackEffectLedger
        from pib.core.feedback import FeedbackReview, ReviewedFeedback, fingerprint
        from tests.unit.test_feedback_adaptation import interpretation

        db, owner, _, feedback, _, sources, _ = await captured()
        wire = LearningWire()
        runtime, learning = await runtime_for(db, sources, wire)
        meaning = interpretation()
        digest = fingerprint(
            [
                feedback.model_dump(mode="json"),
                meaning.model_dump(mode="json"),
                "feedback-understanding-v0.1",
            ]
        )
        reviewed = ReviewedFeedback(
            feedback=feedback,
            interpretation=meaning,
            review=FeedbackReview(verdict="ACCEPT", input_fingerprint=digest, objections=()),
        )
        effects = FeedbackEffectLedger(learning)
        await effects.capture(owner, reviewed)
        first = await effects.reconcile(owner, feedback.feedback_ref)
        assert first[0].status == "DISPATCHED"
        assert (await runtime.advance(first[0].operation_ref))["status"] == "COMPLETED"
        await set_capabilities(db, enable_feedback_adaptation=False)
        recovered = await effects.reconcile(owner, feedback.feedback_ref)
        assert recovered[0].status == "COMMITTED"
        assert len(wire.calls) == 2

    run(scenario())


def test_personal_off_denies_new_derived_storage_and_preserves_historical_knowledge():
    async def scenario():
        values, _, launch, _, _, state, knowledge = await personal_fixture()
        db, owner = values[:2]
        before = await knowledge.list_active(owner)
        await set_capabilities(db, enable_personalized_research=False)
        with pytest.raises(PortError, match="PERSONALIZED_RESEARCH_DISABLED"):
            await state.checkpoint(owner, {"run_ref": launch.admission.run_ref, "history": []})
        operations = PostgresResearchRuntimeRepository(db, launch.start.versions)
        async with db.transaction() as cx:
            from pib.adapters.postgres.research_content import require_source_storage

            with pytest.raises(PortError, match="RESEARCH_CAPABILITY_DISABLED"):
                await require_source_storage(cx, owner, run_ref=launch.admission.run_ref)
        assert await knowledge.list_active(owner) == before
        assert operations.deployed_versions == launch.start.versions

    run(scenario())


def test_personal_financial_reference_does_not_require_context_when_admin_off():
    async def scenario():
        approved = program().model_copy(update={"personalization_approval_ref": "funded-fixture"})
        values, sessions, launch, intent, permit = await integrated_fixture(approved)
        db, owner, _, _, _, admission, _, observation, proposal = values
        await set_capabilities(db, enable_personalized_research=False)
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        await sessions.finish(
            owner, admission.run_ref, intent, completion_fixture(intent, proposal, observation)
        )
        assert await sessions.completion(owner, admission.run_ref) is not None

    run(scenario())


def test_world_off_preserves_existing_revisions_and_historical_revalidation():
    async def scenario():
        values, sessions, intent, completion, repository = await world_prepared()
        db, owner = values[:2]
        await sessions.finish(owner, values[5].run_ref, intent, completion)
        original = await repository.find(owner, WorldQuery())
        assert original
        await set_capabilities(db, enable_world_knowledge=False)
        world = WorldKnowledge(
            repository, RetentionPolicy(), Rights(), capabilities=PostgresCapabilities(db)
        )
        await world.revalidate(owner, original)
        with pytest.raises(PortError, match="WORLD_KNOWLEDGE_DISABLED"):
            await world.retrieve(owner, "new-investigation", WorldQuery())
        assert await repository.find(owner, WorldQuery()) == original

    run(scenario())


def test_world_admin_on_supports_new_update_and_consumption_without_feature_reference():
    async def scenario():
        values, sessions, intent, completion, repository = await world_prepared(
            approved_program=program()
        )
        db, owner = values[:2]
        await set_capabilities(db, enable_world_knowledge=True)
        await sessions.finish(owner, values[5].run_ref, intent, completion)
        assert await sessions.world_commit_status(owner, values[5].run_ref) == "COMMITTED"
        values2, _, _, _, _ = await world_prepared(owner, updates=(), approved_program=program())
        await set_capabilities(db, enable_world_knowledge=True)
        world = WorldKnowledge(
            repository, RetentionPolicy(), Rights(), capabilities=PostgresCapabilities(db)
        )
        assert await world.retrieve(owner, values2[5].run_ref, WorldQuery())
        await set_capabilities(db, enable_world_knowledge=False)
        async with db.transaction() as cx:
            from pib.adapters.postgres.research_content import require_source_storage

            with pytest.raises(PortError, match="RESEARCH_CAPABILITY_DISABLED"):
                await require_source_storage(cx, owner, run_ref=values2[5].run_ref)

    run(scenario())


def test_attention_admin_on_supports_reviewed_selection_without_feature_reference():
    async def scenario():
        from tests.integration.test_attention import evaluate, prepared

        parts = await prepared(feature_reference=False)
        db, owner = parts[0][:2]
        assert parts[2].program.attention_approval_ref is None
        await set_capabilities(db, enable_attention_intelligence=True)
        decision = await evaluate(parts)
        assert decision.review.verdict == "ACCEPT"
        assert await parts[5].private(owner, decision.decision_ref) is not None
        await set_capabilities(db, enable_attention_intelligence=False)
        with pytest.raises(PortError, match="ATTENTION_INTELLIGENCE_DISABLED"):
            await evaluate(parts, operation_key="new-after-disable")
        # Explanation of an accepted historical decision remains authorized.
        assert await parts[5].private(owner, decision.decision_ref) is not None

    run(scenario())


def test_committed_personal_completion_recovers_after_crash_and_admin_disable():
    async def scenario():
        from types import SimpleNamespace
        from unittest.mock import AsyncMock

        from pib.adapters.postgres.telemetry import PostgresTelemetry
        from pib.bootstrap.research_execution import ResearchExecution
        from pib.core.research_review import review_fingerprint
        from pib.persistence.models import ConversationEvidence
        from pib.runtime.execution import RuntimeService
        from pib.runtime.policy import fingerprint
        from tests.integration.test_feedback_learning import Authority

        values, sessions, launch, intent, context, _, _ = await personal_fixture()
        db, owner, _, _, _, admission, _, observation, proposal = values
        digest = fingerprint(context.model_payload())
        repository = PostgresResearchRuntimeRepository(db, launch.start.versions)
        state = {
            "run_ref": admission.run_ref,
            "iteration": 0,
            "personal_context_fingerprint": digest,
        }
        await repository.create(
            launch.start,
            "recovery",
            ConversationEvidence(
                evidence_ref="recovery:" + uuid4().hex,
                conversation_id="recovery",
                role="user",
                original_expression="Synthetic recovery fixture",
            ),
            state,
        )
        completion = completion_fixture(intent, proposal, observation)
        completion = completion.model_copy(
            update={
                "review": completion.review.model_copy(
                    update={
                        "personalization_context_fingerprint": digest,
                        "input_fingerprint": review_fingerprint(
                            intent,
                            proposal,
                            (observation,),
                            personalization_context_fingerprint=digest,
                        ),
                    }
                )
            }
        )
        await sessions.finish(owner, admission.run_ref, intent, completion)
        await set_capabilities(db, enable_personalized_research=False)
        model = AsyncMock()
        telemetry = PostgresTelemetry(db.dsn)
        execution = ResearchExecution(
            model=model,
            operations=repository,
            sessions=sessions,
            artifacts=sessions.artifacts,
            canonical=AsyncMock(),
            authorization=Authority(),
            telemetry=telemetry,
            tools=SimpleNamespace(revalidate_evidence=AsyncMock()),
            capabilities=PostgresCapabilities(db),
        )
        runtime = RuntimeService(
            repository=repository,
            execution=execution,
            authorization=Authority(),
            telemetry=telemetry,
        )
        assert (await runtime.advance(launch.start.agent_run_id))["status"] == "COMPLETED"
        model.generate.assert_not_awaited()
        assert (await repository.get(owner, launch.start.agent_run_id)).working_state == {
            **state,
            "runtime_step_ref": "research-action:0",
        }

    run(scenario())
