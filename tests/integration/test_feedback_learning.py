"""Disposable PostgreSQL feedback provenance and durable positive learning controls."""

import json
import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from psycopg import sql

from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.services.briefs import BriefApplicationService
from pib.bootstrap.feedback_learning import FeedbackLearning, FeedbackSources
from pib.bootstrap.knowledge_execution import KnowledgeLearningExecution
from pib.bootstrap.user_understanding import semantic_learning_versions
from pib.core.attention import AttentionFeedback
from pib.core.feedback import FeedbackReview
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from tests.integration.test_final_briefs import prepared
from tests.integration.test_research_storage import run
from tests.runtime.support import TestLearningPrivacy, TestRestoreFence
from tests.unit.test_knowledge_learning_agent import output

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"),
    reason="disposable PostgreSQL required",
)


class Authority:
    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=True, policy_version="disposable-fixture", reason_code="FIXTURE_ONLY"
        )


class TaskPrivacy(TestLearningPrivacy):
    async def permit_task_output(self, principal, text):
        return True


class Sanitize:
    async def sanitize_feedback(self, principal, evidence, purpose):
        return evidence.original_expression

    async def sanitize(self, principal, evidence):
        return evidence.original_expression


class Rights:
    async def revalidate_brief(self, brief):
        pass


class LearningWire:
    def __init__(self, *, veto=False, during=None):
        self.calls, self.veto, self.during = [], veto, during

    async def generate(self, request, output_type):
        self.calls.append(request)
        data = json.loads(request.input_json)
        if output_type is FeedbackReview:
            value = {
                "verdict": "REJECT" if self.veto else "ACCEPT",
                "input_fingerprint": data["input_fingerprint"],
                "objections": [],
            }
        else:
            ref = data["evidence"][0]["ref"]
            value = output()
            value["changes"][0]["supporting_evidence_refs"] = [ref]
            value["changes"][0]["proposed_narratives"][0].update(
                prose="For this subject's future reports, the user prefers primary studies.",
                applicability="Advisory source priority for this intent, never an exclusion.",
                evidence_refs=[ref],
            )
            if self.during:
                await self.during()
        return ModelResponse(
            output=value,
            provider="fixture",
            model="unpaid",
            usage=ModelUsage(input_tokens=100, output_tokens=100, cost_usd=0),
        )


async def captured(learning=True, adaptation=True):
    values, sessions, intent, completion, composition, repository = await prepared()
    db, owner, tracking, _, record, admission, _, _, _ = values
    await sessions.finish(owner, admission.run_ref, intent, completion, composition)
    brief = (await repository.list(owner, record.id))[0]
    knowledge = PostgresUserKnowledgeRepository(db)
    await knowledge.set_controls(owner, learning=learning, personalization=True)
    feedback = AttentionFeedback(
        feedback_ref="atf_" + uuid4().hex,
        brief_ref=brief.brief_ref,
        scope="INTENT",
        kind="USEFULNESS",
        expression="For this subject's future reports, prefer primary studies.",
        recorded_at=datetime.now(UTC),
    )
    attention = PostgresAttentionRepository(db)
    from tests.capability_support import set_capabilities

    await set_capabilities(db, enable_feedback_adaptation=adaptation)
    await attention.feedback(owner, feedback)
    sources = FeedbackSources(
        db,
        BriefApplicationService(
            tracking,
            repository,
            Authority(),
            Rights(),
        ),
        Sanitize(),
        TestRestoreFence(),
        Authority(),
    )
    return db, owner, knowledge, feedback, attention, sources, brief


async def runtime_for(db, sources, model):
    versions = semantic_learning_versions("fixture", "unpaid").model_copy(
        update={
            "capability_versions": {"knowledge": "uup-v0.1", "feedback-learning-review": "v0.1"},
        }
    )
    runtime = RuntimeService(
        repository=PostgresFeedbackRuntimeRepository(db, versions),
        execution=KnowledgeLearningExecution(
            db,
            None,
            TestLearningPrivacy(),
            TestRestoreFence(),
            Authority(),
            PostgresTelemetry(db.dsn),
            model,
            0.0000004,
            0.0000016,
            feedback_source_check=sources.check_evidence,
        ),
        authorization=Authority(),
        telemetry=PostgresTelemetry(db.dsn),
    )
    runtime.execution.feedback_contexts = sources.learning_contexts
    return runtime, FeedbackLearning(
        sources,
        runtime,
        versions,
        ResourceLimits(
            max_model_calls=2,
            max_attempts=1,
            max_cost_usd=1,
            max_output_tokens=2500,
        ),
    )


