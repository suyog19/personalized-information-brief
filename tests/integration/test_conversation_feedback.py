"""Conversation-to-existing-C5 provenance and learning; synthetic models, actual DB/Runtime."""

import os

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.services.conversations import OpenConversation, SubmitConversation
from pib.bootstrap.conversation_feedback import ConversationFeedback
from pib.bootstrap.feedback_execution import (
    FeedbackConfiguration,
    FeedbackDispatcher,
    FeedbackExecution,
)
from pib.bootstrap.feedback_learning import FeedbackSources
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from tests.integration.test_conversation_execution import Telemetry, prepared
from tests.integration.test_feedback_effect_recovery import InterpreterWire
from tests.integration.test_feedback_learning import (
    Authority,
    LearningWire,
    Sanitize,
    TaskPrivacy,
    runtime_for,
)
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


@pytest.mark.parametrize("enabled_at_capture", [False, True])
def test_explicit_conversation_feedback_reuses_c5_and_off_on_never_relearns(enabled_at_capture):
    async def exercise():
        app, owner, fence, _, conversation_runtime, _, finance = await prepared()
        db = app.repository.database
        knowledge = PostgresUserKnowledgeRepository(db)
        await knowledge.set_controls(owner, learning=enabled_at_capture, personalization=True)
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="open-feedback"),
        )
        queued = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="explicit-feedback",
                expected_revision=0,
                mode="FEEDBACK",
                expression="For this subject's future reports, prefer primary studies.",
            ),
        )
        turn = queued["turns"][0]["id"]
        async with db.transaction() as cx:
            origin = await (
                await cx.execute(
                    "SELECT o.*,f.body FROM pii.conversation_feedback_bindings c "
                    "JOIN pii.feedback_learning_origins o USING(owner_scope,feedback_ref) "
                    "JOIN pii.attention_feedback f USING(owner_scope,feedback_ref) "
                    "WHERE c.owner_scope=%s AND c.turn_ref=%s",
                    (owner_scope(owner), turn),
                )
            ).fetchone()
        assert origin["body"]["expression"] == queued["turns"][0]["expression"]
        assert (origin["capture_generation"] is not None) == enabled_at_capture
        if not enabled_at_capture:
            await knowledge.set_controls(owner, learning=True, personalization=True)
        sources = FeedbackSources(db, app.briefs, Sanitize(), app.restore, Authority())
        learner = LearningWire()
        learning_runtime, learning = await runtime_for(db, sources, learner)
        versions = learning.versions.model_copy(
            update={"agent_definition": "feedback-understanding-v0.1"}
        )
        interpreter = InterpreterWire()
        feedback_runtime = RuntimeService(
            repository=PostgresRuntimeRepository(db, versions),
            execution=FeedbackExecution(
                sources, learning, interpreter, Telemetry(), 0.0000004, 0.0000016, TaskPrivacy()
            ),
            authorization=Authority(),
            telemetry=Telemetry(),
        )
        dispatcher = FeedbackDispatcher(
            sources,
            feedback_runtime,
            versions,
            FeedbackConfiguration(
                approval_ref="UNPAID_CONVERSATION_FIXTURE_ONLY:" + fence.tracking_ref,
                owner=owner,
                max_events=1,
                ceiling_usd=1,
                interpretation_limits=ResourceLimits(max_model_calls=2, max_cost_usd=0.1),
                learning_limits=ResourceLimits(max_model_calls=2, max_cost_usd=0.05),
            ),
        )
        handoff = ConversationFeedback(app, dispatcher, finance)
        sources.conversation_sponsor = handoff.sponsor
        sources.conversation_source_check = handoff.source_check
        learning.conversation_dispatch_guard = True
        learning_runtime.execution.conversation_dispatch_guard = handoff.learning_guard
        # Capture alone must not wake the C5 interpreter; the CI/application handoff admits it.
        await dispatcher.sweep()
        assert not interpreter.calls
        status, ref = await handoff.admit(owner, turn)
        assert status == "PENDING"
        async with db.transaction() as cx:
            request = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE "
                    "owner_scope=%s AND feedback_ref=%s",
                    (owner_scope(owner), ref),
                )
            ).fetchone()
        assert (await feedback_runtime.advance(request["request"]["agent_run_id"]))[
            "status"
        ] == "COMPLETED"
        outcomes = await dispatcher.effects.reconcile(owner, ref)
        assert outcomes[0].status == ("DISPATCHED" if enabled_at_capture else "DENIED")
        if enabled_at_capture:
            assert (await learning_runtime.advance(outcomes[0].operation_ref))[
                "status"
            ] == "COMPLETED"
            outcomes = await dispatcher.effects.reconcile(owner, ref)
            assert outcomes[0].status == "COMMITTED"
        assert len(await knowledge.list_active(owner)) == (1 if enabled_at_capture else 0)
        # Independently governed unsupported sibling effects remain explicit.
        assert outcomes[2].status == "UNSUPPORTED"
        assert len(interpreter.calls) == 2 and len(learner.calls) == (
            2 if enabled_at_capture else 0
        )
        if enabled_at_capture:
            from pib.memory.user_knowledge import KnowledgeDenied

            # Settled source rights remain reusable; its old allowance cannot
            # sponsor any new processing. A new admitted event funds that work.
            await finance.complete(owner, turn)
            refs = (await knowledge.list_active(owner))[0].evidence_refs
            await sources.check_evidence(owner, refs)
            assert await sources.learning_contexts(owner, refs)
            with pytest.raises(KnowledgeDenied):
                await handoff.sponsor(owner, ref)

            await knowledge.set_controls(owner, learning=False, personalization=True)
            record = await learning_runtime.repository.get(owner, outcomes[0].operation_ref)
            with pytest.raises(KnowledgeDenied):
                await handoff.learning_guard(record)

    run(exercise())
