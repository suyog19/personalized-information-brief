"""Focused child executable control paths on isolated PostgreSQL; synthetic semantics."""

import json
import os
from datetime import UTC

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.services.conversations import OpenConversation, SubmitConversation
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.focused_investigations import FocusedInvestigations, focused_versions
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.core.conversation import ConversationProposal
from pib.core.errors import PortError
from pib.runtime.execution import RuntimeService
from pib.runtime.policy import fingerprint
from tests.integration.test_conversation_execution import SyntheticPrivacy, Telemetry, prepared
from tests.integration.test_integrated_research_storage import program
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.runtime.integrated_research_support import ResearchModel, RightsTools

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


class InvestigationModel:
    def __init__(self, base):
        self.base = base

    async def generate(self, request, output_type):
        response = await self.base.generate(request, output_type)
        if output_type is ConversationProposal:
            value = json.loads(request.input_json)
            ref = value["authorized_context"]["manifest"]["turn_ref"]
            response = response.model_copy(
                update={
                    "output": {
                        "context_fingerprint": value["context_fingerprint"],
                        "outcomes": [],
                        "handoffs": [
                            {
                                # Model-local IDs are narrative to privacy checks;
                                # retain the admitted turn only in its origin field.
                                "proposal_ref": "child:fixture",
                                "capability": "FOCUSED_INVESTIGATION",
                                "original_turn_ref": ref,
                                "objective": "What is the measured result?",
                                "uncertainty": None,
                                "depends_on": [],
                                "question_time_scope": "CURRENT",
                            }
                        ],
                    }
                }
            )
        return response


class Routes:
    def __init__(self, services):
        self.services = services

    async def start(self, request):
        return await self.services[request.agent_definition].start(request)

    async def status(self, request):
        for service in self.services.values():
            try:
                record = await service.repository.get(request.principal, request.agent_run_id)
            except PortError:
                continue
            if record is not None:
                return await service.status(request)
        raise AssertionError("unregistered runtime")

    async def cancel(self, request):
        for service in self.services.values():
            try:
                record = await service.repository.get(request.principal, request.agent_run_id)
            except PortError:
                continue
            if record is not None:
                return await service.cancel(request)
        raise AssertionError("unregistered runtime")


async def focused_fixture(bounded=False, *, public_research=False):
    app, owner, fence, model, runtime, rights, finance = await prepared(
        public_research=public_research
    )
    db = app.repository.database
    approved = program()
    if bounded:
        approved = approved.model_copy(
            update={
                "limits": approved.limits.model_copy(
                    update={
                        "max_model_calls": 4,
                        "max_steps": 4,
                        "max_tool_calls": 1,
                        "max_output_tokens": 2048,
                        "max_attempts": 1,
                    }
                )
            }
        )
    async with db.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.research_programs VALUES(%s,%s,%s)",
            (
                approved.program_ref,
                fingerprint(approved.model_dump(mode="json")),
                Jsonb(approved.model_dump(mode="json")),
            ),
        )
    sessions = PostgresResearchSessions(db)

    class PublicFixtureTools(RightsTools):
        async def execute(self, request):
            response = await super().execute(request)
            if request.tool_name == "research.inspect":
                # Synthetic operator-admitted PUBLIC provenance; no live provider.
                response = response.model_copy(
                    update={
                        "content": {
                            **response.content,
                            "acquisition_origin": "INDEPENDENT_ORIGINAL",
                            "license_url": "https://source.example/license",
                        }
                    }
                )
            return response

    tools = (PublicFixtureTools if public_research else RightsTools)(db, sessions, "source-only")
    versions = focused_versions(research_versions(approved))
    routes = Routes({runtime.repository.deployed_versions.agent_definition: runtime})
    research = ResearchApplicationService(
        tracking=PostgresTrackingRepository(db),
        canonical=PostgresCanonicalIntentRepository(db),
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(routes, versions),
        authorization=RetentionPolicy(),
        rights=tools,
        program=approved,
        versions=versions,
    )
    children = FocusedInvestigations(db, app, research, routes, versions, finance)
    app.investigations = children
    runtime.execution.handoffs = children
    runtime.execution.model = InvestigationModel(model)
    app.dispatcher.runtime = routes
    operations = PostgresRuntimeRepository(db, versions)
    child_runtime = RuntimeService(
        repository=operations,
        authorization=RetentionPolicy(),
        telemetry=Telemetry(),
        execution=ResearchExecution(
            model=ResearchModel(db, "source-only"),
            operations=operations,
            sessions=sessions,
            artifacts=sessions.artifacts,
            canonical=PostgresCanonicalIntentRepository(db),
            authorization=RetentionPolicy(),
            tools=tools,
            telemetry=Telemetry(),
            privacy=SyntheticPrivacy(),
            focused_check=children.check,
        ),
    )
    routes.services[versions.agent_definition] = child_runtime
    return app, owner, fence, runtime, child_runtime, children, finance