@pytest.mark.parametrize("veto", [False, True])
def test_positive_durable_feedback_learning_review_replay_and_readback(veto):
    async def exercise():
        db, owner, knowledge, feedback, _, sources, brief = await captured()
        model = LearningWire(veto=veto)
        runtime, learning = await runtime_for(db, sources, model)
        status, event = await learning.consider(owner, feedback.feedback_ref, 0)
        assert status == "DISPATCHED"
        assert len(await knowledge.list_active(owner)) == 0
        assert (await runtime.advance(event))["status"] == "COMPLETED"
        narratives = await PostgresUserKnowledgeRepository(db).list_active(owner)
        assert len(narratives) == (0 if veto else 1)
        assert len(model.calls) == 2
        if not veto:
            assert "primary studies" in narratives[0].prose
            assert narratives[0].basis == "EXPLICIT"
            assert narratives[0].evidence_refs[0].startswith("feedback-learning:")
            assert await learning.consider(owner, feedback.feedback_ref, 0) == ("COMMITTED", event)
            assert (await runtime.advance(event))["status"] == "COMPLETED"
            assert len(model.calls) == 2
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT e.expires_at<=b.expires_at AS bounded FROM pii.learning_evidence e "
                    "JOIN pii.final_briefs b ON b.owner_scope=e.owner_scope "
                    "WHERE e.owner_scope=%s AND e.source_ref=%s AND b.brief_ref=%s",
                    (owner_scope(owner), feedback.feedback_ref, brief.brief_ref),
                )
            ).fetchone()
            assert row["bounded"]

    run(exercise())


def test_off_at_capture_cannot_be_backfilled_or_retry_reclassified_after_on():
    async def exercise():
        db, owner, knowledge, feedback, attention, sources, _ = await captured(False)
        await knowledge.set_controls(owner, learning=True, personalization=True)
        await attention.feedback(owner, feedback)
        with pytest.raises(KnowledgeDenied):
            await sources.load(owner, feedback.feedback_ref, learning=True)
        assert not await knowledge.list_active(owner)

    run(exercise())


def test_foreign_wrong_kind_and_deleted_feedback_cannot_admit_evidence():
    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured()
        for principal, ref in [
            (Principal(user_id="foreign"), feedback.feedback_ref),
            (owner, "narrative:wrong-kind"),
            (owner, "atf_unavailable"),
        ]:
            with pytest.raises(KnowledgeDenied):
                await sources.load(principal, ref, learning=True)
        await knowledge.clear_all(owner)
        with pytest.raises(KnowledgeDenied):
            await sources.load(owner, feedback.feedback_ref, learning=True)
        with pytest.raises(KnowledgeDenied):
            await PostgresLearningEvidence(db).append(
                owner,
                ref="fresh-relearn",
                sanitized_excerpt="Old preference",
                source_ref=feedback.feedback_ref,
                expected_generation=await knowledge.generation(owner),
                source_occurred_at=feedback.recorded_at,
            )

    run(exercise())


def test_deletion_during_learner_prevents_review_commit_and_relearning():
    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured()

        async def deleting():
            await knowledge.clear_all(owner)

        model = LearningWire(during=deleting)
        runtime, learning = await runtime_for(db, sources, model)
        _, event = await learning.consider(owner, feedback.feedback_ref, 0)
        result = await runtime.advance(event)
        assert result["status"] in {"COMPLETED", "FAILED"}
        assert not await knowledge.list_active(owner)
        assert len(model.calls) == 1
        assert await learning.consider(owner, feedback.feedback_ref, 0) == ("DENIED", event)
        assert len(model.calls) == 1

    run(exercise())


def test_restricted_application_role_can_capture_origin_atomically():
    class AppDatabase(Database):
        @asynccontextmanager
        async def transaction(self):
            async with super().transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_app")
                yield cx

    async def exercise():
        db, owner, _, feedback, _, _, _ = await captured()
        # Reproduce infra/postgres/init.sh baseline privileges only for pre-C5 tables.
        # New C5 table grants must come from their migrations, not this fixture.
        async with db.transaction() as cx:
            await cx.execute("GRANT USAGE ON SCHEMA pii TO pii_app")
            tables = await (
                await cx.execute(
                    "SELECT tablename FROM pg_tables WHERE schemaname='pii' "
                    "AND tablename NOT LIKE 'feedback_%' "
                    "AND tablename NOT LIKE 'personal_research_%'",
                )
            ).fetchall()
            for row in tables:
                await cx.execute(
                    sql.SQL("GRANT SELECT,INSERT,UPDATE,DELETE ON pii.{} TO pii_app").format(
                        sql.Identifier(row["tablename"])
                    )
                )
        application = PostgresAttentionRepository(AppDatabase(db.dsn))
        other = feedback.model_copy(update={"feedback_ref": "atf_" + uuid4().hex})
        await application.feedback(owner, other)
        await application.feedback(owner, other)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.feedback_learning_origins "
                    "WHERE owner_scope=%s AND feedback_ref=%s",
                    (owner_scope(owner), other.feedback_ref),
                )
            ).fetchone()
            assert row["total"] == 1

    run(exercise())


