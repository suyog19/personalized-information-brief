"""Exercise production step transitions with synthetic semantic/provider ports."""

import json

import pytest

from pib.agents.research.agent import research_investigation_binding
from pib.agents.research.models import ResearchDecision
from pib.core.errors import ErrorCategory, PortError
from pib.core.evidence_gap_recovery import material_gaps, recovery_remaining
from pib.core.research import ResearchPublication
from pib.core.research_sufficiency import SufficiencyReview
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import StepResult
from pib.runtime.policy import fail
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_sufficiency import audit_fixture


class GapModel:
    def __init__(self, proposal, sources, mode):
        self.proposal, self.sources, self.mode = proposal, sources, mode
        self.calls, self.reviews, self.decisions = [], 0, 0

    async def generate(self, request, output_type):
        payload = json.loads(request.input_json)
        self.calls.append(request)
        if issubclass(output_type, ResearchDecision):
            self.decisions += 1
            output = {
                "action": "finish",
                "skill": "synthesis",
                "summary": "Further research is unlikely to improve the qualified result.",
            }
            if payload.get("gap_recovery") and self.mode in {"search", "duplicate", "out_of_scope"}:
                output = {
                    "action": "search",
                    "skill": "discovery",
                    "summary": "Inspect another authorized primary source to resolve "
                    "the missing material comparison.",
                    "query": "same query"
                    if self.mode == "duplicate"
                    else f"targeted gap query {self.decisions}",
                    "gaps": [
                        "Supported requirement"
                        if self.mode == "out_of_scope"
                        else "Missing comparison"
                    ],
                }
        elif output_type is ResearchPublication:
            output = self.proposal.model_dump(mode="json")
            output["outcome"]["evaluated_at"] = payload["observed_at"]
            output["briefing"]["observed_through"] = payload["observed_at"]
            output["outcome"]["assessment"] = "PARTIAL"
            output["outcome"]["unmet_requirements"] = ["Missing comparison"]
        else:
            self.reviews += 1
            audit = audit_fixture(self.proposal, self.sources)
            audit["requirements"].append(
                {
                    "requirement": "Missing comparison",
                    "status": "UNAVAILABLE",
                    "material": True,
                    "reported_faithfully": True,
                    "observation_refs": [],
                    "explanation": "The authorized evidence supports a useful finding "
                    "but not this comparison.",
                }
            )
            audit["stopping"] = "LIMITED"
            output = {
                "verdict": "QUALIFY",
                "summary": "Useful partial evidence, comparison unavailable",
                "sufficiency": audit,
            }
        return ModelResponse(
            output=output, provider="synthetic", model="fixture", usage=ModelUsage()
        )


async def configured(monkeypatch, mode, *, capacity="v0.1", gap_version="v0.1"):
    from pib.application.research_capabilities import research_capability_snapshot

    execution, launch, _, _, old_model, sessions, sources = fixture(monkeypatch)
    launch = launch.model_copy(
        update={
            "start": launch.start.model_copy(
                update={
                    "versions": launch.start.versions.model_copy(
                        update={
                            "capability_versions": {
                                "research-finishing-capacity": capacity,
                                "research-evidence-gap-recovery": "v0.1",
                                "evidence-sufficiency": "v0.1",
                                "research-revision": "v0.2",
                            }
                        }
                    )
                }
            )
        }
    )
    if gap_version == "v0.2":
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "research_capabilities": research_capability_snapshot(
                                inspection_feedback=False,
                                html_selection=False,
                                pdf_inspection=False,
                            ),
                        }
                    }
                )
            }
        )
    sessions.value = launch
    model = GapModel(old_model.proposal, sources, mode)
    execution.model = model
    tools = []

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
        assert not html_selection  # This fixture is an unchanged legacy admission.
        tools.append(decision.query)
        return StepResult(working_state=state)

    monkeypatch.setattr(execution, "_discover", discover)
    record = await runtime_record(execution, launch, sources)
    return execution, record, sessions, model, tools


