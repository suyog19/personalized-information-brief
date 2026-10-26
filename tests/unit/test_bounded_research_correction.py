"""Versioned retained-evidence correction through existing researcher/reviewer ports."""

import json
from unittest.mock import AsyncMock

import pytest

from pib.agents.research.agent import research_input_json
from pib.agents.research.models import ResearchDecision
from pib.bootstrap.research_execution import correction_capacity_reason, finishing_model_calls
from pib.core.errors import PortError
from pib.core.research_correction import ResearchCorrectionFeedback
from pib.core.research_review import ResearchReviewIssue
from tests.presentation_support import run
from tests.unit.test_research_agent import context
from tests.unit.test_research_reconciliation_revision import configured


async def bounded(monkeypatch, mode="repair"):
    execution, record, sessions, model, authorization = await configured(monkeypatch, mode)

    # The inherited fixture bypasses durability; retain the new admission hook here.
    def gateway(**kwargs):
        class CheckedModel:
            async def generate(self, request, output_type):
                if kwargs.get("admission_check"):
                    await kwargs["admission_check"](request, output_type)
                return await kwargs["provider"].generate(request, output_type)

        return CheckedModel()

    monkeypatch.setattr("pib.bootstrap.research_execution.DurableModelGateway", gateway)
    versions = record.snapshot.versions.model_copy(
        update={
            "capability_versions": {
                **record.snapshot.versions.capability_versions,
                "research-revision": "v0.2",
            }
        }
    )
    sessions.value = sessions.value.model_copy(
        update={"start": sessions.value.start.model_copy(update={"versions": versions})}
    )
    record = record.model_copy(
        update={
            "snapshot": record.snapshot.model_copy(update={"versions": versions}),
            "limits": record.limits.model_copy(update={"max_tool_calls": 0}),
        }
    )
    execution.tools.execute = AsyncMock(side_effect=AssertionError("No correction tool dispatch"))
    return execution, record, sessions, model


@pytest.mark.parametrize("mode,disposition", [("repair", "SUPPORTED"), ("persistent", "WITHHELD")])
def test_correction_with_zero_tool_allowance_is_independently_reviewed_once(
    monkeypatch, mode, disposition
):
    async def exercise():
        execution, record, sessions, model = await bounded(monkeypatch, mode)
        first = await execution.step(record)
        assert first.result_ref is None and sessions.finished is None
        feedback = ResearchCorrectionFeedback.model_validate(
            first.working_state["correction_feedback"]
        )
        assert feedback.issues and feedback.issues[0].observation_refs
        assert first.working_state["objections"] == []
        initial_calls = len(model.calls)
        second = await execution.step(
            record.model_copy(update={"working_state": first.working_state})
        )
        assert second.result_ref and model.reviews == 2
        assert sessions.finished.disposition == disposition
        assert all(t is not ResearchDecision for _, t, _ in model.calls[initial_calls:])
        revised = model.calls[initial_calls][2]
        assert revised["correction_feedback"] == feedback.model_dump(mode="json")
        assert revised["remaining_actions"] == 0
        assert model.calls[-1][2]["correction_feedback"] == feedback.model_dump(mode="json")
        assert any(e.kind == "research.correction.completed" for e in sessions.events)
        execution.tools.execute.assert_not_awaited()

    run(exercise())


def test_feedback_preserves_all_thirty_cited_issues_and_refuses_overflow():
    issue = ResearchReviewIssue(
        severity="MATERIAL",
        category="support",
        summary="Missing qualification",
        finding_refs=("finding:1",),
        observation_refs=("observation:1",),
    )
    feedback = ResearchCorrectionFeedback(
        assessment_ref="review:1", assessment_fingerprint="a" * 64, issues=(issue,) * 30
    )
    assert len(feedback.issues) == 30
    assert all(i.finding_refs and i.observation_refs for i in feedback.issues)
    with pytest.raises(ValueError, match="32768"):
        feedback.model_validate(
            {
                **feedback.model_dump(),
                "issues": [{**issue.model_dump(), "summary": "x" * 8000} for _ in range(30)],
            }
        )


def test_absent_feedback_preserves_legacy_input_serialization():
    assert "correction_feedback" not in json.loads(research_input_json(context()))


def test_six_calls_cannot_admit_correction_and_two_composition_attempts(monkeypatch):
    async def exercise():
        _, record, _, _ = await bounded(monkeypatch)
        record = record.model_copy(
            update={
                "limits": record.limits.model_copy(update={"max_model_calls": 20}),
                "snapshot": record.snapshot.model_copy(
                    update={"usage": record.snapshot.usage.model_copy(update={"model_calls": 14})}
                ),
            }
        )
        calls = finishing_model_calls(composition=True, attention=True, composition_attempts=2)
        assert calls == 8
        assert correction_capacity_reason(record, calls) == "MODEL_CALL_HEADROOM"
        assert finishing_model_calls(composition=True, attention=True, correction=True) == 10

    run(exercise())


def test_changed_feedback_cannot_dispatch_or_publish(monkeypatch):
    async def exercise():
        execution, record, sessions, model = await bounded(monkeypatch)
        first = await execution.step(record)
        working = dict(first.working_state)
        working["correction_feedback"] = {
            **working["correction_feedback"],
            "assessment_fingerprint": "b" * 64,
        }
        count = len(model.calls)
        with pytest.raises(PortError, match="CORRECTION_ORIGINAL_MISMATCH"):
            await execution.step(record.model_copy(update={"working_state": working}))
        assert len(model.calls) == count and sessions.finished is None

    run(exercise())


def test_final_reserved_step_is_executable_but_no_further_step_is_admitted(monkeypatch):
    async def exercise():
        _, record, _, _ = await bounded(monkeypatch)
        record = record.model_copy(
            update={
                "snapshot": record.snapshot.model_copy(
                    update={
                        "usage": record.snapshot.usage.model_copy(
                            update={"steps": record.limits.max_steps}
                        )
                    }
                )
            }
        )
        assert correction_capacity_reason(record, 2) == "STEP_HEADROOM"
        assert correction_capacity_reason(record, 2, additional_steps=0) is None

    run(exercise())


@pytest.mark.parametrize("resource", ["calls", "tokens", "cost"])
def test_predispatch_capacity_decline_retains_original_independent_veto(monkeypatch, resource):
    async def exercise():
        execution, record, sessions, model = await bounded(monkeypatch)
        first = await execution.step(record)
        calls = len(model.calls)
        changes = {
            "calls": {"model_calls": record.limits.max_model_calls},
            "tokens": {"input_tokens": record.limits.max_total_tokens},
            "cost": {"cost_usd": record.limits.max_cost_usd},
        }[resource]
        current = record.model_copy(
            update={
                "working_state": first.working_state,
                "snapshot": record.snapshot.model_copy(
                    update={
                        "usage": record.snapshot.usage.model_copy(update=changes),
                    }
                ),
            }
        )
        result = await execution.step(current)
        assert result.result_ref and len(model.calls) == calls
        assert sessions.finished.disposition == "WITHHELD"
        assert (
            sessions.finished.review.assessment_ref
            == first.working_state["correction_original"]["review"]["assessment_ref"]
        )
        assert any(e.kind == "research.correction.declined" for e in sessions.events)
        execution.tools.execute.assert_not_awaited()

    run(exercise())
