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
from tests.capability_support import set_capabilities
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
@pytest.mark.parametrize("bounded", [False, True])
def test_explicit_conversation_feedback_reuses_c5_and_off_on_never_relearns(
    enabled_at_capture, bounded, tmp_path
):
    async def exercise():
        app, owner, fence, _, conversation_runtime, _, finance = await prepared()
        db = app.repository.database
        # This journey tests user consent and financial vetoes with installation
        # adaptation available. Enable before capture; OFF-era feedback stays ineligible.
        await set_capabilities(db, enable_feedback_adaptation=True)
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
        funded_model = None
        privacy = TaskPrivacy()
        if bounded:
            import json
            from datetime import UTC, datetime, timedelta

            from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
            from pib.adapters.model.local_knowledge_privacy import (
                LocalKnowledgePrivacy,
                PrivacyDecision,
            )
            from pib.bootstrap.conversation_budget import (
                ConversationAllowance,
                ConversationFinancialBinding,
            )
            from pib.bootstrap.conversation_limits import ConversationOperatingLimits
            from pib.core.feedback import FeedbackInterpretation
            from pib.model.models import ModelResponse, ModelUsage
            from pib.runtime.policy import fingerprint

            class ColdProvider:
                calls = 0

                async def generate(self, request, output_type):
                    self.calls += 1
                    if output_type is PrivacyDecision:
                        data = json.loads(request.input_json)
                        return ModelResponse(
                            output={
                                "decision": "PERMIT",
                                "minimized_excerpt": data["text"]
                                if data["mode"] in {"EXCERPT", "FEEDBACK_OBSERVATION"}
                                else "",
                            },
                            provider="fixture",
                            model="fixture",
                            usage=ModelUsage(input_tokens=100, output_tokens=100),
                        )
                    if (
                        output_type is FeedbackInterpretation
                        or request.prompt_version == "feedback-understanding-review-v0.1"
                    ):
                        return await interpreter.generate(request, output_type)
                    return await learner.generate(request, output_type)

            provider = ColdProvider()
            ledger = tmp_path / "bounded-feedback-ledger.json"
            ledger.write_text(
                json.dumps(
                    {
                        "approval_ref": "UNPAID_FIXTURE",
                        "max_usd": 45,
                        "max_calls": 170,
                        "single_attempt_per_operation": True,
                        "calls": [],
                    }
                )
            )
            funded_model = LocalAcceptanceBudget(provider, ledger, 0.000002, 0.00001)
            privacy = LocalKnowledgePrivacy(funded_model)
            finance = ConversationAllowance(
                funded_model,
                privacy,
                ConversationFinancialBinding(
                    approval_ref="UNPAID_FIXTURE",
                    owner=owner,
                    programme_ref="UNPAID",
                    expires_at=datetime.now(UTC) + timedelta(hours=1),
                    stage="DEVELOPMENT",
                    tariff_ref="fixture",
                    provider="fixture",
                    model="fixture",
                    input_price_usd=0.000002,
                    output_price_usd=0.00001,
                    opening_calls=0,
                    opening_fingerprint=fingerprint([]),
                    total_ceiling_usd=45,
                    max_calls=170,
                    max_turns=8,
                    calls_per_question=8,
                    calls_per_investigation=44,
                    calls_per_feedback=43,
                    max_input_bytes_per_call=96000,
                    max_output_tokens_per_call=4096,
                    operating_limits=ConversationOperatingLimits(),
                ),
            )
            await finance.admit(owner, turn, "FEEDBACK")
            sources.sanitizer = privacy
            learning_runtime.execution.model = funded_model
            learning_runtime.execution.privacy = privacy
            learning_runtime.execution.feedback_context_check = sources.check_contexts
        feedback_runtime = RuntimeService(
            repository=PostgresRuntimeRepository(db, versions),
            execution=FeedbackExecution(
                sources,
                learning,
                funded_model or interpreter,
                Telemetry(),
                0.0000004,
                0.0000016,
                privacy,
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
        if funded_model:

            async def before_dispatch(turn_ref):
                await app.revalidate(owner, turn_ref)
                await finance.check(owner, turn_ref)

            funded_model._conversation_pre_dispatch = before_dispatch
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
        run_ref = request["request"]["agent_run_id"]
        result = await feedback_runtime.advance(run_ref)
        record = await feedback_runtime.repository.get(owner, run_ref)
        assert result["status"] == "COMPLETED", (
            record.snapshot.error.code if record.snapshot.error else result["status"]
        )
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
        if bounded:
            assert provider.calls <= 35  # CI's separate <=8 calls plus this chain <=43.
            assert provider.calls >= (8 if enabled_at_capture else 6)
        if enabled_at_capture:
            from pib.memory.user_knowledge import KnowledgeDenied

            # Settled source rights remain reusable; its old allowance cannot
            # sponsor any new processing. A new admitted event funds that work.
            await finance.complete(owner, turn)
            refs = (await knowledge.list_active(owner))[0].evidence_refs
            await sources.check_evidence(owner, refs)
            contexts = await sources.learning_contexts(owner, refs)
            assert contexts
            if bounded:
                before = provider.calls
                await sources.check_contexts(owner, refs, contexts)
                with pytest.raises(KnowledgeDenied, match="context set changed"):
                    await sources.check_contexts(owner, refs, ())
                with pytest.raises(KnowledgeDenied, match="context set changed"):
                    await sources.check_contexts(owner, refs, contexts + contexts)
                with pytest.raises(KnowledgeDenied, match="context set changed"):
                    await sources.check_contexts(
                        owner,
                        refs,
                        (contexts[0].model_copy(update={"evidence_ref": "wrong-origin"}),),
                    )
                with pytest.raises(KnowledgeDenied, match="context changed"):
                    await sources.check_contexts(
                        owner,
                        refs,
                        (
                            contexts[0].model_copy(
                                update={
                                    "context": contexts[0].context.model_copy(
                                        update={
                                            "canonical_version": contexts[
                                                0
                                            ].context.canonical_version
                                            + 1
                                        }
                                    )
                                }
                            ),
                        ),
                    )
                with pytest.raises(KnowledgeDenied, match="context changed"):
                    await sources.check_contexts(
                        owner,
                        refs,
                        (
                            contexts[0].model_copy(
                                update={
                                    "context": contexts[0].context.model_copy(
                                        update={"description": "Changed admitted meaning"}
                                    )
                                }
                            ),
                        ),
                    )
                app.briefs.rights.allowed = False
                from pib.application.models import ProductError
                from pib.core.errors import PortError

                with pytest.raises((KnowledgeDenied, ProductError, PortError)):
                    await sources.check_contexts(owner, refs, contexts)
                app.briefs.rights.allowed = True
                assert provider.calls == before
            with pytest.raises(KnowledgeDenied):
                await handoff.sponsor(owner, ref)

            await knowledge.set_controls(owner, learning=False, personalization=True)
            record = await learning_runtime.repository.get(owner, outcomes[0].operation_ref)
            with pytest.raises(KnowledgeDenied):
                await handoff.learning_guard(record)
        if bounded:
            finance._writer_lease.close()

    run(exercise())