async def start_child(app, owner, fence, runtime):
    thread = await app.create(
        owner, fence.tracking_ref, fence.brief_ref, OpenConversation(idempotency_key="open")
    )
    command = SubmitConversation(
        idempotency_key="investigate",
        expected_revision=0,
        expression="Investigate the measured result",
        mode="INVESTIGATE",
    )
    queued = await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], command)
    turn = queued["turns"][0]["id"]
    state = await runtime.advance((await app.repository.execution(owner, turn))["run_ref"])
    assert state["status"] == "COMPLETED", state
    view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
    assert view["turns"][0]["investigation"]["state"] in {"PENDING", "RUNNING", "CREATED"}
    return thread, turn, view["turns"][0]["investigation"]["id"], command


def test_child_exact_question_research_review_and_conversation_result_without_parent_effects():
    async def exercise():
        app, owner, fence, runtime, child_runtime, children, finance = await focused_fixture()
        thread, turn, ref, command = await start_child(app, owner, fence, runtime)
        assert turn not in finance.completed
        launch = await children.sessions.launch(owner, ref)
        assert launch.focused_scope.exact_question == "What is the measured result?"
        assert (
            launch.admission.focused_scope_fingerprint == launch.focused_scope.evaluator_fingerprint
        )
        for _ in range(6):
            result = await child_runtime.advance(launch.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED"}:
                break
        assert result["status"] == "COMPLETED", result
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        child = view["turns"][0]["investigation"]
        assert (
            child["state"] == "COMPLETED" and child["findings"][0]["text"] == "Measured result 42."
        )
        assert turn in finance.completed
        completion = await children.sessions.completion(owner, ref)
        assert completion.review.assessment_version == "independent-focused-research-review-v0.1"
        assert completion.review.sufficiency_version == "v0.1"
        assert completion.review.sufficiency is not None
        assert completion.review.investigation_fingerprint
        assert (
            completion.review.focused_scope_fingerprint
            == launch.focused_scope.evaluator_fingerprint
        )
        assert not await children.sessions.history_candidates(
            owner, fence.tracking_ref, "no-run"
        ) == (ref,)
        async with app.repository.database.transaction() as cx:
            for table in (
                "research_publications",
                "world_commits",
                "final_briefs",
                "brief_compositions",
            ):
                found = await (
                    await cx.execute(
                        f"SELECT 1 FROM pii.{table} WHERE owner_scope=%s AND run_ref=%s",
                        (owner_scope(owner), ref),
                    )
                ).fetchone()
                assert found is None, table
        await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], command)
        assert (await children.sessions.launch(owner, ref)) == launch
        # Later contextual question admits the child's inspected observations, not answer prose.
        runtime.execution.model = runtime.execution.model.base
        later = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="later",
                expected_revision=view["revision"],
                expression="Explain that investigated result",
            ),
        )
        later_ref = later["turns"][-1]["id"]
        context = await app.context(owner, later_ref)
        assert any(
            ref in e.dependency_refs and e.information_class == "RESEARCH_EVIDENCE"
            for e in context.manifest.entries
        )

    run(exercise())


