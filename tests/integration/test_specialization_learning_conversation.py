"""Actual PostgreSQL/Runtime consumer integration; authored semantics only."""

import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.services.conversations import OpenConversation, SubmitConversation
from pib.bootstrap.feedback_execution import (
    FeedbackConfiguration,
    FeedbackDispatcher,
    FeedbackExecution,
)
from pib.bootstrap.user_understanding import (
    compose_model_learning_runtime,
)
from pib.core.feedback import FeedbackInterpretation
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits, StartRequest
from pib.specialization.consumption import SkillSelection
from tests.integration.test_conversation_execution import prepared
from tests.integration.test_feedback_learning import (
    Authority,
    LearningWire,
    TaskPrivacy,
    captured,
    runtime_for,
)
from tests.integration.test_research_storage import run
from tests.runtime.support import TestAuthorization, TestLearningPrivacy, TestRestoreFence
from tests.specialization_support import SelectingModel, catalog_for, policy_for
from tests.unit.test_feedback_adaptation import WireModel, interpretation
from tests.unit.test_knowledge_learning_agent import FixedModel, output

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL TEST required"
)


def configure_policy(runtime, catalog, granted_skill_ids):
    policy = policy_for(catalog, granted_skill_ids)
    versions = policy.versions(runtime.repository.deployed_versions)
    runtime.repository.deployed_versions = versions
    runtime.execution.specialization_session = policy.resolver(runtime.repository, Authority())
    return versions


@pytest.mark.parametrize("specialized", [False, True])
def test_conversation_actual_author_and_review_scope_or_generic_zero_extra_calls(specialized):
    async def exercise():
        app, owner, fence, delegate, runtime, _, _ = await prepared()
        scopes = [
            ("understand-need", "conversation"),
            ("understand-need", "conversation-evaluation"),
        ]
        catalog = (
            catalog_for(*scopes)
            if specialized
            else catalog_for(("understand-world", "investigation"))
        )
        model = SelectingModel(delegate)
        runtime.execution.model = model
        app.dispatcher.versions = configure_policy(
            runtime,
            catalog,
            tuple("test-" + scope[1] for scope in scopes)
            if specialized
            else ("test-investigation",),
        )
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="specialized-conversation"),
        )
        command = SubmitConversation(
            idempotency_key="one",
            expected_revision=0,
            expression="Explain this finding with its exact scope and qualifications.",
        )
        queued = await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], command)
        turn_ref = queued["turns"][0]["id"]
        work = await app.repository.execution(owner, turn_ref)
        result = await runtime.advance(work["run_ref"])
        assert result["status"] == "COMPLETED", result
        stored = await app.repository.artifact(owner, turn_ref, "RESPONSE")
        assert stored is not None
        assert len(model.calls) == (4 if specialized else 2)
        applied = [r for r, t in model.calls if t is not SkillSelection]
        if specialized:
            assert [r.specialization["task_scope"] for r in applied] == [
                scope[1] for scope in scopes
            ]
            for request in applied:
                operation = await runtime.repository.operation(
                    owner, work["run_ref"], request.operation_ref
                )
                assert operation.attribution["specialization"] == request.specialization
        else:
            assert all(r.specialization is None for r in applied)
        await runtime.advance(work["run_ref"])
        assert len(model.calls) == (4 if specialized else 2)

    run(exercise())


