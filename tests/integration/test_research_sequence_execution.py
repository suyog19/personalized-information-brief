"""Production application and both PostgreSQL ledgers, scripted semantic answers."""

import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.identity.models import Principal
from tests.capability_support import set_capabilities
from tests.integration.test_postgres_runtime import evidence
from tests.integration.test_research_storage import run, setup
from tests.runtime.integrated_research_support import application, install

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.mark.parametrize(
    "affordable", [True, False, "intervening-spend", "bounded-spend", "bounded-spend-legacy"]
)
@pytest.mark.parametrize("cardlike_identity", [False, True])
def test_correction_sequence_uses_real_programme_and_runtime_accounting(
    affordable, cardlike_identity, monkeypatch
):
    if cardlike_identity:
        import pib.application.services.research as product

        # A valid opaque run identity can contain Luhn-valid digits. Only TEST
        # identity generation changes; provider answers and accounting do not.
        opaque = uuid4().hex[:5] + "a4111111111111111b" + uuid4().hex[-9:]
        stable = opaque + uuid4().hex
        monkeypatch.setattr(product, "research_start_fingerprint", lambda *a, **kw: stable)

    async def exercise():
        owner = Principal(user_id="runtime-test:" + uuid4().hex)
        values = await setup(principal=owner)
        stored = values[4]
        app, research, program = application(DSN, "brief-correction-sequence")
        # Distinct approved synthetic programme per scenario; no historical edits.
        program = program.model_copy(update={"program_ref": "sequence-test:" + uuid4().hex})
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
        research.program = program
        await install(app, program)
        other = None
        if affordable in {"intervening-spend", "bounded-spend", "bounded-spend-legacy"}:
            from tests.integration.test_integrated_research_storage import integrated_fixture

            other_values, other_sessions, other_launch, *_ = await integrated_fixture(program)
            other = (other_values[1], other_sessions, other_launch)
        await set_capabilities(
            app.database,
            enable_brief_composition=True,
            enable_attention_intelligence=False,
            enable_world_knowledge=False,
        )
        service = app.runtime.execution_services[research.versions.agent_definition]
        if affordable == "intervening-spend":
            import json

            provider = service.execution.model

            class SpendingProvider:
                async def generate(self, request, output_type):
                    response = await provider.generate(request, output_type)
                    if request.operation_ref.endswith(":propose") and json.loads(
                        request.input_json
                    ).get("correction_feedback"):
                        other_owner, other_sessions, other_launch = other
                        amount = await research.sessions.remaining_budget(owner, launch) - 0.001
                        await other_sessions.reserve(
                            other_owner, other_launch, "competing-work", amount, "synthetic-spender"
                        )
                        await other_sessions.settle(
                            other_owner, other_launch, "competing-work", amount
                        )
                    return response

            service.execution.model = SpendingProvider()
        if affordable in {"bounded-spend", "bounded-spend-legacy"}:
            from pib.application.research_sequence import ResearchSequence

            if affordable == "bounded-spend-legacy":
                # Reproduce e780fad's retained producer slot without changing accounting.
                monkeypatch.setattr(ResearchSequence, "finish_synthesis", lambda self: None)
            original_event = research.sessions.event

            async def bounded_spender(principal, run_ref, event):
                retained = await original_event(principal, run_ref, event)
                if event.kind == "research.sequence.feasibility" and event.event_ref.endswith(
                    ":review:sequence-feasibility"
                ):
                    # Exact current review plus every still-possible downstream role.
                    # One audit repair, two composer/Fidelity attempts, no producer.
                    policy = program.limits.output_capacity_policy

                    def cost(role):
                        bound = policy.profile(role)
                        return (
                            bound.max_input_bytes * program.input_token_price_usd
                            + bound.max_output_tokens * program.output_token_price_usd
                        )

                    needed = (
                        event.data["current"]["cost_usd"]
                        + cost("evaluation")
                        + 2 * cost("composition")
                        + 2 * cost("fidelity")
                        + 0.01
                    )
                    other_owner, other_sessions, other_launch = other
                    amount = (
                        await other_sessions.remaining_budget(other_owner, other_launch) - needed
                    )
                    assert amount > 0
                    await other_sessions.reserve(
                        other_owner,
                        other_launch,
                        "bounded-competitor",
                        amount,
                        "synthetic-bounded-spender",
                    )
                    await other_sessions.settle(
                        other_owner, other_launch, "bounded-competitor", amount
                    )
                return retained

            research.sessions.event = bounded_spender
        research.orchestrator.runtime = service  # Local Runtime drive, no Dapr claim in this test.
        view = await research.start(owner, stored.id, stored.edit_token)
        launch = await research.sessions.launch(owner, view["run_id"])
        repo = service.repository
        original = None
        for _ in range(16):
            current = await repo.get(owner, launch.start.agent_run_id)
            if current.snapshot.status in {"COMPLETED", "FAILED"}:
                break
            if current.working_state.get("correction_original") and original is None:
                original = current.working_state["correction_original"]
                if not affordable:
                    # Seed synthetic settled consumption without changing admitted limits.
                    seeded = current.model_copy(
                        update={
                            "snapshot": current.snapshot.model_copy(
                                update={
                                    "revision": current.snapshot.revision + 1,
                                    "usage": current.snapshot.usage.model_copy(
                                        update={"input_tokens": 480000}
                                    ),
                                }
                            )
                        }
                    )
                    await repo.checkpoint(seeded, current.snapshot.revision)
            await service.advance(launch.start.agent_run_id)
        final = await repo.get(owner, launch.start.agent_run_id)
        if affordable == "bounded-spend-legacy":
            assert final.snapshot.status == "FAILED", final.snapshot.error
            assert final.snapshot.error.code == "RESEARCH_PROJECT_BUDGET_LIMIT"
            assert final.working_state["correction_original"] == original
            assert await research.sessions.completion(owner, launch.admission.run_ref) is None
            return
        if affordable == "intervening-spend":
            assert (
                final.snapshot.status == "FAILED"
                and final.snapshot.error.code == "CORRECTION_SEQUENCE_PROGRAMME"
            )
            assert final.working_state["correction_original"] == original
            assert not final.working_state.get("correction_declined")
            assert await research.sessions.completion(owner, launch.admission.run_ref) is None
            async with app.database.transaction() as cx:
                receipts = await (
                    await cx.execute(
                        "SELECT record FROM pii.operations WHERE run_id=%s",
                        (launch.start.agent_run_id,),
                    )
                ).fetchall()
            corrected = [
                r["record"]
                for r in receipts
                if r["record"]["operation_ref"].endswith(":propose")
                and r["record"]["attribution"].get("remaining_sequence")
            ]
            assert len(corrected) == 1 and corrected[0]["status"] == "SUCCEEDED"
            assert not any(
                r["record"]["operation_ref"]
                == corrected[0]["operation_ref"].removesuffix(":propose") + ":review"
                for r in receipts
            )
            return
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert original is not None
        events = await research.sessions.events(owner, launch.admission.run_ref)
        if affordable:
            assert completion.review.assessment_ref != original["review"]["assessment_ref"]
            assert completion.disposition != "WITHHELD"
            assert any(
                e["kind"] == "research.sequence.feasibility" and e["data"]["reason"] == "FIT"
                for e in events
            )
        else:
            assert completion.model_dump(mode="json") == original
            checks = [e for e in events if e["kind"] == "research.sequence.feasibility"]
            assert checks and checks[-1]["data"]["token_shortfall"] > 0
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.exact_settlement_complete and not financial.unresolved_cost_usd
        # A cold repository sees the same settled state; no separate feasibility ledger exists.
        cold = PostgresRuntimeRepository(app.database, launch.start.versions)
        assert (
            await cold.get(owner, launch.start.agent_run_id)
        ).snapshot.usage == final.snapshot.usage

    run(exercise())