@pytest.mark.parametrize(
    "mode,expected_tools", [("search", 3), ("finish", 0), ("duplicate", 0), ("out_of_scope", 0)]
)
@pytest.mark.parametrize("capacity", ["v0.1", "v0.2"])
def test_single_pass_persists_across_serialized_resumption_and_never_restarts(
    monkeypatch, mode, expected_tools, capacity
):
    async def exercise():
        execution, record, sessions, model, tools = await configured(
            monkeypatch, mode, capacity=capacity
        )
        if mode == "duplicate":
            record.working_state["investigation_action_keys"] = ["search:same query"]
        result = await execution.step(record)
        assert result.result_ref is None and result.working_state["gap_recovery_used"] is True
        baseline = result.working_state["gap_recovery_original"]
        assert material_gaps(sessions.finished.review) == () if sessions.finished else True
        for _ in range(6):
            # Real JSON serialization discards Python identity: allowance is durable data.
            record = record.model_copy(
                update={"working_state": json.loads(json.dumps(result.working_state))}
            )
            result = await execution.step(record)
            if result.result_ref:
                break
        assert result.result_ref and sessions.finished.disposition == "QUALIFIED"
        assert len(tools) == expected_tools
        assert result.working_state["gap_recovery_actions"] == expected_tools
        assert result.working_state["gap_recovery_original"] == baseline
        assert model.reviews == 2
        assert len([e for e in sessions.events if e.kind == "research.gap-recovery.admission"]) == 1
        original_findings = baseline["proposal"]["outcome"]["findings"]
        assert (
            sessions.finished.proposal.outcome.model_dump(mode="json")["findings"]
            == original_findings
        )

    run(exercise())


def test_gap_audit_is_part_of_independent_investigation_binding(monkeypatch):
    async def exercise():
        execution, record, _, model, _ = await configured(monkeypatch, "finish")
        result = await execution.step(record)
        audit = SufficiencyReview.model_validate(
            result.working_state["gap_recovery_original"]["review"]["sufficiency"]
        )
        from tests.unit.test_research_agent import context

        before = context()
        after = before.model_copy(update={"gap_recovery": audit})
        body, digest = research_investigation_binding(after)
        assert body["gap_recovery"] == audit.model_dump(mode="json")
        assert digest != research_investigation_binding(before)[1]

    run(exercise())


def test_allowance_cannot_reset_or_exceed_three():
    assert recovery_remaining(used=True, actions=3, ordinary_remaining=20) == 0
    assert recovery_remaining(used=True, actions=2, ordinary_remaining=20) == 1
    with pytest.raises(ValueError):
        recovery_remaining(used=False, actions=1, ordinary_remaining=20)


@pytest.mark.parametrize("mode", ["unpaid", "unknown", "new_evidence", "fresh_review"])
@pytest.mark.parametrize("capacity", ["v0.1", "v0.2"])
@pytest.mark.parametrize("gap_version", ["v0.1", "v0.2"])
def test_only_unpaid_refusal_before_new_evidence_or_judgment_can_reuse_baseline(
    monkeypatch, mode, capacity, gap_version
):
    async def exercise():
        execution, record, sessions, model, _ = await configured(
            monkeypatch, "finish", capacity=capacity, gap_version=gap_version
        )
        first = await execution.step(record)
        record = record.model_copy(update={"working_state": first.working_state})
        old_count = len(model.calls)
        if mode == "new_evidence":
            sessions.sources = (
                *sessions.sources,
                sessions.sources[0].model_copy(update={"observation_ref": "new-negative-evidence"}),
            )
        if mode == "fresh_review":
            record.working_state["gap_recovery_evaluated"] = True
        original_step = execution._research_step

        async def refused(current):
            if current.working_state.get("gap_recovery_declined"):
                return await original_step(current)
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED,
                "PROVIDER_UNKNOWN" if mode == "unknown" else "GAP_CAPACITY_TOKEN_RESERVATION",
                str(current.working_state["run_ref"])
                + ":"
                + execution.step_identity(current)
                + ":decide",
            )

        monkeypatch.setattr(execution, "_research_step", refused)
        if mode != "unpaid":
            with pytest.raises(PortError):
                await execution.step(record)
            assert sessions.finished is None
        else:
            final = await execution.step(record)
            assert final.result_ref and sessions.finished.disposition == "QUALIFIED"
            assert (
                sessions.finished.model_dump(mode="json")
                == first.working_state["gap_recovery_original"]
            )
        assert len(model.calls) == old_count  # No replay or invented review on fallback.

    run(exercise())
