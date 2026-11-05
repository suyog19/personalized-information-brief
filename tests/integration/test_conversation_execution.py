"""Actual PostgreSQL/Runtime/API plumbing with synthetic semantics, never live quality."""

import json
import os

import pytest

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.conversations import PostgresConversations
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.brief_evidence import BriefEvidenceAccess
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.conversations import (
    ConversationApplicationService,
    OpenConversation,
    SubmitConversation,
)
from pib.bootstrap.conversation_execution import (
    ConversationExecution,
    ConversationRuntimeDispatcher,
    conversation_versions,
)
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.conversation import AnswerReview, ConversationProposal
from pib.core.errors import ErrorCategory
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail
from tests.integration.test_conversations import fixture as parent_fixture
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.phase7_support import Fence

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


class SyntheticFinance:
    def __init__(self):
        self.admitted = set()
        self.completed = set()

    async def admit(self, principal, turn_ref, mode):
        self.admitted.add(turn_ref)

    async def check(self, principal, turn_ref):
        assert turn_ref in self.admitted

    async def complete(self, principal, turn_ref):
        self.completed.add(turn_ref)

    async def settled(self, principal, turn_ref):
        return turn_ref in self.completed


class SyntheticPrivacy:
    async def permit_task_output(self, principal, text):
        return True


class BriefRights:
    allowed = True

    async def revalidate_brief(self, brief):
        if not self.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED")

    async def revalidate_evidence(self, principal, run_ref):
        if not self.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED")


class Telemetry:
    def emit(self, event):
        pass


class ConversationFixtureModel:
    def __init__(self, verdict="ACCEPT"):
        self.verdict = verdict
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append(request.operation_ref)
        value = json.loads(request.input_json)
        if output_type is ConversationProposal:
            manifest = value["authorized_context"]["manifest"]
            evidence = next(
                (
                    e["entry_ref"]
                    for e in manifest["entries"]
                    if e["information_class"] == "RESEARCH_EVIDENCE"
                ),
                None,
            )
            output = {
                "context_fingerprint": value["context_fingerprint"],
                "handoffs": [],
                "outcomes": [
                    {
                        # Proposal-local model IDs are narrative to privacy checks.
                        # Do not copy an opaque application's random digit runs.
                        "outcome_ref": "answer:fixture",
                        "kind": "ANSWER",
                        "origin_refs": [manifest["turn_ref"]],
                        "text": "Synthetic supported explanation.",
                        "claims": [
                            {
                                "claim": "Synthetic supported explanation.",
                                "evidence_refs": [evidence],
                                "counterevidence_refs": [],
                                "qualifications": [],
                            }
                        ],
                        "handoff_refs": [],
                        "depends_on": [],
                        "limitations": [],
                        "unresolved": [],
                    }
                ],
            }
            if evidence is None:
                output["outcomes"][0].update(
                    {
                        "kind": "WITHHOLDING",
                        "claims": [],
                        "text": "Original inspected passages are unavailable.",
                    }
                )
        elif output_type is AnswerReview:
            output = {
                "input_fingerprint": value["input_fingerprint"],
                "verdict": self.verdict,
                "objections": [],
                "required_qualifications": [],
            }
        else:
            raise AssertionError("unexpected synthetic model operation")
        return ModelResponse(
            output=output,
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0),
        )


async def prepared(verdict="ACCEPT", *, public_research=False):
    db, owner, repository, fence, briefs = await parent_fixture(public_research=public_research)
    rights = BriefRights()
    application = ConversationApplicationService(
        repository,
        BriefApplicationService(PostgresTrackingRepository(db), briefs, RetentionPolicy(), rights),
        Fence(),
    )
    application.evidence = BriefEvidenceAccess(
        PostgresResearchSessions(db), rights, RetentionPolicy()
    )
    application.canonical = PostgresCanonicalIntentRepository(db)
    model, finance = ConversationFixtureModel(verdict), SyntheticFinance()
    versions = conversation_versions(deployed_versions("fixture", "fixture"))
    operations = PostgresRuntimeRepository(db, versions)
    execution = ConversationExecution(
        application,
        model,
        Telemetry(),
        operations,
        SyntheticPrivacy(),
        finance,
        input_price=0,
        output_price=0,
    )
    runtime = RuntimeService(
        repository=operations,
        execution=execution,
        authorization=RetentionPolicy(),
        telemetry=Telemetry(),
    )
    application.dispatcher = ConversationRuntimeDispatcher(
        application,
        runtime,
        versions,
        ResourceLimits(max_attempts=1, max_model_calls=8, max_output_tokens=4000),
        finance,
    )
    return application, owner, fence, model, runtime, rights, finance


def test_reviewed_answer_continuity_replay_and_reload_use_durable_operations():
    async def exercise():
        app, owner, fence, model, runtime, _, finance = await prepared()
        thread = await app.create(
            owner, fence.tracking_ref, fence.brief_ref, OpenConversation(idempotency_key="open")
        )
        command = SubmitConversation(
            idempotency_key="one", expected_revision=0, expression="Explain this finding"
        )
        queued = await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], command)
        turn = queued["turns"][0]
        work = await app.repository.execution(owner, turn["id"])
        assert not turn["responses"] and turn["state"] == "ADMITTED"
        result = await runtime.advance(work["run_ref"])
        assert result["status"] == "COMPLETED"
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        assert view["turns"][0]["responses"][0]["text"] == "Synthetic supported explanation."
        await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], command)
        await runtime.advance(work["run_ref"])
        assert len(model.calls) == 2
        second = SubmitConversation(
            idempotency_key="two",
            expected_revision=view["revision"],
            expression="What does that mean?",
        )
        queued = await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], second)
        second_ref = queued["turns"][-1]["id"]
        await runtime.advance((await app.repository.execution(owner, second_ref))["run_ref"])
        snapshot = await app.repository.artifact(owner, second_ref, "CONTEXT")
        assert any(
            e["information_class"] == "CONVERSATION" for e in snapshot["manifest"]["entries"]
        )
        assert len(model.calls) == 4 and len(finance.completed) == 2
        app.repository = PostgresConversations(app.repository.database)
        assert (
            len((await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"]))["turns"])
            == 2
        )

    run(exercise())


def test_independent_rejection_withholds_text_and_revoked_rights_deny_history():
    async def exercise():
        app, owner, fence, model, runtime, rights, _ = await prepared("REJECT")
        thread = await app.create(
            owner, fence.tracking_ref, fence.brief_ref, OpenConversation(idempotency_key="open")
        )
        queued = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(idempotency_key="one", expected_revision=0, expression="Explain"),
        )
        work = await app.repository.execution(owner, queued["turns"][0]["id"])
        result = await runtime.advance(work["run_ref"])
        assert result["status"] == "COMPLETED"
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        completion = await app.repository.artifact(owner, queued["turns"][0]["id"], "RESPONSE")
        assert completion is not None and len(completion["reviews"]) == 1
        assert next(iter(completion["reviews"].values()))["verdict"] == "REJECT"
        assert not view["turns"][0]["responses"]
        assert len(model.calls) == 2
        rights.allowed = False
        from pib.application.models import ProductError

        with pytest.raises(ProductError):
            await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])

    run(exercise())
