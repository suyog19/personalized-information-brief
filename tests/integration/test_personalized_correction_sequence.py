"""Real programme/Runtime ledgers with authored privacy/provider responses, no paid I/O."""

import json
import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy, PrivacyDecision
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.personal_research import PostgresPersonalResearch
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.personalization import AuthorizedPersonalization
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.demo_setup import DemoSettings
from pib.bootstrap.research import configured_research_capabilities
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import ErrorCategory
from pib.core.research import ResearchPublication
from pib.identity.models import Principal
from pib.model.capacity import OperationCapacity, OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.research_execution import ACADEMIC_DEMO_CORRECTION_PROFILE
from pib.runtime.policy import fail, fingerprint
from tests.capability_support import set_capabilities
from tests.integration.test_feedback_learning import Authority
from tests.integration.test_postgres_runtime import evidence
from tests.integration.test_research_storage import setup
from tests.postgres_scope import pooled, run
from tests.runtime.integrated_research_support import SequenceResearchModel, application, install
from tests.runtime.support import TestRestoreFence

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


class PrivacyScript(SequenceResearchModel):
    """Authored decisions; never a semantic-quality oracle or live model interception."""

    def __init__(self, database, mode):
        super().__init__(database, mode)
        self.privacy_calls = []
        self.privacy_mode = "permit"

    async def generate(self, request, output_type):
        if (
            issubclass(output_type, ResearchPublication)
            and self.privacy_mode == "parent-unknown-charge"
            and json.loads(request.input_json).get("correction_feedback")
        ):
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "synthetic-parent-unknown-charge")
        if output_type is PrivacyDecision:
            self.privacy_calls.append(request)
            child = request.operation_ref.endswith(":post-response:1")
            if child and self.privacy_mode == "unknown-charge":
                raise fail(ErrorCategory.MODEL_UNAVAILABLE, "synthetic-unknown-charge")
            denied = child and self.privacy_mode == "deny"
            return ModelResponse(
                output={"decision": "DENY" if denied else "PERMIT", "minimized_excerpt": ""},
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=20, output_tokens=10),
            )
        return await super().generate(request, output_type)