@pytest.mark.parametrize("inherited_feedback", [False, True])
def test_inherited_origin_fences_without_expiring_ordinary_memory(inherited_feedback):
    from pib.memory.knowledge_changes import KnowledgeChange
    from pib.memory.user_knowledge import Narrative
    from pib.runtime.models import StartRequest

    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured()
        if inherited_feedback:
            runtime, learning = await runtime_for(db, sources, LearningWire())
            _, first = await learning.consider(owner, feedback.feedback_ref, 0)
            assert (await runtime.advance(first))["status"] == "COMPLETED"
        else:
            # An accepted ordinary narrative can outlive its original excerpt.
            await PostgresLearningEvidence(db).append(
                owner,
                ref="ordinary-excerpt-no-longer-retained",
                sanitized_excerpt="Prefers concise prose.",
                source_ref="synthetic",
                expected_generation=await knowledge.generation(owner),
            )
            await knowledge.commit_batch(
                owner,
                changes=(
                    KnowledgeChange(
                        "CREATE",
                        proposed=(
                            Narrative(
                                "old-ordinary",
                                1,
                                "Prefers concise prose.",
                                "EXPLICIT",
                                evidence_refs=("ordinary-excerpt-no-longer-retained",),
                            ),
                        ),
                    ),
                ),
                expected_generation=await knowledge.generation(owner),
                idempotency_key="ordinary",
            )
        if not inherited_feedback:
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
                await cx.execute(
                    "DELETE FROM pii.learning_evidence WHERE owner_scope=%s AND evidence_ref=%s",
                    (owner_scope(owner), "ordinary-excerpt-no-longer-retained"),
                )
        generation = await knowledge.generation(owner)
        evidence = PostgresLearningEvidence(db)
        await evidence.append(
            owner,
            ref="new-ordinary",
            sanitized_excerpt="Use concise prose.",
            source_ref="synthetic",
            expected_generation=generation,
        )

        class NoChange(LearningWire):
            async def generate(self, request, output_type):
                response = await super().generate(request, output_type)
                if output_type is not FeedbackReview:
                    value = response.output.copy()
                    value.update(assessment="NO_CHANGE", changes=[])
                    if inherited_feedback:
                        async with db.transaction() as cx:
                            await cx.execute(
                                "INSERT INTO pii.evidence_revocations "
                                "(owner_scope,evidence_ref,kind) "
                                "VALUES (%s,%s,'synthetic source loss')",
                                (owner_scope(owner), feedback.feedback_ref),
                            )
                    return response.model_copy(update={"output": value})
                return response

        model = NoChange()
        runtime, learning = await runtime_for(db, sources, model)
        event = "ordinary:" + uuid4().hex
        await runtime.start(
            StartRequest(
                agent_run_id=event,
                principal=owner,
                agent_definition="knowledge-learning-v0.1",
                idempotency_key="start",
                versions=learning.versions,
                limits=learning.limits,
                input={
                    "event_ref": event,
                    "mode": "IMMEDIATE",
                    "expected_generation": generation,
                    "evidence_refs": ["new-ordinary"],
                },
            )
        )
        assert (await runtime.advance(event))["status"] == "COMPLETED"
        assert len(model.calls) == 1
        async with db.transaction() as cx:
            dependencies = await (
                await cx.execute(
                    "SELECT * FROM pii.feedback_private_dependencies WHERE run_id=%s",
                    (event,),
                )
            ).fetchall()
            assert bool(dependencies) is inherited_feedback
            if inherited_feedback:
                assert dependencies[0]["feedback_ref"] == feedback.feedback_ref
                assert dependencies[0]["generation"] == generation
                # Even a late write after the application callback cannot retain raw data.
                await cx.execute(
                    "UPDATE pii.operations SET record=jsonb_set(record,'{result}',"
                    "'{\"late_private_output\":true}'::jsonb) WHERE run_id=%s",
                    (event,),
                )
                rows = await (
                    await cx.execute(
                        "SELECT record->'result' AS result FROM pii.operations WHERE run_id=%s",
                        (event,),
                    )
                ).fetchall()
                assert rows and all(row["result"] is None for row in rows)
        if not inherited_feedback:
            assert (
                await evidence.outcome(
                    owner,
                    event,
                    __import__("pib.runtime.policy", fromlist=["fingerprint"]).fingerprint(
                        [event, ("new-ordinary",), "IMMEDIATE", generation]
                    ),
                )
                == "NO_CHANGE"
            )
            assert len(await knowledge.list_active(owner)) == 1

    run(exercise())
