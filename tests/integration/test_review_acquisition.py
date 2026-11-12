"""Phase 2B journeys over actual isolated PostgreSQL and Runtime financial claims."""

import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.identity.models import Principal
from tests.capability_support import set_capabilities
from tests.integration.test_postgres_runtime import evidence
from tests.integration.test_research_storage import run, setup
from tests.review_acquisition_support import SECOND, acquisition_application
from tests.runtime.integrated_research_support import install

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.fixture(autouse=True)
def ordered_fixture_events(monkeypatch):
    """Keep synthetic chronology ordered even when a local VM adjusts wall time."""
    from datetime import timedelta

    from pib.bootstrap import research_execution

    clock = research_execution.utc_now
    previous = None

    def now():
        nonlocal previous
        actual = clock()
        previous = max(actual, previous + timedelta(microseconds=1)) if previous else actual
        return previous

    monkeypatch.setattr(research_execution, "utc_now", now)


async def start(path, scenario, *, tool_allocation=None, qualified_gap=False, composition=False):
    owner = Principal(user_id="runtime-test:" + uuid4().hex)
    stored = (await setup(principal=owner))[4]
    app, research, program, service, calls, grants = acquisition_application(
        DSN,
        path,
        scenario,
        tool_allocation=tool_allocation,
        qualified_gap=qualified_gap,
        composition=composition,
    )
    await install(app, program)
    await set_capabilities(
        app.database,
        allow_fetch_all_public=True,
        allow_inspect_all_public=True,
        allow_store_all_public=True,
        enable_brief_composition=composition or scenario == "composition",
        enable_attention_intelligence=False,
        enable_world_knowledge=False,
    )
    await PostgresRuntimeRepository(app.database, stored.start.versions).create(
        stored.start,
        str(stored.start.input["conversation_id"]),
        evidence(
            str(stored.start.input["conversation_id"]),
            "turn:current",
            "Synthetic owned information need",
        ),
        {},
    )
    view = await research.start(owner, stored.id, stored.edit_token)
    launch = await research.sessions.launch(owner, view["run_id"])
    return owner, app, research, service, launch, calls, grants