async def fixture(
    *,
    privacy_pin=True,
    resource=None,
    model_factory=PrivacyScript,
    goal=None,
    dapr=False,
    privacy_mode="permit",
    budget_path=None,
    attention=False,
    demo_config=None,
):
    owner = Principal(user_id="runtime-test:" + uuid4().hex)
    semantic_payload = None
    if goal:
        from tests.unit.test_canonicalization import request_data

        semantic_payload = dict(request_data()["proposal"]["semantic_payload"])
        semantic_payload.pop("revision")
        semantic_payload["goal"] = {
            "text": goal,
            "authority": "CURRENT_USER",
            "evidence_refs": ["turn:current"],
        }
    # Both fixture preparation and the real application use bounded production
    # pools on this journey's loop; source/authority/accounting checks still run.
    canonical_database = await pooled(Database(DSN))
    stored = (
        await setup(principal=owner, semantic_payload=semantic_payload, database=canonical_database)
    )[4]
    app, research, program = application(
        DSN, "brief-correction-sequence", model_factory=model_factory
    )
    await pooled(app.database)
    policy = OutputCapacityPolicy(
        privacy=OperationCapacity(max_input_bytes=56000, max_output_tokens=4096)
    )
    limits = program.limits.model_copy(update={"output_capacity_policy": policy})
    if resource == "calls":
        limits = limits.model_copy(update={"max_model_calls": 11})
    elif resource == "tokens":
        limits = limits.model_copy(update={"max_total_tokens": 150000})
    elif resource == "cost":
        limits = limits.model_copy(update={"max_cost_usd": 1})
    elif resource == "gap-guard":
        # Fresh synthetic grant with enough steps to isolate UNKNOWN feasibility.
        limits = limits.model_copy(update={"max_steps": 8})
    program = program.model_copy(
        update={
            "program_ref": "personal-sequence:" + uuid4().hex,
            "limits": limits,
            "personalization_approval_ref": "UNPAID_SYNTHETIC_CONTEXT",
        }
    )
    if resource == "programme":
        program = program.model_copy(update={"approved_budget_usd": 1.5, "uat_reserve_usd": 0.5})
    if demo_config is not None:
        program = demo_config.program
        limits = demo_config.effective_limits
        policy = limits.output_capacity_policy
        research.token_capacity = demo_config.token_capacity
        research.sessions.token_capacity = demo_config.token_capacity
        research.research_capabilities = configured_research_capabilities(demo_config)
    elif attention:
        program = program.model_copy(update={"attention_approval_ref": "UNPAID_ATTENTION_FIXTURE"})
    versions = research_versions(program)
    if demo_config is not None:
        versions = versions.model_copy(
            update={
                "capability_versions": {
                    **versions.capability_versions,
                    "research-tool-allocation": demo_config.token_capacity.tool_allocation.version,
                }
            }
        )
    versions = versions.model_copy(
        update={
            "capability_versions": {
                key: value
                for key, value in versions.capability_versions.items()
                if demo_config is not None
                or key
                not in {
                    "research-reference-repair",
                    "research-review-audit-repair",
                    "attention-meaning",
                }
            }
        }
    )
    research.program, research.versions = program, versions
    research.orchestrator.versions = versions
    service = app.runtime.execution_services[versions.agent_definition]
    service.repository.deployed_versions = versions
    execution = service.execution
    execution.model.privacy_mode = privacy_mode
    if budget_path is not None:
        from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

        # A new disposable synthetic allowance only, never an existing ledger.
        with budget_path.open("x", encoding="utf-8") as stream:
            json.dump(
                {
                    "approval_ref": "UNPAID_FIXTURE_ONLY",
                    "max_usd": (
                        1.0
                        if resource == "funded-cost"
                        else program.approved_budget_usd
                        if demo_config is not None
                        else limits.max_cost_usd
                    ),
                    "max_calls": 15 if resource == "funded-calls" else limits.max_model_calls,
                    "single_attempt_per_operation": True,
                    "calls": [],
                },
                stream,
            )
        budget_path.chmod(0o600)
        execution.model = LocalAcceptanceBudget(
            execution.model,
            budget_path,
            program.input_token_price_usd,
            program.output_token_price_usd,
            output_capacity_policy=policy,
        )
        execution.model.require_single_attempt = True
    if demo_config is None:
        execution.composition_attempts = 1
    if not dapr:
        research.orchestrator.runtime = service
    if privacy_pin:
        research.research_capabilities["versions"]["research-correction-privacy"] = "v0.1"
    else:
        research.research_capabilities["versions"].pop("research-correction-privacy", None)
    await install(app, program)
    await set_capabilities(
        app.database,
        enable_brief_composition=True,
        enable_attention_intelligence=attention,
        enable_world_knowledge=False,
        enable_personalized_research=True,
    )
    formation = PostgresRuntimeRepository(app.database, stored.start.versions)
    await formation.create(
        stored.start,
        str(stored.start.input["conversation_id"]),
        evidence(
            str(stored.start.input["conversation_id"]),
            "turn:current",
            goal or "Synthetic owned need",
        ),
        {},
    )
    if dapr:
        # setup() already committed this authored synthetic canonical intent.
        # Mark its fixture Runtime record terminal so Dapr does not re-form it.
        accepted = await formation.get(owner, stored.start.agent_run_id)
        await formation.checkpoint(
            accepted.model_copy(
                update={
                    "snapshot": accepted.snapshot.model_copy(
                        update={
                            "status": "COMPLETED",
                            "revision": accepted.snapshot.revision + 1,
                            "result_ref": stored.canonical_ref,
                        }
                    ),
                }
            ),
            accepted.snapshot.revision,
        )
    knowledge = PostgresUserKnowledgeRepository(app.database)
    await knowledge.set_controls(owner, learning=True, personalization=True)
    await knowledge.commit(
        owner,
        narrative_id="source-priority",
        prose="Prefer primary studies.",
        expected_version=None,
        idempotency_key="synthetic-seed",
    )
    privacy = LocalKnowledgePrivacy(execution.model)
    if resource == "opaque":

        class OpaquePrivacy(LocalKnowledgePrivacy):
            pass

        privacy = OpaquePrivacy(execution.model)
    personal = AuthorizedPersonalization(
        AuthorizedKnowledgeCapability(
            UserUnderstandingService(knowledge, privacy),
            Authority(),
            TestRestoreFence(),
            TrackingTaskScope(research.tracking),
        )
    )
    state = PostgresPersonalResearch(app.database, personal)
    execution.personalization, execution.personal_state, execution.privacy = (
        personal,
        state,
        privacy,
    )
    if attention:
        from pib.adapters.postgres.attention import PostgresAttentionRepository
        from pib.application.attention import AttentionIntelligence

        capability = AttentionIntelligence(
            PostgresAttentionRepository(app.database),
            app.service.authorization,
            execution.tools,
            personalization=personal,
            capabilities=execution.capabilities,
        )
        execution.attention = research.attention = capability
        research.briefs.attention = capability
    research.sessions.private_context_check = state.authorized_check
    if dapr:
        import asyncio

        await asyncio.to_thread(app.runtime.start_worker)
    try:
        view = await research.start(owner, stored.id, stored.edit_token)
    except BaseException:
        if dapr:
            await asyncio.to_thread(app.runtime.stop_worker)
        raise
    launch = await research.sessions.launch(owner, view["run_id"])
    return app, research, service, owner, launch, knowledge