def test_cancel_pending_child_fences_its_runtime_and_future_dispatch():
    async def exercise():
        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture()
        thread, turn, ref, _ = await start_child(app, owner, fence, runtime)
        await app.dispatcher.cancel(owner, turn)
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        assert view["turns"][0]["investigation"]["state"] == "CANCELLED"
        result = await child_runtime.advance("focused-runtime:" + ref)
        assert result["status"] == "CANCELLED"

    run(exercise())


def test_completed_child_lease_uses_final_permits_after_pending_read():
    async def exercise():
        from datetime import datetime, timedelta

        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture()
        thread, turn, ref, _ = await start_child(app, owner, fence, runtime)
        launch = await children.sessions.launch(owner, ref)
        for _ in range(6):
            result = await child_runtime.advance(launch.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED"}:
                break
        assert result["status"] == "COMPLETED"
        original = children.sessions.permits
        expires = datetime.now(UTC) + timedelta(seconds=4)
        reads = 0

        async def permits(principal, run_ref):
            nonlocal reads
            reads += 1
            actual = await original(principal, run_ref)
            # Simulate completion becoming visible after a pending permit read.
            if reads == 1:
                return ()
            return tuple(p.model_copy(update={"expires_at": expires}) for p in actual)

        children.sessions.permits = permits
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        child = view["turns"][0]["investigation"]
        assert child["findings"] and datetime.fromisoformat(child["valid_until"]) <= expires
        assert datetime.fromisoformat(view["valid_until"]) <= expires

    run(exercise())


@pytest.mark.parametrize("historical_authorized", [False, True])
def test_old_brief_uses_historical_canonical_with_separate_current_fence(historical_authorized):
    async def exercise():
        from pib.core.canonicalization import CanonicalIntent

        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture()
        db = app.repository.database
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT body,conversation_id FROM pii.canonical_versions "
                    "WHERE owner_scope=%s AND version=1",
                    (owner_scope(owner),),
                )
            ).fetchone()
            canonical = CanonicalIntent.model_validate(row["body"])
            current = canonical.model_copy(update={"version": 2})
            await cx.execute(
                "INSERT INTO pii.canonical_versions VALUES(%s,%s,2,%s)",
                (
                    owner_scope(owner),
                    row["conversation_id"],
                    Jsonb(current.model_dump(mode="json")),
                ),
            )
            await cx.execute(
                "UPDATE pii.canonical_heads SET version=2 WHERE owner_scope=%s",
                (owner_scope(owner),),
            )
            await cx.execute(
                "UPDATE pii.tracking SET "
                "record=jsonb_set(record,'{canonical_version}','2') "
                "WHERE owner_scope=%s AND id=%s",
                (owner_scope(owner), fence.tracking_ref),
            )
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="historical"),
        )
        assert thread["historical"] is True
        queued = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="older",
                expected_revision=0,
                expression="Investigate this older brief",
                mode="INVESTIGATE",
                historical_authorized=historical_authorized,
            ),
        )
        ref = queued["turns"][0]["id"]
        assert (await runtime.advance((await app.repository.execution(owner, ref))["run_ref"]))[
            "status"
        ] == "COMPLETED"
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        if not historical_authorized:
            assert view["turns"][0]["effects"][0]["status"] == "DENIED"
            assert view["turns"][0]["investigation"] is None
            return
        child_ref = view["turns"][0]["investigation"]["id"]
        launch = await children.sessions.launch(owner, child_ref)
        assert launch.admission.intent.canonical_version == 1
        assert launch.focused_scope.fence.current_intent.canonical_version == 2
        assert launch.focused_scope.authorization_mode == "EXPLICIT_HISTORICAL_BRIEF"
        for _ in range(6):
            result = await child_runtime.advance(launch.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED"}:
                break
        assert result["status"] == "COMPLETED"
        assert (await children.project(owner, ref))["state"] == "COMPLETED"
        # Later edit fences the child; no silent rebase to version 2.
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,'{edit_token}','\"changed\"') "
                "WHERE owner_scope=%s AND id=%s",
                (owner_scope(owner), fence.tracking_ref),
            )
        with pytest.raises(PortError):
            await children.sessions.launch(owner, child_ref)

    run(exercise())