@pytest.mark.parametrize(
    "scenario",
    [
        "accept",
        "qualify",
        "reject",
        "no-lead",
        "unknown",
        "stop",
        "source-fails",
        "reviewer-only",
        "stale",
        "unhelpful",
        "parallel",
        "composition",
    ],
)
@pytest.mark.parametrize("qualified_gap", [False, True])
def test_bounded_acquisition_and_fresh_review(tmp_path, scenario, qualified_gap):
    async def exercise():
        owner, app, research, service, launch, calls, _ = await start(
            tmp_path / "research.json", scenario, qualified_gap=qualified_gap
        )
        repo = service.repository
        original = None
        for _ in range(14):
            current = await repo.get(owner, launch.start.agent_run_id)
            if current.working_state.get("correction_original"):
                original = current.working_state["correction_original"]
            if current.snapshot.status in {"COMPLETED", "FAILED"}:
                break
            await service.advance(launch.start.agent_run_id)
        final = await repo.get(owner, launch.start.agent_run_id)
        if scenario == "source-fails":
            assert final.snapshot.status == "FAILED", final.snapshot.error
            assert final.snapshot.error.code == "RESEARCH_ACQUISITION_NO_NEW_EVIDENCE"
            assert await research.sessions.completion(owner, launch.admission.run_ref) is None
            assert final.working_state["correction_original"] == original
            assert len(await research.sessions.observations(owner, launch.admission.run_ref)) == 1
            assert sum(url == SECOND for url in calls) == 1
            assert (
                await research.sessions.financial_status(owner, launch.admission.run_ref)
            ).exact_settlement_complete
            return
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert original is not None
        assert (
            sum(
                r["status"] == "ESTABLISHED"
                for r in original["review"]["sufficiency"]["requirements"]
            )
            == 1
        )
        improved = scenario in {
            "accept",
            "qualify",
            "reject",
            "unhelpful",
            "parallel",
            "composition",
        }
        assert len(await research.sessions.observations(owner, launch.admission.run_ref)) == (
            2 if improved else 1
        )
        if improved:
            assert completion.review.assessment_ref != original["review"]["assessment_ref"]
            assert len(completion.proposal.outcome.findings) == (
                1 if scenario == "unhelpful" else 2
            )
            assert completion.disposition == (
                "WITHHELD"
                if scenario in {"reject", "unhelpful"}
                else "QUALIFIED"
                if scenario == "qualify"
                else "SUPPORTED"
            )
        else:
            assert completion.model_dump(mode="json") == original
            assert completion.disposition == ("QUALIFIED" if qualified_gap else "WITHHELD")
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.exact_settlement_complete and financial.unresolved_operation_count == 0
        if scenario in {"accept", "qualify", "reject", "unhelpful", "parallel"}:
            assert final.snapshot.usage.model_calls == 9
            assert final.snapshot.usage.tool_calls == (5 if scenario == "parallel" else 3)
        if scenario == "composition":
            from pib.adapters.postgres.final_briefs import PostgresFinalBriefs

            events = await research.sessions.events(owner, launch.admission.run_ref)
            published = [e for e in events if e["kind"] == "brief.publication.completed"]
            assert published[-1]["data"]["disposition"] == "PUBLISHED", published
            assert (
                len(
                    await PostgresFinalBriefs(app.database).list(
                        owner, launch.admission.tracking_ref
                    )
                )
                == 1
            )
        async with app.database.transaction() as cx:
            duplicates = await (
                await cx.execute(
                    "SELECT operation_ref,count(*) FROM pii.test_integrated_research_calls "
                    "GROUP BY operation_ref HAVING count(*)>1"
                )
            ).fetchall()
        assert not duplicates
        assert sum(url == SECOND for url in calls) == (
            1 if improved else 0 if scenario != "source-fails" else 1
        )
        if improved:
            assert final.working_state["gap_recovery_used"] is True
            assert (
                final.working_state["review_remedy"]["decision"]["route"] == "ACQUISITION_CANDIDATE"
            )

    run(exercise())


async def at_acquisition(owner, service, launch):
    for _ in range(8):
        current = await service.repository.get(owner, launch.start.agent_run_id)
        if current.working_state.get("review_acquisition"):
            return current
        assert current.snapshot.status not in {"FAILED", "COMPLETED"}, current.snapshot.error
        await service.advance(launch.start.agent_run_id)
    raise AssertionError("acquisition checkpoint not reached")