async def drive(service, owner, launch):
    for _ in range(12):
        current = await service.repository.get(owner, launch.start.agent_run_id)
        if current.snapshot.status in {"COMPLETED", "FAILED"}:
            return current
        await service.advance(launch.start.agent_run_id)
    raise AssertionError("bounded synthetic journey did not terminate")


def test_personalized_retained_correction_has_funded_privacy_and_fresh_review():
    async def exercise():
        app, research, service, owner, launch, _ = await fixture()
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert completion.disposition != "WITHHELD"
        assert (
            completion.review.assessment_ref
            != (final.working_state["correction_original"]["review"]["assessment_ref"])
        )
        events = await research.sessions.events(owner, launch.admission.run_ref)
        admission = next(e for e in events if e["kind"] == "research.correction.admission")
        assert admission["data"]["reason"] == "ADMITTED"
        assert admission["data"]["privacy_calls_bound"] == 4
        assert admission["data"]["envelope"]["tail_model_calls"] == 8
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        receipts = [r["record"] for r in rows]
        children = [r for r in receipts if r["attribution"].get("model_parent")]
        assert len(children) == 4
        assert all(r["status"] == "SUCCEEDED" for r in children)
        assert all(r["attribution"]["capacity_role"] == "privacy" for r in children)
        assert all(r["attribution"]["max_output_tokens"] == 4096 for r in children)
        assert final.snapshot.usage.model_calls == len(
            [r for r in receipts if r["kind"] == "MODEL"]
        )
        assert final.snapshot.usage.cost_usd == pytest.approx(
            sum(r["usage"].get("cost_usd", 0) for r in receipts)
        )
        assert final.snapshot.usage.reserved_tokens == final.snapshot.usage.reserved_cost_usd == 0
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.exact_settlement_complete
        assert financial.operation_count == len(receipts)

    run(exercise())