def test_child_revocation_blocks_transitive_assistant_history_but_keeps_independent_turns():
    async def exercise():
        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture()
        thread, turn, ref, _ = await start_child(app, owner, fence, runtime)
        launch = await children.sessions.launch(owner, ref)
        for _ in range(6):
            result = await child_runtime.advance(launch.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED"}:
                break
        assert result["status"] == "COMPLETED"
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        runtime.execution.model = runtime.execution.model.base
        later = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="child-followup",
                expected_revision=view["revision"],
                expression="Explain that child finding",
            ),
        )
        b = later["turns"][-1]["id"]
        assert (await runtime.advance((await app.repository.execution(owner, b))["run_ref"]))[
            "status"
        ] == "COMPLETED"
        saved = await app.repository.artifact(owner, b, "RESPONSE")
        assert any(ref in entry["dependency_refs"] for entry in saved["manifest"]["entries"])
        original = children.research.rights.revalidate_evidence

        async def revoked(principal, run_ref):
            if run_ref == ref:
                from pib.core.errors import ErrorCategory
                from pib.runtime.policy import fail

                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_CHILD_RIGHTS_REVOKED")
            await original(principal, run_ref)

        children.research.rights.revalidate_evidence = revoked
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        assert (
            view["turns"][0]["expression"]
            and view["turns"][0]["investigation"]["state"] == "UNAVAILABLE"
        )
        assert not view["turns"][1]["responses"]
        latest = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="after-revocation",
                expected_revision=view["revision"],
                expression="Clarify what remains available",
            ),
        )
        context = await app.context(owner, latest["turns"][-1]["id"])
        assert not any(
            e.source_ref == b and e.information_class == "CONVERSATION"
            for e in context.manifest.entries
        )
        assert not any(ref in e.dependency_refs for e in context.manifest.entries)
        async with app.repository.database.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            await cx.execute(
                "SELECT * FROM pii.purge_research_artifacts(%s,%s)",
                (owner_scope(owner), "child-derived-response-purge"),
            )
        children.research.rights.revalidate_evidence = original
        from pib.application.models import ProductError
        from pib.core.conversation import ContextManifest

        with pytest.raises(ProductError):
            await app.repository.artifact(owner, b, "RESPONSE")
        async with app.repository.database.transaction() as cx:
            assert (
                await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_artifacts "
                        "WHERE owner_scope=%s AND turn_ref=%s",
                        (owner_scope(owner), b),
                    )
                ).fetchone()
                is None
            )
        with pytest.raises(ProductError):
            await app.repository.store_artifact(
                owner, b, "RESPONSE", saved, ContextManifest.model_validate(saved["manifest"])
            )

    run(exercise())


def test_named_lifecycle_purge_removes_cancelled_child_scope_without_poisoning_thread():
    async def exercise():
        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture()
        thread, turn, ref, _ = await start_child(app, owner, fence, runtime)
        await app.dispatcher.cancel(owner, turn)
        async with app.repository.database.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            first = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,%s)",
                    (owner_scope(owner), "c6-controlled-purge"),
                )
            ).fetchone()
        async with app.repository.database.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            replay = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,%s)",
                    (owner_scope(owner), "c6-controlled-purge"),
                )
            ).fetchone()
        assert first == replay and first["purged_count"] >= 1
        async with app.repository.database.transaction() as cx:
            remaining = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_launches WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), ref),
                )
            ).fetchone()
        assert remaining is None
        view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
        assert (
            view["turns"][0]["expression"]
            and view["turns"][0]["investigation"]["state"] == "CANCELLED"
        )

    run(exercise())