@pytest.mark.parametrize("scenario,cold", [("no-lead", False), ("stop", False), ("stop", True)])
def test_qualified_baseline_still_passes_composer_fidelity_and_cold_receipt_replay(
    tmp_path, monkeypatch, scenario, cold
):
    import asyncio

    from pib.persistence.research_execution import ResearchToolAllocation

    async def exercise():
        owner, app, research, service, launch, calls, _ = await start(
            tmp_path / "research.json",
            scenario,
            qualified_gap=True,
            composition=True,
            tool_allocation=ResearchToolAllocation(initial_tool_calls=2, recovery_tool_calls=1),
        )
        event = research.sessions.event
        interrupted = False

        async def crash(principal, run_ref, value):
            nonlocal interrupted
            retained = await event(principal, run_ref, value)
            if cold and not interrupted and value.kind == "brief.composition.completed":
                interrupted = True
                raise asyncio.CancelledError()
            return retained

        monkeypatch.setattr(research.sessions, "event", crash)
        for _ in range(14):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.snapshot.status in {"FAILED", "COMPLETED"}:
                break
            try:
                await service.advance(launch.start.agent_run_id)
            except asyncio.CancelledError:
                assert cold and interrupted
                monkeypatch.setattr(research.sessions, "event", event)
                repo = PostgresRuntimeRepository(app.database, launch.start.versions)
                repo.source_check = service.repository.source_check
                service.repository = service.execution.operations = repo
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        assert interrupted == cold
        original = final.working_state["correction_original"]
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert completion.model_dump(mode="json") == original
        assert completion.disposition == "QUALIFIED"
        assert final.working_state["gap_recovery_used"]
        assert final.snapshot.usage.tool_calls == 2 and SECOND not in calls
        original_calls = final.working_state["review_remedy"]["model_calls"]
        assert final.snapshot.usage.model_calls == original_calls + 2 + int(scenario == "stop")
        events = await research.sessions.events(owner, launch.admission.run_ref)
        published = [e for e in events if e["kind"] == "brief.publication.completed"]
        assert published[-1]["data"]["disposition"] == "PUBLISHED", events
        assert sum(e["kind"] == "evaluation.started" for e in events) == 1
        async with app.database.transaction() as cx:
            counts = await (
                await cx.execute(
                    "SELECT operation_ref,count(*) n FROM pii.test_integrated_research_calls "
                    "WHERE operation_ref IN "
                    "(SELECT operation_ref FROM pii.operations WHERE run_id=%s) "
                    "GROUP BY operation_ref",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        assert counts and all(row["n"] == 1 for row in counts)
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


def test_qualified_no_admission_finishes_inside_last_runtime_step(tmp_path):
    async def exercise():
        owner, _, research, service, launch, _, _ = await start(
            tmp_path / "research.json", "no-lead", qualified_gap=True, composition=True
        )
        for _ in range(4):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.working_state["iteration"] == 2:
                break
            await service.advance(launch.start.agent_run_id)
        assert current.working_state["iteration"] == 2
        # A synthetic consumed-step prefix, keeping the immutable admitted limits.
        updated = current.model_copy(
            update={
                "snapshot": current.snapshot.model_copy(
                    update={
                        "revision": current.snapshot.revision + 1,
                        "usage": current.snapshot.usage.model_copy(
                            update={"steps": current.limits.max_steps - 1}
                        ),
                    }
                )
            }
        )
        await service.repository.checkpoint(updated, current.snapshot.revision)
        await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        assert final.snapshot.usage.steps == current.limits.max_steps
        assert (
            await research.sessions.completion(owner, launch.admission.run_ref)
        ).disposition == "QUALIFIED"
        events = await research.sessions.events(owner, launch.admission.run_ref)
        assert any(
            e["kind"] == "brief.publication.completed" and e["data"]["disposition"] == "PUBLISHED"
            for e in events
        )

    run(exercise())


def test_retained_evidence_correction_under_acquisition_pin_never_fetches(tmp_path):
    async def exercise():
        owner, _, research, service, launch, calls, _ = await start(
            tmp_path / "research.json", "retained"
        )
        original = None
        for _ in range(10):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.working_state.get("correction_original"):
                original = current.working_state["correction_original"]
            if current.snapshot.status in {"FAILED", "COMPLETED"}:
                break
            await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        assert final.working_state["review_remedy"]["decision"]["route"] == "RETAINED_ONLY"
        assert not final.working_state.get("review_acquisition")
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert completion.disposition == "SUPPORTED"
        assert completion.review.assessment_ref != original["review"]["assessment_ref"]
        assert final.snapshot.usage.model_calls == 7
        assert final.snapshot.usage.tool_calls == 2
        assert not any(url == SECOND for url in calls)
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


@pytest.mark.parametrize(
    "reason",
    [
        "restricted",
        "expired",
        "revoked",
        "capacity",
        "programme-pending",
        "runtime-pending",
        "runtime-zero-tool-pending",
        "unknown-charge",
        "unknown-tool",
        "tampered-review",
    ],
)
@pytest.mark.parametrize("qualified_gap", [False, True])
def test_changed_authority_and_finance_never_dispatches_acquisition(
    tmp_path, reason, qualified_gap
):
    from datetime import UTC, datetime, timedelta

    from pib.runtime.records import RuntimeOperationRecord
    from tests.unit.test_research_source_tools import source_grant

    async def exercise():
        owner, app, research, service, launch, calls, grants = await start(
            tmp_path / "research.json", "accept", qualified_gap=qualified_gap
        )
        current = await at_acquisition(owner, service, launch)
        before_calls = len(calls)
        baseline = current.snapshot.usage
        if reason in {"restricted", "expired", "revoked"}:
            # Current explicit rules take precedence over ADMIN_PUBLIC.
            grants.append(
                source_grant("other-source.example").model_copy(
                    update={
                        "allow_fetch": reason == "expired",
                        "retention_until": datetime.now(UTC) + timedelta(hours=1),
                        "expires_at": datetime.now(UTC) - timedelta(seconds=1)
                        if reason == "expired"
                        else datetime.now(UTC) + timedelta(hours=1),
                    }
                )
            )
            # Remove the already inspected initial locator: this fixture has no
            # remaining authorized lead. Retained review bytes remain unchanged.
            state = {**current.working_state, "candidates": [{"url": SECOND}]}
            updated = current.model_copy(
                update={
                    "working_state": state,
                    "snapshot": current.snapshot.model_copy(
                        update={"revision": current.snapshot.revision + 1}
                    ),
                }
            )
            await service.repository.checkpoint(updated, current.snapshot.revision)
        elif reason == "capacity":
            updated = current.model_copy(
                update={
                    "snapshot": current.snapshot.model_copy(
                        update={
                            "revision": current.snapshot.revision + 1,
                            "usage": baseline.model_copy(update={"input_tokens": 480000}),
                        }
                    )
                }
            )
            await service.repository.checkpoint(updated, current.snapshot.revision)
        elif reason == "programme-pending":
            await research.sessions.reserve(
                owner, launch, "controlled-pending", 0.1, "controlled-request"
            )
        elif reason == "unknown-charge":

            class InterruptedProvider:
                async def generate(self, request, output_type):
                    raise TimeoutError("Controlled ambiguous provider outcome")

            service.execution.model = InterruptedProvider()
        elif reason == "unknown-tool":
            tools = service.execution.tools

            async def interrupted_tool(request):
                raise TimeoutError("Controlled ambiguous zero-tariff source operation")

            tools.execute = interrupted_tool
        elif reason in {"runtime-pending", "runtime-zero-tool-pending"}:
            zero_tool = reason == "runtime-zero-tool-pending"
            await service.repository.begin_operation(
                owner,
                RuntimeOperationRecord(
                    agent_run_id=launch.start.agent_run_id,
                    operation_ref="controlled-pending",
                    kind="TOOL" if zero_tool else "MODEL",
                    status="STARTED",
                    request_fingerprint="controlled-request",
                    attribution={
                        "token_reservation": 0 if zero_tool else 100,
                        "cost_reservation": 0 if zero_tool else 0.1,
                        "capacity_role": "decision",
                        "capacity_policy_ref": current.limits.output_capacity_policy.digest,
                    },
                ),
            )
        else:
            from copy import deepcopy

            state = deepcopy(current.working_state)
            state["correction_original"]["review"]["summary"] += " Changed after checkpoint."
            updated = current.model_copy(
                update={
                    "working_state": state,
                    "snapshot": current.snapshot.model_copy(
                        update={"revision": current.snapshot.revision + 1}
                    ),
                }
            )
            await service.repository.checkpoint(updated, current.snapshot.revision)
        await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert len(calls) == before_calls
        assert final.snapshot.usage.model_calls == baseline.model_calls + int(
            reason in {"unknown-charge", "runtime-pending", "unknown-tool"}
        )
        assert final.snapshot.usage.tool_calls == baseline.tool_calls + int(
            reason in {"runtime-zero-tool-pending", "unknown-tool"}
        )
        if reason in {"restricted", "expired", "revoked", "capacity"}:
            assert final.snapshot.status == "COMPLETED", final.snapshot.error
            completion = await research.sessions.completion(owner, launch.admission.run_ref)
            assert (
                completion.model_dump(mode="json") == current.working_state["correction_original"]
            )
        else:
            assert final.snapshot.status == "FAILED", final.snapshot.error
            assert await research.sessions.completion(owner, launch.admission.run_ref) is None
            if reason in {"programme-pending", "unknown-charge", "unknown-tool"}:
                finance = await research.sessions.financial_status(owner, launch.admission.run_ref)
                assert finance.unresolved_operation_count == 1
                assert (
                    finance.unresolved_cost_usd >= 0
                    if reason == "unknown-tool"
                    else finance.unresolved_cost_usd > 0
                )
            elif reason in {"runtime-pending", "runtime-zero-tool-pending"}:
                assert final.snapshot.usage.reserved_tokens == (
                    0 if reason == "runtime-zero-tool-pending" else 100
                )
                pending = await service.repository.operation(
                    owner, launch.start.agent_run_id, "controlled-pending"
                )
                assert pending.status == "STARTED"

    run(exercise())


@pytest.mark.parametrize("boundary", ["source", "synthesis", "review", "admission"])
@pytest.mark.parametrize("qualified_gap", [False, True])
def test_cold_resume_reuses_exact_paid_receipts(tmp_path, monkeypatch, boundary, qualified_gap):
    import asyncio

    async def exercise():
        owner, app, research, service, launch, calls, _ = await start(
            tmp_path / "research.json", "accept", qualified_gap=qualified_gap
        )
        if boundary != "admission":
            await at_acquisition(owner, service, launch)
        original_event = research.sessions.event
        original_source = research.sessions.store_source
        interrupted = False

        async def event(principal, run_ref, value):
            nonlocal interrupted
            retained = await original_event(principal, run_ref, value)
            if not interrupted and (
                (boundary == "synthesis" and value.kind == "evaluation.started")
                or (boundary == "review" and value.kind == "evaluation.completed")
                or (
                    boundary == "admission"
                    and value.kind == "research.remedy.acquisition-admission"
                )
            ):
                interrupted = True
                raise asyncio.CancelledError()
            return retained

        async def store(principal, run_ref, observation, permit):
            nonlocal interrupted
            retained = await original_source(principal, run_ref, observation, permit)
            if not interrupted and boundary == "source" and str(observation.source_url) == SECOND:
                interrupted = True
                raise asyncio.CancelledError()
            return retained

        monkeypatch.setattr(research.sessions, "event", event)
        monkeypatch.setattr(research.sessions, "store_source", store)
        with pytest.raises(asyncio.CancelledError):
            for _ in range(8):
                await service.advance(launch.start.agent_run_id)
        async with app.database.transaction() as cx:
            paid = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND record->>'status'='SUCCEEDED'",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        monkeypatch.setattr(research.sessions, "event", original_event)
        monkeypatch.setattr(research.sessions, "store_source", original_source)
        cold = PostgresRuntimeRepository(app.database, launch.start.versions)
        cold.source_check = service.repository.source_check
        service.repository = service.execution.operations = cold
        for _ in range(10):
            current = await cold.get(owner, launch.start.agent_run_id)
            if current.snapshot.status in {"COMPLETED", "FAILED"}:
                break
            await service.advance(launch.start.agent_run_id)
        final = await cold.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        assert (
            await research.sessions.completion(owner, launch.admission.run_ref)
        ).disposition == "SUPPORTED"
        for row in paid:
            receipt = row["record"]
            replayed = await cold.operation(
                owner, launch.start.agent_run_id, receipt["operation_ref"]
            )
            assert replayed.model_dump(mode="json") == receipt
        assert sum(url == SECOND for url in calls) == 1
        async with app.database.transaction() as cx:
            counts = await (
                await cx.execute(
                    "SELECT operation_ref,count(*) AS n FROM pii.test_integrated_research_calls "
                    "WHERE operation_ref IN (SELECT operation_ref FROM pii.operations "
                    "WHERE run_id=%s) GROUP BY operation_ref",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        assert counts and all(row["n"] == 1 for row in counts)
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


@pytest.mark.parametrize("when", ["before-decision", "after-decision"])
@pytest.mark.parametrize("qualified_gap", [False, True])
def test_concurrent_programme_spend_is_rechecked_without_releasing_obligations(
    tmp_path, when, qualified_gap
):
    from tests.integration.test_integrated_research_storage import integrated_fixture

    async def exercise():
        owner, _, research, service, launch, calls, _ = await start(
            tmp_path / "research.json", "accept", qualified_gap=qualified_gap
        )
        initial = await at_acquisition(owner, service, launch)
        other_values, other_sessions, other_launch, *_ = await integrated_fixture(launch.program)

        async def spend():
            amount = await other_sessions.remaining_budget(other_values[1], other_launch) - 0.001
            await other_sessions.reserve(
                other_values[1], other_launch, "competing-work", amount, "controlled-competitor"
            )
            await other_sessions.settle(other_values[1], other_launch, "competing-work", amount)

        if when == "before-decision":
            await spend()
        else:
            provider = service.execution.model

            class SpendingProvider:
                async def generate(self, request, output_type):
                    response = await provider.generate(request, output_type)
                    await spend()
                    return response

            service.execution.model = SpendingProvider()
        before = len(calls)
        await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert len(calls) == before  # No inspection after intervening spend.
        if when == "before-decision":
            assert final.snapshot.status == "COMPLETED", final.snapshot.error
            assert (await research.sessions.completion(owner, launch.admission.run_ref)).model_dump(
                mode="json"
            ) == initial.working_state["correction_original"]
        else:
            assert final.snapshot.status == "FAILED", final.snapshot.error
            assert final.snapshot.usage.model_calls == initial.snapshot.usage.model_calls + 1
            assert await research.sessions.completion(owner, launch.admission.run_ref) is None
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


@pytest.mark.parametrize("change", ["restriction", "configuration", "retention"])
@pytest.mark.parametrize("qualified_gap", [False, True])
def test_new_evidence_cannot_publish_after_current_authority_changes(
    tmp_path, change, qualified_gap
):
    from datetime import UTC, datetime, timedelta

    from tests.unit.test_research_source_tools import source_grant

    async def exercise():
        path = tmp_path / "research.json"
        owner, app, research, service, launch, calls, grants = await start(
            path, "accept", qualified_gap=qualified_gap
        )
        await at_acquisition(owner, service, launch)
        await service.advance(launch.start.agent_run_id)
        current = await service.repository.get(owner, launch.start.agent_run_id)
        assert len(await research.sessions.observations(owner, launch.admission.run_ref)) == 2
        if change == "restriction":
            grants.append(
                source_grant("other-source.example").model_copy(
                    update={
                        "allow_retain": False,
                        "expires_at": datetime.now(UTC) + timedelta(hours=1),
                        "retention_until": datetime.now(UTC) + timedelta(hours=1),
                    }
                )
            )
        elif change == "configuration":
            path.write_text("{}")
        else:
            # Existing owned run retention fence; no reservation reset or release.
            async with app.database.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.research_runs SET revoked_at=%s WHERE run_ref=%s",
                    (datetime.now(UTC) - timedelta(seconds=1), launch.admission.run_ref),
                )
        count = len(calls)
        await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "FAILED", final.snapshot.error
        assert final.snapshot.usage.model_calls == current.snapshot.usage.model_calls
        assert len(calls) == count
        assert (
            final.working_state["correction_original"]
            == current.working_state["correction_original"]
        )

    run(exercise())