@pytest.mark.parametrize("resource", [None, "funded-cost", "opaque", "legacy"])
def test_demo_profile_keeps_correction_bounded_under_the_shared_allowance(
    tmp_path, monkeypatch, resource
):
    for key, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(key, value)
    for key in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(key, raising=False)
    demo = DemoSettings(
        installation=uuid4().hex,
        created_at=datetime.now(UTC),
        capacity_profile=ACADEMIC_DEMO_CORRECTION_PROFILE,
    ).configuration()

    async def exercise():
        app, research, service, owner, launch, _ = await fixture(
            demo_config=demo,
            budget_path=tmp_path / "funded.json",
            resource=resource,
            privacy_pin=resource != "legacy",
            attention=resource is None,
        )
        assert launch.start.limits == demo.effective_limits
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        events = await research.sessions.events(owner, launch.admission.run_ref)
        admission = next(e["data"] for e in events if e["kind"] == "research.correction.admission")
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        children = [r for r in rows if r["record"]["attribution"].get("model_parent")]
        if resource is None:
            assert admission["reason"] == "ADMITTED"
            assert admission["maximum_new_tools"] == 0
            assert admission["envelope"]["tail_model_calls"] == 20
            assert final.working_state["review_attempts"] == 1
            assert completion.disposition != "WITHHELD" and children
            assert completion.review.assessment_ref != admission["original_review_ref"]
            assert final.snapshot.usage.reserved_cost_usd == 0
            financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
            assert financial.exact_settlement_complete
        else:
            assert (
                admission["reason"]
                == {
                    "funded-cost": "CORRECTION_SEQUENCE_FUNDED_COST",
                    "opaque": "PRIVACY_WRAPPER_TOPOLOGY_UNSUPPORTED",
                    "legacy": "PRIVACY_CORRECTION_NOT_ADMITTED",
                }[resource]
            )
            assert completion.disposition == "WITHHELD" and not children
            assert not final.working_state.get("correction_feedback")

    run(exercise())


@pytest.mark.parametrize(
    "resource",
    [
        "calls",
        "tokens",
        "cost",
        "steps",
        "programme",
        "legacy",
        "opaque",
    ],
)
def test_full_personalized_tail_refuses_insufficient_or_unknown_resources(resource):
    async def exercise():
        _, research, service, owner, launch, _ = await fixture(
            privacy_pin=resource != "legacy",
            resource=resource,
        )
        if resource == "steps":
            # Negative failure injection: keep acquired evidence and charges,
            # then consume the spare step. Never reset usage or alter limits.
            for _ in range(3):
                current = await service.repository.get(owner, launch.start.agent_run_id)
                if current.working_state.get("observation_refs"):
                    break
                await service.advance(launch.start.agent_run_id)
            assert current.working_state.get("observation_refs")
            seeded = current.model_copy(
                update={
                    "snapshot": current.snapshot.model_copy(
                        update={
                            "revision": current.snapshot.revision + 1,
                            "usage": current.snapshot.usage.model_copy(
                                update={
                                    "steps": current.limits.max_steps - 1,
                                }
                            ),
                        }
                    )
                }
            )
            await service.repository.checkpoint(seeded, current.snapshot.revision)
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        result = await research.sessions.completion(owner, launch.admission.run_ref)
        assert result.disposition == "WITHHELD"
        events = await research.sessions.events(owner, launch.admission.run_ref)
        admission = next(e for e in events if e["kind"] == "research.correction.admission")
        assert admission["data"]["reason"] != "ADMITTED"
        if resource in {"legacy", "opaque"}:
            assert admission["data"]["reason"] == "PRIVACY_WRAPPER_CAPACITY_UNKNOWN"
        if resource == "legacy":
            diagnostics = await research.read(
                owner, launch.admission.tracking_ref, launch.admission.run_ref, diagnostics=True
            )
            assert diagnostics["correction_admission_reason"] == "PRIVACY_CORRECTION_NOT_ADMITTED"
            assert admission in diagnostics["events"]
        assert not any(
            r.operation_ref.endswith(":post-response:1")
            for r in service.execution.model.privacy_calls
        )
        assert not final.working_state.get("correction_feedback")

    run(exercise())


