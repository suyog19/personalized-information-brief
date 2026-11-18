"""Actual PostgreSQL research integration with synthetic evidence and no paid calls."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.application.models import ChangeCommand
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import PortError
from pib.core.research_review import (
    IndependentResearchReview,
    ResearchReviewResponse,
    review_disposition,
    review_fingerprint,
)
from pib.identity.models import Principal
from pib.persistence.research_execution import (
    ResearchCompletion,
    ResearchEvent,
    ResearchLaunch,
    ResearchProgram,
    ResearchTokenCapacity,
    SourcePermit,
)
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fingerprint
from tests.integration.test_research_storage import RetentionPolicy, run, setup

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="PIB_TEST_POSTGRES_DSN required"
)


def program():
    return ResearchProgram(
        program_ref="fixture-program:" + uuid4().hex,
        approval_ref="fixture-only-not-live",
        approved_budget_usd=10,
        uat_reserve_usd=2,
        expires_at=datetime.now(UTC) + timedelta(days=1),
        model_provider="fixture",
        model="fixture",
        input_token_price_usd=0.000001,
        output_token_price_usd=0.000002,
        tariff_ref="fixture-tariff",
        provider_rights_ref="fixture-rights",
        source_policy_ref="fixture-source-policy",
        limits=ResourceLimits(max_attempts=1, max_tool_calls=14, max_model_calls=20),
    )


async def integrated_fixture(
    approved_program=None,
    principal=None,
    semantic_payload=None,
    *,
    enable_composition=False,
    capability_versions=None,
    token_capacity=None,
    research_capabilities=None,
):
    values = await setup(principal=principal, semantic_payload=semantic_payload)
    db, owner, _, _, record, admission, _, observation, publication = values
    observation = observation.model_copy(
        update={"source_origin_ref": "fixture-original-content-rights"}
    )
    values = (*values[:7], observation, publication)
    sessions = PostgresResearchSessions(db, token_capacity=token_capacity)
    approved = approved_program or program()
    async with db.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.research_programs(program_ref,fingerprint,body) VALUES(%s,%s,%s) "
            "ON CONFLICT(program_ref) DO NOTHING",
            (
                approved.program_ref,
                fingerprint(approved.model_dump(mode="json")),
                Jsonb(approved.model_dump(mode="json")),
            ),
        )
        row = await (
            await cx.execute(
                "SELECT body FROM pii.canonical_versions "
                "WHERE owner_scope=%s AND conversation_id=%s",
                (owner_scope(owner), record.start.input["conversation_id"]),
            )
        ).fetchone()
    canonical = CanonicalIntent.model_validate(row["body"])
    from pib.adapters.postgres.capabilities import PostgresCapabilities
    from pib.application.capabilities import CapabilityPatch
    from tests.capability_support import set_capabilities

    await set_capabilities(
        db,
        enable_world_knowledge=bool(approved.world_knowledge_approval_ref),
        enable_attention_intelligence=bool(approved.attention_approval_ref),
        enable_personalized_research=bool(approved.personalization_approval_ref),
    )
    settings = await PostgresCapabilities(db).current()
    if enable_composition:
        settings = await PostgresCapabilities(db).update(
            Principal(user_id="synthetic-admin", roles=("ADMIN",)),
            CapabilityPatch(expected_version=settings.version, enable_brief_composition=True),
        )
    start = StartRequest(
        agent_run_id=admission.runtime_run_ref,
        principal=owner,
        agent_definition=record.start.agent_definition,
        idempotency_key=admission.idempotency_key,
        input={
            "run_ref": admission.run_ref,
            **({"research_capabilities": research_capabilities} if research_capabilities else {}),
            "admin_capabilities": settings.model_dump(mode="json"),
            **(
                {
                    "research_token_capacity": token_capacity.model_dump(mode="json"),
                    "research_token_capacity_fingerprint": fingerprint(
                        token_capacity.model_dump(mode="json")
                    ),
                }
                if token_capacity is not None
                else {}
            ),
        },
        versions=record.start.versions.model_copy(
            update={
                "capability_versions": {
                    **record.start.versions.capability_versions,
                    **(capability_versions or {}),
                }
            }
        ),
        limits=token_capacity.limits_for(approved)
        if token_capacity is not None
        else approved.limits,
    )
    launch = ResearchLaunch(admission=admission, start=start, program=approved)
    await sessions.admit(owner, launch)
    permit = SourcePermit(
        observation_ref=observation.observation_ref,
        rights_ref="fixture-original-content-rights",
        expires_at=datetime.now(UTC) + timedelta(days=1),
        display_excerpt=True,
        offset=0,
        source_type="text/html",
        truncated=False,
        source_lineage=(str(observation.source_url),),
        lineage_rights_refs=("fixture-original-content-rights",),
    )
    return values, sessions, launch, canonical, permit


def test_token_capacity_roundtrip_preserves_original_programme_and_retained_money():
    async def exercise():
        approved = program()
        capacity = ResearchTokenCapacity(
            program_ref=approved.program_ref,
            program_fingerprint=fingerprint(approved.model_dump(mode="json")),
            approval_ref="fixture-owner-token-capacity",
            expires_at=approved.expires_at,
            max_total_tokens=500_000,
        )
        values, sessions, launch, _, _ = await integrated_fixture(approved, token_capacity=capacity)
        db, owner = values[:2]
        assert await sessions.launch(owner, launch.admission.run_ref) == launch
        assert launch.start.limits.max_total_tokens == 500_000
        await sessions.reserve(owner, launch, "retained-hold", 1.25, "fixture-request")
        assert await sessions.admit(owner, launch) == launch
        assert await sessions.remaining_budget(owner, launch) == 6.75
        assert await sessions.program_ready(approved)
        assert not await sessions.program_ready(
            approved.model_copy(update={"limits": launch.start.limits})
        )
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT body,fingerprint FROM pii.research_programs WHERE program_ref=%s",
                    (approved.program_ref,),
                )
            ).fetchone()
            assert row["body"] == approved.model_dump(mode="json")
            assert row["fingerprint"] == capacity.program_fingerprint
            hold = await (
                await cx.execute(
                    "SELECT reserved_usd,actual_usd FROM pii.research_budget_operations "
                    "WHERE program_ref=%s AND operation_ref='retained-hold'",
                    (approved.program_ref,),
                )
            ).fetchone()
            assert float(hold["reserved_usd"]) == 1.25 and hold["actual_usd"] is None

    run(exercise())


def completion_fixture(intent, publication, observation, *, material=False):
    response = ResearchReviewResponse(
        verdict="ACCEPT",
        summary="Fixture independent decision, no quality claim",
        issues=(
            {
                "severity": "MATERIAL",
                "category": "support",
                "summary": "Fixture unsupported claim objection",
                "finding_refs": [publication.outcome.findings[0].finding_ref],
                "observation_refs": [observation.observation_ref],
            },
        )
        if material
        else (),
    )
    review = IndependentResearchReview(
        **response.model_dump(),
        assessment_ref="review:" + uuid4().hex,
        assessment_version="independent-research-review-v0.1",
        input_fingerprint=review_fingerprint(intent, publication, (observation,)),
        assessed_at=datetime.now(UTC),
        publication_disposition=review_disposition(publication, response),
    )
    return ResearchCompletion(
        proposal=publication, review=review, disposition=review.publication_disposition
    )


@pytest.mark.parametrize("tamper", ["history", "downgrade"])
def test_review_history_commit_binding_and_legacy_downgrade_fence(tamper):
    async def exercise():
        from pib.adapters.postgres.runtime import PostgresRuntimeRepository
        from pib.persistence.models import ConversationEvidence

        values, sessions, launch, intent, permit = await integrated_fixture()
        db, owner, _, _, _, admission, _, observation, publication = values
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        completion = completion_fixture(intent, publication, observation)
        versions = launch.start.versions.model_copy(
            update={"semantic_policy": "independent-research-review-v0.2"}
        )
        start = launch.start.model_copy(update={"versions": versions})
        operations = PostgresRuntimeRepository(db, versions)
        context_digest = fingerprint([])
        await operations.create(
            start,
            "review-history:" + admission.run_ref,
            ConversationEvidence(
                evidence_ref="review-history:" + admission.run_ref,
                conversation_id="review-history:" + admission.run_ref,
                original_expression="Synthetic research admission",
                role="research_command",
            ),
            {"historical_fingerprint": context_digest},
        )
        review = completion.review.model_copy(
            update={
                "assessment_version": "independent-research-review-v0.2",
                "historical_context_fingerprint": context_digest,
                "input_fingerprint": review_fingerprint(
                    intent,
                    publication,
                    (observation,),
                    historical_context_fingerprint=context_digest,
                ),
            }
        )
        invalid = completion
        if tamper == "history":
            digest = "f" * 64
            invalid = completion.model_copy(
                update={
                    "review": review.model_copy(
                        update={
                            "historical_context_fingerprint": digest,
                            "input_fingerprint": review_fingerprint(
                                intent,
                                publication,
                                (observation,),
                                historical_context_fingerprint=digest,
                            ),
                        }
                    )
                }
            )
        with pytest.raises(PortError, match="RESEARCH_REVIEW_HISTORY_MISMATCH"):
            await sessions.finish(owner, admission.run_ref, intent, invalid)
        assert await sessions.completion(owner, admission.run_ref) is None
        valid = completion.model_copy(update={"review": review})
        await sessions.finish(owner, admission.run_ref, intent, valid)
        assert (await sessions.completion(owner, admission.run_ref)).review == review

    run(exercise())


@pytest.mark.parametrize("outage", ["unavailable", "same-version-edit"])
def test_directory_lookup_transition_replays_postgres_events_and_charged_decision(
    tmp_path, monkeypatch, outage
):
    """Real event/operation stores; synthetic application ports and model, no paid I/O."""
    from unittest.mock import AsyncMock

    from pib.adapters.postgres.runtime import PostgresRuntimeRepository
    from pib.agents.research.skills import (
        DECISION_INSTRUCTIONS,
        DECISION_INSTRUCTIONS_V015,
        SYNTHESIS_RECONCILIATION_GUIDANCE,
    )
    from pib.bootstrap import research_execution as execution_module
    from pib.runtime.model import DurableModelGateway
    from pib.runtime.models import RunStatus
    from tests.presentation_support import OWNER
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record
    from tests.unit.test_source_directory import admitted, write_directory

    async def exercise():
        values, persisted_sessions, persisted_launch, _, _ = await integrated_fixture(
            principal=OWNER
        )
        db = values[0]
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        # This replay test uses unknown scripted usage, so Runtime conservatively
        # charges the complete byte quote. Preserve its previous headroom as the
        # accepted decision/synthesis text grows; no production limit or quote changes.
        instruction_growth = max(
            0,
            len(DECISION_INSTRUCTIONS.encode()) - len(DECISION_INSTRUCTIONS_V015.encode()),
        ) + len(SYNTHESIS_RECONCILIATION_GUIDANCE.encode())
        original_token_limit = launch.start.limits.max_total_tokens
        # Keep remaining_actions stable while testing this specific optional-lookup transition.
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "limits": launch.start.limits.model_copy(
                            update={
                                "max_tool_calls": 4,
                                "max_total_tokens": original_token_limit + instruction_growth,
                            }
                        ),
                    }
                ),
                "program": launch.program.model_copy(
                    update={
                        "limits": launch.program.limits.model_copy(
                            update={"max_total_tokens": original_token_limit + instruction_growth}
                        )
                    }
                ),
            }
        )
        sessions.value = launch
        source = admitted().snapshot().sources[0]
        execution.source_directory = write_directory(tmp_path, [source])
        intake = await execution.prepare_start(launch.start)
        record = await runtime_record(execution, launch, observations)
        operations = PostgresRuntimeRepository(db, launch.start.versions)
        await operations.create(
            launch.start,
            intake.conversation_id,
            intake.evidence,
            record.working_state,
        )
        created = await operations.get(OWNER, launch.start.agent_run_id)
        await operations.checkpoint(
            record.model_copy(
                update={
                    "snapshot": created.snapshot.model_copy(
                        update={"status": RunStatus.RUNNING, "revision": 1}
                    ),
                }
            ),
            0,
        )
        execution.operations = operations
        sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()
        monkeypatch.setattr(execution_module, "DurableModelGateway", DurableModelGateway)
        crashed = False

        async def persist_event(principal, run_ref, event):
            nonlocal crashed
            stored = await persisted_sessions.event(
                principal,
                persisted_launch.admission.run_ref,
                event,
            )
            sessions.events.append(stored)
            if event.kind == "curated-directory.guidance" and not crashed:
                crashed = True
                raise RuntimeError(
                    "Synthetic interruption after charged decision, before checkpoint"
                )
            return stored

        sessions.event = persist_event
        from types import SimpleNamespace

        execution.telemetry = SimpleNamespace(emit=lambda _: None)
        with pytest.raises(RuntimeError, match="Synthetic interruption"):
            await execution.step(record)
        assert len(model.calls) == 1
        pinned = record.working_state["curated_sources"]
        if outage == "unavailable":
            execution.source_directory.path = tmp_path / "unavailable.json"
        else:
            execution.source_directory = write_directory(
                tmp_path,
                [
                    source.model_copy(
                        update={
                            "caution": "Live same-version configuration defect",
                        }
                    )
                ],
            )
        recovered = await execution.step(record)
        assert recovered.result_ref
        assert recovered.working_state["curated_sources"] == pinned
        assert len(model.calls) == 3  # One decision total, then synthesis and independent review.
        lookups = [e for e in sessions.events if e.kind == "curated-directory.lookup"]
        assert [e.data["status"] for e in lookups] == ["AVAILABLE", "FAILED"]
        assert len({e.event_ref for e in lookups}) == 2
        assert len([e for e in sessions.events if e.kind == "curated-directory.guidance"]) == 2
        # Both deliveries resolved to the same immutable stored guidance event.
        guidance = [e for e in sessions.events if e.kind == "curated-directory.guidance"]
        assert guidance[0] == guidance[1]
        stored = await operations.get(OWNER, launch.start.agent_run_id)
        assert stored.snapshot.usage.model_calls == 3
        assert stored.snapshot.usage.reserved_cost_usd == 0
        assert (
            stored.snapshot.usage.input_tokens
            + stored.snapshot.usage.output_tokens
            - instruction_growth
            <= original_token_limit
        )

    run(exercise())


def test_launch_and_ordered_event_replay_keep_original_identity_and_time():
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        _, owner, _, _, record, admission, _, _, _ = values
        assert await sessions.admit(owner, launch) == launch
        assert await sessions.latest(owner, record.id) == launch
        changed = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={"input": {"run_ref": admission.run_ref, "changed": True}}
                )
            }
        )
        with pytest.raises(PortError, match="LAUNCH_CONFLICT"):
            await sessions.admit(owner, changed)
        event = ResearchEvent(
            event_ref="event:1",
            actor="researcher",
            kind="decision",
            summary="Choose inspection",
            occurred_at=datetime.now(UTC),
        )
        first = await sessions.event(owner, admission.run_ref, event)
        replay = await sessions.event(
            owner,
            admission.run_ref,
            event.model_copy(update={"occurred_at": event.occurred_at + timedelta(minutes=1)}),
        )
        assert replay == first == event
        await sessions.event(
            owner, admission.run_ref, event.model_copy(update={"event_ref": "event:2"})
        )
        events = await sessions.events(owner, admission.run_ref)
        assert [entry["event_ref"] for entry in events] == ["event:1", "event:2"]
        assert events[0]["sequence"] < events[1]["sequence"]
        with pytest.raises(PortError, match="EVENT_CONFLICT"):
            await sessions.event(
                owner, admission.run_ref, event.model_copy(update={"summary": "Altered"})
            )

    run(exercise())


def test_global_concurrent_budget_exposure_and_protected_uat_reserve():
    async def exercise():
        approved = program()
        left, ls, ll, _, _ = await integrated_fixture(approved)
        right, rs, rl, _, _ = await integrated_fixture(approved)
        results = await asyncio.gather(
            ls.reserve(left[1], ll, "operation", 6, "request-left"),
            rs.reserve(right[1], rl, "operation", 6, "request-right"),
            return_exceptions=True,
        )
        assert sum(value is None for value in results) == 1
        assert sum(isinstance(value, PortError) for value in results) == 1
        winner = (
            (left, ls, ll, "request-left")
            if results[0] is None
            else (right, rs, rl, "request-right")
        )
        values, sessions, launch, digest = winner
        owner = values[1]
        await sessions.reserve(owner, launch, "operation", 6, digest)
        with pytest.raises(PortError, match="OPERATION_CONFLICT"):
            await sessions.reserve(owner, launch, "operation", 5, digest)
        # No acknowledgement/settlement means full reservation remains exposure.
        with pytest.raises(PortError, match="PROJECT_BUDGET_LIMIT"):
            await sessions.reserve(owner, launch, "uncertain-second", 3, "request")
        await sessions.settle(owner, launch, "operation", 2)
        await sessions.settle(owner, launch, "operation", 2)
        await sessions.reserve(owner, launch, "bounded-second", 6, "request")
        with pytest.raises(PortError, match="PROJECT_BUDGET_LIMIT"):
            await sessions.reserve(owner, launch, "would-use-uat", 0.01, "request")

    run(exercise())


def test_source_and_permit_atomicity_on_failed_permit_write(monkeypatch):
    import psycopg

    async def exercise():
        values, sessions, launch, _, permit = await integrated_fixture()
        db, owner, _, _, _, _, _, observation, _ = values
        original = psycopg.AsyncConnection.execute

        async def fail_permit(connection, query, *args, **kwargs):
            if isinstance(query, str) and query.startswith(
                "INSERT INTO pii.research_source_permits"
            ):
                raise ValueError("injected permit persistence failure")
            return await original(connection, query, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(psycopg.AsyncConnection, "execute", fail_permit)
            with pytest.raises(ValueError, match="injected"):
                await sessions.store_source(owner, launch.admission.run_ref, observation, permit)
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_observations WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), launch.admission.run_ref),
                )
            ).fetchone()
        await sessions.store_source(owner, launch.admission.run_ref, observation, permit)
        await sessions.store_source(owner, launch.admission.run_ref, observation, permit)
        assert await sessions.observations(owner, launch.admission.run_ref) == (observation,)

    run(exercise())


@pytest.mark.parametrize("material", [False, True])
def test_fresh_review_publication_and_material_veto_are_persisted(material):
    async def exercise():
        values, sessions, launch, intent, permit = await integrated_fixture()
        db, owner, _, _, _, admission, repo, observation, publication = values
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        completion = completion_fixture(intent, publication, observation, material=material)
        await sessions.finish(owner, admission.run_ref, intent, completion)
        await sessions.finish(owner, admission.run_ref, intent, completion)
        assert await sessions.completion(owner, admission.run_ref) == completion
        assert (await repo.get(owner, admission.run_ref) is not None) == (not material)
        if material:
            assert completion.review.verdict == "ACCEPT"
            assert completion.disposition == "WITHHELD"
        changed = publication.model_copy(
            update={
                "briefing": publication.briefing.model_copy(
                    update={"summary": "Changed summary requires fresh review"}
                )
            }
        )
        with pytest.raises(ValueError, match="stale or mismatched"):
            await sessions.finish(
                owner,
                admission.run_ref,
                intent,
                completion.model_copy(update={"proposal": changed}),
            )

    run(exercise())


@pytest.mark.parametrize(
    "foreign", [Principal(user_id="foreign"), Principal(user_id="foreign", tenant_id="foreign")]
)
def test_cross_owner_and_tenant_cannot_access_or_write(foreign):
    async def exercise():
        values, sessions, launch, intent, permit = await integrated_fixture()
        _, owner, _, _, record, admission, _, observation, publication = values
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        for stranger in (foreign, owner.model_copy(update={"tenant_id": "different"})):
            assert await sessions.latest(stranger, record.id) is None
            assert await sessions.launch(stranger, admission.run_ref) is None
            for action in (
                sessions.events(stranger, admission.run_ref),
                sessions.observations(stranger, admission.run_ref),
                sessions.completion(stranger, admission.run_ref),
                sessions.store_source(stranger, admission.run_ref, observation, permit),
                sessions.reserve(stranger, launch, "foreign-budget", 1, "request"),
            ):
                with pytest.raises(PortError):
                    await action

    run(exercise())


@pytest.mark.parametrize("mutation", ["edit", "delete"])
def test_edit_delete_fences_late_completion_and_extended_purge_receipts(mutation):
    async def exercise():
        values, sessions, launch, intent, permit = await integrated_fixture()
        db, owner, tracking, orchestrator, record, admission, _, observation, publication = values
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        await sessions.event(
            owner,
            admission.run_ref,
            ResearchEvent(
                event_ref="inspect:1",
                actor="inspection",
                kind="inspect",
                summary="Original acquired",
                occurred_at=datetime.now(UTC),
            ),
        )
        completion = completion_fixture(intent, publication, observation)
        await sessions.finish(owner, admission.run_ref, intent, completion)
        if mutation == "delete":
            await tracking.remove(owner, record.id)
        else:
            await tracking.change(
                owner,
                ChangeCommand(
                    tracking_id=record.id,
                    expected_token=record.edit_token,
                    message_fingerprint="edit",
                    record=orchestrator.change_record(record, "Changed expression"),
                ),
            )
        with pytest.raises(PortError):
            await sessions.finish(owner, admission.run_ref, intent, completion)
        with pytest.raises(PortError):
            await sessions.completion(owner, admission.run_ref)
        retention = PostgresResearchRetention(db, RetentionPolicy())
        result = await retention.expire(owner, "extended-purge")
        assert result[0] >= 5 and result[1] == 0
        assert await retention.expire(owner, "extended-purge") == result
        async with db.transaction() as cx:
            for table in (
                "research_observations",
                "research_source_permits",
                "research_events",
                "research_completions",
                "research_publications",
            ):
                # Fixed internal table allowlist, never user input.
                assert not await (
                    await cx.execute(
                        f"SELECT 1 FROM pii.{table} WHERE owner_scope=%s AND run_ref=%s",
                        (owner_scope(owner), admission.run_ref),
                    )
                ).fetchone()
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
            ).fetchone()

    run(exercise())


def test_expired_source_rights_block_read_late_publication_and_are_purged():
    async def exercise():
        values, sessions, launch, intent, permit = await integrated_fixture()
        db, owner, _, _, _, admission, _, observation, publication = values
        deadline = datetime.now(UTC) + timedelta(seconds=0.6)
        permit = permit.model_copy(update={"expires_at": deadline})
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        completion = completion_fixture(intent, publication, observation)
        await asyncio.sleep(max(0, (deadline - datetime.now(UTC)).total_seconds()) + 0.1)
        with pytest.raises(PortError, match="SOURCE_RIGHTS_EXPIRED"):
            await sessions.live_record(owner, admission.run_ref)
        with pytest.raises((PortError, ValueError)):
            await sessions.finish(owner, admission.run_ref, intent, completion)
        assert (
            await PostgresResearchRetention(db, RetentionPolicy()).expire(owner, "rights-purge")
        )[0] >= 2

    run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "missing_lineage",
        "different_origin",
        "different_url",
        "different_rights",
        "retention_overrun",
    ],
)
def test_invalid_source_permit_never_persists_content(defect):
    async def exercise():
        values, sessions, launch, _, permit = await integrated_fixture()
        db, owner, _, _, _, admission, _, observation, _ = values
        if defect == "missing_lineage":
            permit = permit.model_copy(update={"source_lineage": (), "lineage_rights_refs": ()})
        elif defect == "different_origin":
            observation = observation.model_copy(update={"source_origin_ref": "different-rights"})
        elif defect == "different_url":
            permit = permit.model_copy(update={"source_lineage": ("https://example.org/other",)})
        elif defect == "different_rights":
            permit = permit.model_copy(update={"lineage_rights_refs": ("different-rights",)})
        else:
            permit = permit.model_copy(
                update={"expires_at": datetime.now(UTC) + timedelta(days=31)}
            )
        with pytest.raises(PortError):
            await sessions.store_source(owner, admission.run_ref, observation, permit)
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_observations WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
            ).fetchone()

    run(exercise())
