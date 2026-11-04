"""Deployment continuation crosses real Runtime.advance and PostgreSQL checkpoints."""

import json
from types import SimpleNamespace

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap.research_execution import research_versions
from pib.runtime.execution import RuntimeService, StepResult
from pib.runtime.models import RunStatus
from tests.integration.test_integrated_research_storage import program
from tests.integration.test_postgres_runtime import DSN, run
from tests.integration.test_postgres_runtime import database as database
from tests.unit.test_evidence_gap_recovery import configured

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


def test_old_and_new_pins_continue_in_one_deployed_runtime(database, monkeypatch):
    async def exercise():
        approved = program()
        old_snapshot = research_capability_snapshot()
        old_snapshot["versions"].pop("research-evidence-gap-recovery")
        old_snapshot["versions"].pop("research-finishing-capacity", None)
        old_snapshot["versions"].pop("research-correction-context")
        cases = [
            await persisted_research(database, monkeypatch, approved, optional=snapshot)
            for snapshot in (old_snapshot, research_capability_snapshot())
        ]
        deployed = research_versions(approved)
        repo = PostgresRuntimeRepository(database, deployed)
        targets = {case[-1].agent_run_id: case[0] for case in cases}

        class ResearchDispatch:
            def step_identity(self, record):
                return targets[record.snapshot.agent_run_id].step_identity(record)

            async def step(self, record):
                target = targets[record.snapshot.agent_run_id]
                target.operations = repo
                return await target.step(record)

        runtime = RuntimeService(
            repository=repo,
            execution=ResearchDispatch(),
            authorization=cases[0][0].authorization,
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        for _, _, _, _, start in cases:
            assert start.versions == deployed
            assert (await runtime.advance(start.agent_run_id))["status"] == "RUNNING"
        # Reconstruct the repository/Runtime after both durable checkpoints.
        repo = PostgresRuntimeRepository(database, deployed)
        runtime = RuntimeService(
            repository=repo,
            execution=ResearchDispatch(),
            authorization=cases[0][0].authorization,
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        for _, sessions, _, _, start in cases:
            assert (await runtime.advance(start.agent_run_id))["status"] == "COMPLETED"
            assert sessions.finished.disposition == "QUALIFIED"
            assert (
                await repo.get(start.principal, start.agent_run_id)
            ).snapshot.versions == deployed
        assert cases[0][2].reviews == 2
        assert cases[1][2].reviews == 1

    run(exercise())


async def persisted_research(database, monkeypatch, approved, *, optional=None, mode="finish"):
    execution, _, sessions, model, tools = await configured(monkeypatch, mode, capacity="v0.2")
    # Merged-main root: this admission is persisted once, never rewritten.
    root = research_versions(approved)
    legacy = root.model_copy(
        update={
            "capability_versions": {
                **root.capability_versions,
                "research-evidence-gap-recovery": "v0.1",
                "research-finishing-capacity": "v0.1",
            }
        }
    )
    start = sessions.value.start.model_copy(
        update={
            "versions": legacy,
            "input": {
                **sessions.value.start.input,
                **({"research_capabilities": optional} if optional is not None else {}),
            },
        }
    )
    sessions.value = sessions.value.model_copy(update={"start": start, "program": approved})
    intake = await execution.prepare_start(start)
    repo = PostgresRuntimeRepository(database, legacy)
    await repo.create(
        start,
        intake.conversation_id,
        intake.evidence,
        {
            **intake.working_state,
            "observation_refs": [o.observation_ref for o in sessions.sources],
        },
    )
    record = await repo.get(start.principal, start.agent_run_id)
    await repo.checkpoint(
        record.model_copy(
            update={
                "snapshot": record.snapshot.model_copy(
                    update={"revision": 1, "status": RunStatus.RUNNING}
                )
            }
        ),
        0,
    )
    return execution, sessions, model, tools, start


@pytest.mark.parametrize(
    "style,behavior",
    [
        ("absent", "finish"),
        ("legacy", "finish"),
        ("new", "finish"),
        ("new", "search"),
        ("new", "invalid"),
        ("new", "stale"),
    ],
)
def test_pre_correction_checkpoint_advances_under_current_deployment(
    database, monkeypatch, style, behavior
):
    async def exercise():
        from pib.core.evidence_gap_recovery import material_gap_references
        from pib.core.research_review import IndependentResearchReview

        approved = program()
        snapshot = None if style == "absent" else research_capability_snapshot()
        if style == "legacy":
            snapshot["versions"].pop("research-evidence-gap-recovery")
            snapshot["versions"].pop("research-finishing-capacity", None)
            snapshot["versions"].pop("research-correction-context")
        execution, sessions, model, tools, start = await persisted_research(
            database,
            monkeypatch,
            approved,
            optional=snapshot,
            mode="finish" if behavior == "finish" else "search",
        )
        admitted = start.model_dump(mode="json")
        original_sources = sessions.sources
        original_generate = model.generate

        async def generate(request, output_type):
            response = await original_generate(request, output_type)
            body = json.loads(request.input_json)
            if body.get("gap_recovery") and response.output.get("action") == "search":
                refs = [
                    r["requirement_ref"]
                    for r in body["gap_recovery"]["requirements"]
                    if r["requirement_ref"]
                ]
                response.output["gaps"] = ["A paraphrased description of the missing comparison."]
                response.output["requirement_refs"] = (
                    ["fabricated:requirement"]
                    if behavior == "invalid"
                    else [
                        next(
                            r
                            for r in material_gap_references(
                                retained.model_copy(update={"assessment_ref": "older:review"})
                            )
                            if r
                        )
                    ]
                    if behavior == "stale"
                    else refs[:1]
                )
            return response

        model.generate = generate

        # Controlled discovery returns locators only; HTML selection belongs to inspection.
        async def discover(
            record,
            context,
            decision,
            state,
            action_ref,
            operations,
            gate,
            context_check,
            *,
            html_selection=False,
        ):
            tools.append(decision.query)
            return StepResult(working_state=state)

        monkeypatch.setattr(execution, "_discover", discover)
        current_repo = PostgresRuntimeRepository(database, research_versions(approved))
        execution.operations = current_repo
        runtime = RuntimeService(
            repository=current_repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        first = await runtime.advance(start.agent_run_id)
        stored = await current_repo.get(start.principal, start.agent_run_id)
        assert first["status"] == "RUNNING", stored.snapshot.error
        expected = "v0.2" if style == "new" else "v0.1"
        assert (
            component_versions(sessions.value.start)["research-evidence-gap-recovery"] == expected
        )
        assert stored.working_state["gap_recovery_original"]
        retained = IndependentResearchReview.model_validate(
            stored.working_state["gap_recovery_original"]["review"]
        )
        # Cold Runtime/repository reload: this uses the persisted checkpoint, not a fixture copy.
        restarted = PostgresRuntimeRepository(database, research_versions(approved))
        execution.operations = restarted
        resumed = RuntimeService(
            repository=restarted,
            execution=execution,
            authorization=execution.authorization,
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        for _ in range(5):
            result = await resumed.advance(start.agent_run_id)
            if result["status"] != "RUNNING":
                break
        assert result["status"] == "COMPLETED", (
            await restarted.get(start.principal, start.agent_run_id)
        ).snapshot.error
        assert sessions.finished.disposition == "QUALIFIED"
        assert model.reviews == (1 if style == "new" and behavior != "search" else 2)
        assert any("gap-recovery-v0.2" in r.prompt_version for r in model.calls) == (style == "new")
        assert sessions.value.start.model_dump(mode="json") == admitted
        assert sessions.sources == original_sources
        assert (
            await restarted.get(start.principal, start.agent_run_id)
        ).snapshot.versions == start.versions
        if behavior == "search":
            assert len(tools) == 3
        if behavior in {"invalid", "stale"}:
            assert not tools
            assert sessions.finished.review == retained

    run(exercise())


@pytest.mark.parametrize(
    "capability", ["research-evidence-gap-recovery", "research-finishing-capacity"]
)
def test_broken_root_v02_is_still_rejected_by_actual_runtime(database, monkeypatch, capability):
    async def exercise():
        approved = program()
        execution, _, model, _, start = await persisted_research(database, monkeypatch, approved)
        root = research_versions(approved)
        broken = root.model_copy(
            update={
                "capability_versions": {
                    **root.capability_versions,
                    capability: "v0.2",
                }
            }
        )
        repo = PostgresRuntimeRepository(database, broken)
        runtime = RuntimeService(
            repository=repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=SimpleNamespace(emit=lambda e: None),
        )
        assert (await runtime.advance(start.agent_run_id))["status"] == "FAILED"
        record = await repo.get(start.principal, start.agent_run_id)
        assert record.snapshot.error.code == "VERSION_INCOMPATIBLE"
        assert not model.calls
        assert record.snapshot.versions == start.versions

    run(exercise())


@pytest.mark.parametrize("receipt_state", ["STARTED", "SUCCEEDED", "AMBIGUOUS_FAILED"])
def test_runtime_continuation_preserves_legacy_paid_identity_without_redispatch(
    database, monkeypatch, receipt_state
):
    import asyncio

    from pib.agents.research.agent import ResearchAgent
    from pib.agents.research.models import ResearchInput
    from pib.core.errors import PortError
    from pib.core.research_review import IndependentResearchReview
    from pib.model.models import ModelResponse, ModelUsage
    from pib.runtime.model import DurableModelGateway
    from tests.unit.test_research_agent import context

    class Provider:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            if receipt_state == "STARTED":
                raise asyncio.CancelledError()  # Crash after reservation, before receipt.
            if receipt_state == "AMBIGUOUS_FAILED":
                from pib.model.execution import execution_failure

                raise execution_failure(
                    OSError("Controlled unknown fixture outcome"), request, "DISPATCH"
                )
            return ModelResponse(
                output={"action": "finish", "skill": "synthesis", "summary": "Stop honestly"},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=10, output_tokens=4),
            )

    async def exercise():
        approved = program()
        execution, sessions, _, _, start = await persisted_research(database, monkeypatch, approved)
        old_repo = PostgresRuntimeRepository(database, start.versions)
        execution.operations = old_repo
        telemetry = SimpleNamespace(emit=lambda event: None)
        original_runtime = RuntimeService(
            repository=old_repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=telemetry,
        )
        assert (await original_runtime.advance(start.agent_run_id))["status"] == "RUNNING"
        checkpoint = await old_repo.get(start.principal, start.agent_run_id)
        review = IndependentResearchReview.model_validate(
            checkpoint.working_state["gap_recovery_original"]["review"]
        )
        legacy_context = context().model_copy(update={"gap_recovery": review.sufficiency})
        # This context checkpoint exists before the historical fixture operation.
        await old_repo.checkpoint(
            checkpoint.model_copy(
                update={
                    "snapshot": checkpoint.snapshot.model_copy(
                        update={"revision": checkpoint.snapshot.revision + 1}
                    ),
                    "working_state": {
                        **checkpoint.working_state,
                        "legacy_context": legacy_context.model_dump(mode="json"),
                    },
                }
            ),
            checkpoint.snapshot.revision,
        )

        def gateway(repo, provider):
            return DurableModelGateway(
                provider=provider,
                repository=repo,
                principal=start.principal,
                agent_run_id=start.agent_run_id,
                conversation_id=checkpoint.conversation_id,
                versions=repo.deployed_versions,
                telemetry=telemetry,
                input_token_price_usd=0.000002,
                output_token_price_usd=0.000010,
            )

        provider = Provider()
        old_agent = ResearchAgent(model=gateway(old_repo, provider), max_output_tokens=128)
        operation_ref = "legacy:recovery:decide"
        if receipt_state == "SUCCEEDED":
            await old_agent.decide(legacy_context, operation_ref=operation_ref)
        else:
            with pytest.raises(asyncio.CancelledError if receipt_state == "STARTED" else PortError):
                await old_agent.decide(legacy_context, operation_ref=operation_ref)
        assert provider.calls == 1
        original_receipt = await old_repo.operation(
            start.principal, start.agent_run_id, operation_ref
        )
        before = await old_repo.get(start.principal, start.agent_run_id)

        class NoRedispatch:
            calls = 0

            async def generate(self, request, output_type):
                self.calls += 1
                raise AssertionError("Historical paid identity must not dispatch again")

        current = PostgresRuntimeRepository(database, research_versions(approved))
        no_redispatch = NoRedispatch()

        class LegacyDecisionStep:
            def step_identity(self, record):
                return "legacy-recovery-continuation"

            async def step(self, record):
                restored = ResearchInput.model_validate(record.working_state["legacy_context"])
                await ResearchAgent(
                    model=gateway(current, no_redispatch), max_output_tokens=128
                ).decide(restored, operation_ref=operation_ref)
                return StepResult(
                    working_state=record.working_state, result_ref="fixture:retained-decision"
                )

        runtime = RuntimeService(
            repository=current,
            execution=LegacyDecisionStep(),
            authorization=execution.authorization,
            telemetry=telemetry,
        )
        outcome = await runtime.advance(start.agent_run_id)
        after = await current.get(start.principal, start.agent_run_id)
        assert outcome["status"] == ("COMPLETED" if receipt_state == "SUCCEEDED" else "FAILED")
        if receipt_state != "SUCCEEDED":
            assert after.snapshot.error.code != "VERSION_INCOMPATIBLE"
        assert no_redispatch.calls == 0
        assert (
            await current.operation(start.principal, start.agent_run_id, operation_ref)
            == original_receipt
        )
        for field in (
            "model_calls",
            "input_tokens",
            "output_tokens",
            "reserved_tokens",
            "reserved_cost_usd",
            "cost_usd",
        ):
            assert getattr(after.snapshot.usage, field) == getattr(before.snapshot.usage, field)
        assert after.working_state["legacy_context"] == before.working_state["legacy_context"]
        assert (
            after.working_state["gap_recovery_original"]
            == before.working_state["gap_recovery_original"]
        )
        assert sessions.value.start == start

    run(exercise())