@pytest.mark.parametrize("privacy_mode", ["deny", "unknown-charge", "parent-unknown-charge"])
def test_failed_or_uncertain_privacy_never_publishes_or_discards_charge(privacy_mode):
    async def exercise():
        app, research, service, owner, launch, _ = await fixture()
        service.execution.model.privacy_mode = privacy_mode
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "FAILED"
        assert final.working_state["correction_original"]["disposition"] == "WITHHELD"
        assert not final.working_state.get("correction_declined")
        assert await research.sessions.completion(owner, launch.admission.run_ref) is None
        calls = service.execution.model.privacy_calls
        assert len([r for r in calls if r.operation_ref.endswith(":post-response:1")]) == (
            0 if privacy_mode == "parent-unknown-charge" else 1
        )
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        if privacy_mode in {"unknown-charge", "parent-unknown-charge"}:
            assert financial.unresolved_operation_count == 1
            assert final.snapshot.usage.reserved_cost_usd > 0
        else:
            assert financial.unresolved_operation_count == 0
            assert financial.unsettled_operation_count == 0
        cold = PostgresRuntimeRepository(app.database, launch.start.versions)
        assert (await cold.get(owner, launch.start.agent_run_id)).snapshot.usage == (
            final.snapshot.usage
        )
        before = len(calls)
        assert (await service.advance(launch.start.agent_run_id))["status"] == "FAILED"
        assert len(calls) == before
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref) == financial
        )

    run(exercise())


def test_cold_correction_replay_reuses_parent_and_privacy_receipts(monkeypatch):
    import asyncio

    async def exercise():
        app, research, service, owner, launch, _ = await fixture()
        for _ in range(8):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.working_state.get("correction_original"):
                break
            await service.advance(launch.start.agent_run_id)
        assert current.working_state.get("correction_original")
        original_event = research.sessions.event

        async def interrupted(principal, run_ref, event):
            retained = await original_event(principal, run_ref, event)
            if event.kind == "evaluation.started":
                raise asyncio.CancelledError()
            return retained

        monkeypatch.setattr(research.sessions, "event", interrupted)
        with pytest.raises(asyncio.CancelledError):
            await service.advance(launch.start.agent_run_id)
        # Crash after the corrected synthesis and its privacy child have settled.
        before = len(service.execution.model.privacy_calls)
        cold = PostgresRuntimeRepository(app.database, launch.start.versions)
        service.repository = service.execution.operations = cold
        service.execution.privacy = LocalKnowledgePrivacy(service.execution.model)  # cold cache
        monkeypatch.setattr(research.sessions, "event", original_event)
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        assert len(service.execution.model.privacy_calls) == before + 3
        assert not final.snapshot.usage.reserved_tokens
        assert (
            await research.sessions.financial_status(
                owner,
                launch.admission.run_ref,
            )
        ).exact_settlement_complete

    run(exercise())


@pytest.mark.parametrize("change", ["consent", "generation", "source"])
def test_changed_authority_blocks_correction_before_any_new_dispatch(change, monkeypatch):
    async def exercise():
        from unittest.mock import AsyncMock

        app, research, service, owner, launch, knowledge = await fixture()
        for _ in range(8):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.working_state.get("correction_original"):
                break
            await service.advance(launch.start.agent_run_id)
        assert current.working_state.get("correction_original")
        before = len(service.execution.model.privacy_calls)
        if change == "consent":
            await knowledge.set_controls(owner, learning=True, personalization=False)
        elif change == "generation":
            await knowledge.commit(
                owner,
                narrative_id="source-priority",
                prose="Prefer recent primary studies.",
                expected_version=1,
                idempotency_key="synthetic-owner-correction",
            )
        else:
            monkeypatch.setattr(
                service.execution.tools,
                "revalidate_evidence",
                AsyncMock(
                    side_effect=fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_SOURCE_REVOKED")
                ),
            )
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "FAILED"
        assert len(service.execution.model.privacy_calls) == before
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.final_briefs WHERE run_ref=%s",
                    (launch.admission.run_ref,),
                )
            ).fetchone()
        assert rows["n"] == 0

    run(exercise())