@pytest.mark.parametrize("critic_eligible", [False, True])
def test_feedback_author_and_independent_review_have_separate_skills_without_effects(
    critic_eligible,
):
    class NoEffects(WireModel):
        async def generate(self, request, output_type):
            if output_type is FeedbackInterpretation:
                return ModelResponse(
                    output=interpretation(()).model_dump(mode="json"),
                    provider="fixture",
                    model="unpaid",
                    usage=ModelUsage(cost_usd=0),
                )
            return await super().generate(request, output_type)

    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured()
        learner = LearningWire()
        _, learning = await runtime_for(db, sources, learner)
        versions = learning.versions.model_copy(
            update={"agent_definition": "feedback-understanding-v0.1"}
        )
        model = SelectingModel(NoEffects())
        runtime = RuntimeService(
            repository=PostgresRuntimeRepository(db, versions),
            execution=FeedbackExecution(
                sources,
                learning,
                model,
                PostgresTelemetry(db.dsn),
                0.0000004,
                0.0000016,
                TaskPrivacy(),
            ),
            authorization=Authority(),
            telemetry=PostgresTelemetry(db.dsn),
        )
        scopes = [("learn-and-adapt", "feedback")]
        if critic_eligible:
            scopes.append(("learn-and-adapt", "feedback-evaluation"))
        catalog = catalog_for(*scopes)
        granted = (
            ("test-feedback", "test-feedback-evaluation") if critic_eligible else ("test-feedback",)
        )
        versions = configure_policy(runtime, catalog, granted)
        dispatcher = FeedbackDispatcher(
            sources,
            runtime,
            versions,
            FeedbackConfiguration(
                approval_ref="unpaid-selection:" + feedback.feedback_ref,
                owner=owner,
                max_events=1,
                ceiling_usd=1,
                interpretation_limits=ResourceLimits(max_model_calls=4, max_cost_usd=0.1),
                learning_limits=ResourceLimits(max_model_calls=2, max_cost_usd=0.05),
            ),
        )
        assert await dispatcher.admit(owner, feedback.feedback_ref) == "DISPATCHED"
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE feedback_ref=%s",
                    (feedback.feedback_ref,),
                )
            ).fetchone()
        event = row["request"]["agent_run_id"]
        result = await runtime.advance(event)
        assert result["status"] == "COMPLETED", result
        expected_calls = 4 if critic_eligible else 3
        assert len(model.calls) == expected_calls
        semantic_requests = [r for r, t in model.calls if t is not SkillSelection]
        assert [
            r.specialization["task_scope"] if r.specialization else "generic"
            for r in semantic_requests
        ] == ["feedback", "feedback-evaluation" if critic_eligible else "generic"]
        critic_request = semantic_requests[-1]
        assert critic_request.actor_specialization_context
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT record->'attribution'->'actor_specialization_context' AS context "
                    "FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                    (event, critic_request.operation_ref),
                )
            ).fetchone()
        assert row["context"] == list(critic_request.actor_specialization_context)
        assert not learner.calls and not await knowledge.list_active(owner)
        assert await dispatcher.effects.reconcile(owner, feedback.feedback_ref) == ()
        await runtime.advance(event)
        assert len(model.calls) == expected_calls
        await db.close()

    run(exercise())


@pytest.mark.parametrize("veto", [False, True])
def test_feedback_derived_learning_uses_author_and_independent_critic_scopes(veto):
    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured()
        model = SelectingModel(LearningWire(veto=veto))
        runtime, learning = await runtime_for(db, sources, model)
        learning.limits = ResourceLimits(max_model_calls=4, max_cost_usd=1, max_attempts=1)
        catalog = catalog_for(
            ("learn-and-adapt", "knowledge-learning"), ("learn-and-adapt", "learning-evaluation")
        )
        learning.versions = configure_policy(
            runtime, catalog, ("test-knowledge-learning", "test-learning-evaluation")
        )
        _, event = await learning.consider(owner, feedback.feedback_ref, 0)
        result = await runtime.advance(event)
        assert result["status"] == "COMPLETED", result
        assert len(model.calls) == 4
        assert [
            r.specialization["task_scope"] for r, t in model.calls if t is not SkillSelection
        ] == ["knowledge-learning", "learning-evaluation"]
        assert len(await knowledge.list_active(owner)) == (0 if veto else 1)
        await runtime.advance(event)
        assert len(model.calls) == 4
        await db.close()

    run(exercise())


