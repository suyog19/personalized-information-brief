"""Reference-only effect recovery across actual independent learner completion."""

import json
import os

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.bootstrap.feedback_execution import (
    FeedbackConfiguration,
    FeedbackDispatcher,
    FeedbackExecution,
)
from pib.core.feedback import FeedbackInterpretation
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from tests.integration.test_feedback_learning import (
    Authority,
    LearningWire,
    TaskPrivacy,
    captured,
    runtime_for,
)
from tests.integration.test_research_storage import run
from tests.unit.test_feedback_adaptation import interpretation

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"),
    reason="disposable PostgreSQL required",
)


class InterpreterWire:
    def __init__(self):
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append(request)
        value = json.loads(request.input_json)
        if output_type is FeedbackInterpretation:
            result = interpretation(("USER_LEARNING", "FACT_CHECK", "PRESENTATION"))
            effects = list(result.effects)
            effects[1] = effects[1].model_copy(update={"depends_on": (0,)})
            result = result.model_copy(update={"effects": tuple(effects)}).model_dump(mode="json")
        else:
            result = {
                "verdict": "ACCEPT",
                "input_fingerprint": value["input_fingerprint"],
                "objections": [],
            }
        return ModelResponse(
            output=result,
            provider="fixture",
            model="unpaid",
            usage=ModelUsage(input_tokens=50, output_tokens=50, cost_usd=0),
        )


@pytest.mark.parametrize("learning_on", [False, True])
def test_capture_only_interpretation_and_late_effect_reconciliation(learning_on):
    async def exercise():
        db, owner, knowledge, feedback, _, sources, _ = await captured(learning_on)
        learner = LearningWire()
        learning_runtime, learning = await runtime_for(db, sources, learner)
        versions = learning.versions.model_copy(
            update={"agent_definition": "feedback-understanding-v0.1"}
        )
        interpreter = InterpreterWire()
        runtime = RuntimeService(
            repository=PostgresRuntimeRepository(db, versions),
            execution=FeedbackExecution(
                sources,
                learning,
                interpreter,
                PostgresTelemetry(db.dsn),
                0.0000004,
                0.0000016,
                TaskPrivacy(),
            ),
            authorization=Authority(),
            telemetry=PostgresTelemetry(db.dsn),
        )
        dispatcher = FeedbackDispatcher(
            sources,
            runtime,
            versions,
            FeedbackConfiguration(
                approval_ref="unpaid:" + feedback.feedback_ref,
                owner=owner,
                max_events=1,
                ceiling_usd=1,
                interpretation_limits=ResourceLimits(max_model_calls=2, max_cost_usd=0.1),
                learning_limits=ResourceLimits(max_model_calls=2, max_cost_usd=0.05),
            ),
        )
        await dispatcher.admit(owner, feedback.feedback_ref)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE feedback_ref=%s",
                    (feedback.feedback_ref,),
                )
            ).fetchone()
        event = row["request"]["agent_run_id"]
        assert (await runtime.advance(event))["status"] == "COMPLETED"
        first = await dispatcher.effects.reconcile(owner, feedback.feedback_ref)
        assert first[0].status == ("DISPATCHED" if learning_on else "DENIED")
        assert first[1].status == "BLOCKED_DEPENDENCY"
        assert first[2].status == "UNSUPPORTED"
        if learning_on:
            # Crash-equivalent window: learner commits, effect projection is still DISPATCHED.
            assert (await learning_runtime.advance(first[0].operation_ref))["status"] == "COMPLETED"
            recovered = await dispatcher.effects.reconcile(owner, feedback.feedback_ref)
            assert [r.status for r in recovered] == ["COMMITTED", "UNSUPPORTED", "UNSUPPORTED"]
            await dispatcher.effects.reconcile(owner, feedback.feedback_ref)
            assert len(await knowledge.list_active(owner)) == 1
            assert len(learner.calls) == 2
        else:
            assert not await knowledge.list_active(owner)
            assert not learner.calls
        assert len(interpreter.calls) == 2
        await dispatcher.admit(owner, feedback.feedback_ref)
        await runtime.advance(event)
        assert len(interpreter.calls) == 2

    run(exercise())