def test_orphaned_original_financial_reservation_blocks_correction_without_release():
    async def exercise():
        _, research, service, owner, launch, _ = await fixture()
        for _ in range(3):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.working_state.get("observation_refs"):
                break
            await service.advance(launch.start.agent_run_id)
        assert current.working_state.get("observation_refs")
        await research.sessions.reserve(
            owner, launch, "synthetic:unknown-original", 0.01, "synthetic-unknown-fingerprint"
        )
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        assert (
            await research.sessions.completion(owner, launch.admission.run_ref)
        ).disposition == "WITHHELD"
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.unresolved_operation_count == financial.unsettled_operation_count == 1
        assert financial.unresolved_cost_usd == pytest.approx(0.01)
        events = await research.sessions.events(owner, launch.admission.run_ref)
        admission = next(e for e in events if e["kind"] == "research.correction.admission")
        assert admission["data"]["reason"] == "CORRECTION_SEQUENCE_UNRESOLVED"
        assert not any(
            r.operation_ref.endswith(":post-response:1")
            for r in service.execution.model.privacy_calls
        )

    run(exercise())


@pytest.mark.parametrize("mode", ["permit", "deny"])
def test_shared_funded_ledger_matches_each_nested_runtime_charge_once(tmp_path, mode):
    async def exercise():
        path = tmp_path / "new-synthetic-allowance.json"
        app, research, service, owner, launch, _ = await fixture(
            budget_path=path,
            privacy_mode=mode,
        )
        stops = []
        stop = service.execution.model.stop_campaign

        async def record_stop(reason):
            stops.append(reason)
            return await stop(reason)

        service.execution.model.stop_campaign = record_stop
        final = await drive(service, owner, launch)
        assert final.snapshot.status == ("COMPLETED" if mode == "permit" else "FAILED"), (
            final.snapshot.error
        )
        ledger = json.loads(path.read_text())
        calls = ledger["calls"]
        assert all(c["status"] == "COMPLETED" for c in calls)
        assert len({c["operation_hash"] for c in calls}) == len(calls)
        child_refs = {
            fingerprint(r.operation_ref): r.operation_ref
            for r in service.execution.model.provider.privacy_calls
            if r.operation_ref.endswith(":post-response:1")
        }
        children = [c for c in calls if c["operation_hash"] in child_refs]
        assert len(children) == (4 if mode == "permit" else 1)
        for call in children:
            receipt = await service.repository.operation(
                owner,
                launch.start.agent_run_id,
                child_refs[call["operation_hash"]],
            )
            assert receipt.usage["cost_usd"] == pytest.approx(call["charged_usd"])
            assert receipt.attribution["capacity_policy_ref"] == (
                launch.start.limits.output_capacity_policy.digest
            )
        if mode == "deny":
            assert stops == ["PRIVACY_VETO", "EXECUTION_FAILED"]
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert not financial.unresolved_operation_count
        assert not financial.unsettled_operation_count

    run(exercise())


@pytest.mark.parametrize(
    "resource,reason", [("funded-calls", "MODEL_CALLS"), ("funded-cost", "COST")]
)
def test_existing_funded_allowance_must_cover_entire_tail_before_correction(
    tmp_path, resource, reason
):
    async def exercise():
        path = tmp_path / "new-synthetic-limited-allowance.json"
        _, research, service, owner, launch, _ = await fixture(budget_path=path, resource=resource)
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        assert (
            await research.sessions.completion(owner, launch.admission.run_ref)
        ).disposition == "WITHHELD"
        events = await research.sessions.events(owner, launch.admission.run_ref)
        admission = next(e for e in events if e["kind"] == "research.correction.admission")
        assert admission["data"]["reason"] == "CORRECTION_SEQUENCE_FUNDED_" + reason
        assert not any(
            r.operation_ref.endswith(":post-response:1")
            for r in service.execution.model.provider.privacy_calls
        )
        ledger = json.loads(path.read_text())
        assert all(c["status"] == "COMPLETED" for c in ledger["calls"])
        assert ledger["max_calls"] == (15 if resource == "funded-calls" else 24)
        assert ledger["max_usd"] == (1.0 if resource == "funded-cost" else 2.0)
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.exact_settlement_complete

    run(exercise())