def test_conversation_skill_revoked_after_author_call_blocks_reviewer_and_effects():
    async def exercise():
        app, owner, fence, delegate, runtime, _, _ = await prepared()
        catalog = catalog_for(
            ("understand-need", "conversation"), ("understand-need", "conversation-evaluation")
        )

        async def revoke(request, output_type):
            catalog.deactivate("test-conversation")

        model = SelectingModel(delegate, during=revoke)
        runtime.execution.model = model
        app.dispatcher.versions = configure_policy(
            runtime, catalog, ("test-conversation", "test-conversation-evaluation")
        )
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="revoked-conversation"),
        )
        queued = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="one", expected_revision=0, expression="Explain this finding"
            ),
        )
        turn_ref = queued["turns"][0]["id"]
        work = await app.repository.execution(owner, turn_ref)
        assert (await runtime.advance(work["run_ref"]))["status"] == "FAILED"
        assert len(model.calls) == 2
        assert await app.repository.artifact(owner, turn_ref, "RESPONSE") is None

    run(exercise())


@pytest.mark.parametrize("mode", ["IMMEDIATE", "REFLECTIVE"])
@pytest.mark.parametrize("model_limit", [1, 3])
@pytest.mark.parametrize("specialized", [False, True])
def test_existing_learning_semantics_uses_per_call_limits_without_new_critic(
    mode, model_limit, specialized
):
    async def exercise():
        database = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
        await database.migrate_all(Path("migrations"))
        owner = Principal(user_id="runtime-test:" + uuid4().hex)
        knowledge = PostgresUserKnowledgeRepository(database)
        await knowledge.set_controls(owner, learning=True, personalization=True)
        generation = await knowledge.generation(owner)
        await PostgresLearningEvidence(database).append(
            owner,
            ref="e",
            sanitized_excerpt="Synthetic explicitly permitted professional preference",
            source_ref="synthetic:" + uuid4().hex,
            expected_generation=generation,
        )
        model = SelectingModel(FixedModel(output()))
        runtime = compose_model_learning_runtime(
            database=database,
            model=model,
            provider_name="fixture",
            model_name="unpaid",
            privacy=TestLearningPrivacy(),
            authorization=TestAuthorization(),
            telemetry=PostgresTelemetry(database.dsn),
            restore_fence=TestRestoreFence(),
            input_token_price_usd=0.0000004,
            output_token_price_usd=0.0000016,
        )
        catalog = catalog_for(
            ("learn-and-adapt", "knowledge-learning")
            if specialized
            else ("understand-world", "investigation")
        )
        versions = configure_policy(
            runtime.service,
            catalog,
            ("test-knowledge-learning",) if specialized else ("test-investigation",),
        )
        request = StartRequest(
            agent_run_id="specialized-learning:" + uuid4().hex,
            principal=owner,
            agent_definition="knowledge-learning-v0.1",
            idempotency_key="one",
            input={
                "event_ref": "event:" + uuid4().hex,
                "evidence_refs": ["e"],
                "mode": mode,
                "expected_generation": generation,
                **({"cursor_ref": "fixture-cursor"} if mode == "REFLECTIVE" else {}),
            },
            versions=versions,
            limits=ResourceLimits(max_model_calls=model_limit, max_cost_usd=1, max_attempts=1),
        )
        await runtime.service.start(request)
        result = await runtime.service.advance(request.agent_run_id)
        if model_limit == 1 and specialized:
            assert result["status"] == "FAILED"
            assert len(model.calls) == 1 and model.calls[0][1] is SkillSelection
            assert not await knowledge.list_active(owner)
        else:
            assert result["status"] == "COMPLETED", result
            assert len(model.calls) == (2 if specialized else 1)
            if specialized:
                assert model.calls[-1][0].specialization["task_scope"] == "knowledge-learning"
                assert not model.calls[-1][0].specialization["evaluator"]
            else:
                assert model.calls[-1][0].specialization is None
            assert len(await knowledge.list_active(owner)) == 1
            await runtime.service.advance(request.agent_run_id)
            assert len(model.calls) == (2 if specialized else 1)
        await database.close()

    run(exercise())
