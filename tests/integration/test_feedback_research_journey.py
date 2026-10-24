"""Synthetic semantic outputs through both real production Runtime/application paths."""

import json
import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.evidence import PostgresConversationRepository
from pib.adapters.postgres.personal_research import PostgresPersonalResearch
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.personalization import AuthorizedPersonalization
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.research_execution import research_versions
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from tests.capability_support import set_capabilities
from tests.integration.test_feedback_learning import (
    Authority,
    LearningWire,
    TaskPrivacy,
    captured,
    runtime_for,
)
from tests.integration.test_research_storage import run, setup
from tests.runtime.integrated_research_support import application, install
from tests.runtime.support import TestRestoreFence

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


@pytest.mark.parametrize("personalization_on", [True, False])
def test_feedback_commit_restart_future_research_and_off_probe(personalization_on):
    async def exercise():
        db, owner, knowledge, feedback, _, feedback_sources, _ = await captured()
        learner_model = LearningWire()
        learning_runtime, learning = await runtime_for(db, feedback_sources, learner_model)
        _, event = await learning.consider(owner, feedback.feedback_ref, 0)
        assert (await learning_runtime.advance(event))["status"] == "COMPLETED"
        learned = await knowledge.list_active(owner)
        assert len(learned) == 1 and "primary studies" in learned[0].prose
        if not personalization_on:
            await knowledge.set_controls(owner, learning=True, personalization=False)
        values = await setup(principal=owner)
        _, _, tracking, _, record, _, _, _, _ = values
        latest = record.start.input["latest_user_input"]
        await PostgresConversationRepository(db).append(
            owner,
            ConversationEvidence(
                evidence_ref=latest["evidence_ref"],
                conversation_id=record.start.input["conversation_id"],
                role="user",
                original_expression=latest["original_expression"],
            ),
        )
        await set_capabilities(db, enable_brief_composition=True, enable_personalized_research=True)
        app, research, original_program = application(DSN, "brief-supported")
        app.runtime.service.authorization = Authority()
        await app.runtime.service.start(record.start)
        program = original_program.model_copy(
            update={
                "program_ref": "feedback-research-fixture:" + uuid4().hex,
                "personalization_approval_ref": "UNPAID_CONTROL_ONLY",
            }
        )
        await install(app, program)
        versions = research_versions(program)
        registered = app.runtime.execution_services[research.versions.agent_definition]
        execution = registered.execution
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(knowledge, TaskPrivacy()),
            Authority(),
            TestRestoreFence(),
            TrackingTaskScope(tracking),
            source_access=feedback_sources,
        )
        personal = AuthorizedPersonalization(capability)
        state = PostgresPersonalResearch(db, personal)
        research.sessions.private_context_check = state.authorized_check
        execution.personalization, execution.personal_state = personal, state
        execution.privacy, execution.authorization = TaskPrivacy(), Authority()
        calls, provider = [], execution.model

        class RecordingProvider:
            async def generate(self, request, output_type):
                calls.append(request)
                return await provider.generate(request, output_type)

        execution.model = RecordingProvider()
        runtime = RuntimeService(
            repository=PostgresRuntimeRepository(db, versions),
            execution=execution,
            authorization=Authority(),
            telemetry=app.telemetry,
        )
        execution.operations = runtime.repository
        research.program, research.versions, research.authorization = program, versions, Authority()
        # Exercise the real Runtime locally; Dapr transport has its separate suite.
        research.orchestrator = ApplicationOrchestrator(runtime, versions)
        launched = await research.start(owner, record.id, record.edit_token)
        launch = await research.sessions.launch(owner, launched["run_id"])
        for _ in range(12):
            result = await runtime.advance(launch.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                break
        assert result["status"] == "COMPLETED", result
        requests = [json.loads(r.input_json) for r in calls if r.operation_ref.endswith(":decide")]
        assert requests
        for request in requests:
            narratives = request.get("advisory", {}).get("narratives", [])
            assert bool(narratives) is personalization_on
            if personalization_on:
                assert narratives[0]["prose"] == learned[0].prose
            assert request["intent"]["semantic_payload"]
        checkpoint = await runtime.repository.get(owner, launch.start.agent_run_id)
        if personalization_on:
            assert not {"history", "candidates", "objections"} & checkpoint.working_state.keys()
        else:
            # Consent OFF uses ordinary research, without a personal binding.
            assert "personal_context_fingerprint" not in checkpoint.working_state
        assert learned[0].prose not in checkpoint.model_dump_json()
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert bool(completion.review.personalization_context_fingerprint) is personalization_on
        assert len(await research.briefs.repository.list(owner, record.id)) == 1
        assert len(learner_model.calls) == 2

    run(exercise())