def test_crash_after_correction_receipt_before_review_replays_exact_work(monkeypatch):
    import asyncio

    from tests.runtime.integrated_research_support import application, install

    async def exercise():
        owner = Principal(user_id="runtime-test:" + uuid4().hex)
        stored = (await setup(principal=owner))[4]
        app, research, program = application(DSN, "brief-correction-sequence")
        program = program.model_copy(update={"program_ref": "sequence-crash:" + uuid4().hex})
        research.program = program
        await install(app, program)
        await set_capabilities(
            app.database,
            enable_brief_composition=True,
            enable_attention_intelligence=False,
            enable_world_knowledge=False,
        )
        await PostgresRuntimeRepository(app.database, stored.start.versions).create(
            stored.start,
            str(stored.start.input["conversation_id"]),
            evidence(
                str(stored.start.input["conversation_id"]), "turn:current", "Synthetic owned need"
            ),
            {},
        )
        service = app.runtime.execution_services[research.versions.agent_definition]
        research.orchestrator.runtime = service
        view = await research.start(owner, stored.id, stored.edit_token)
        launch = await research.sessions.launch(owner, view["run_id"])
        for _ in range(10):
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
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND record->'attribution' ? 'remaining_sequence'",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        assert len(rows) == 1 and rows[0]["record"]["status"] == "SUCCEEDED"
        paid = rows[0]["record"]
        monkeypatch.setattr(research.sessions, "event", original_event)
        cold = PostgresRuntimeRepository(app.database, launch.start.versions)
        service.repository = service.execution.operations = cold
        await service.advance(launch.start.agent_run_id)
        final = await cold.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        replay = await cold.operation(owner, launch.start.agent_run_id, paid["operation_ref"])
        assert replay.model_dump(mode="json") == paid
        async with app.database.transaction() as cx:
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.test_integrated_research_calls "
                    "WHERE operation_ref=%s",
                    (paid["operation_ref"],),
                )
            ).fetchone()
        assert count["n"] == 1
        financial = await research.sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.exact_settlement_complete and not financial.unresolved_operation_count

    run(exercise())
