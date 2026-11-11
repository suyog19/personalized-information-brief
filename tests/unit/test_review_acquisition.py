"""Activation and bounded financial envelope, never semantic acceptance evidence."""

import asyncio

import pytest

from pib.agents.research.models import ResearchDecision
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.application.research_sequence import ResearchSequence
from pib.core.errors import PortError
from pib.core.research_remedy import acquisition_requirement_refs
from pib.core.research_review import ResearchCompletion
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from tests.review_remedy_support import remedy_fixture
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_research_sequence import record, request, sequence


def bounded(actions=3):
    return ResearchSequence(
        {"synthesis": 2, "evaluation": 2, "decision": 2},
        OutputCapacityPolicy(),
        provider="fixture",
        input_price=0.000001,
        output_price=0.000002,
        scope="scope",
        funding="funding",
        context="context",
        acquisition_actions=actions,
        tool_cost_usd=0.007,
    )


@pytest.mark.parametrize("actions", [1, 2, 3])
@pytest.mark.parametrize("batch", [False, True])
def test_acquisition_counts_tools_decisions_steps_and_retains_finishing(actions, batch):
    budget = bounded(actions)
    policy = budget.policy
    req = policy.prepare(request("decide"), ResearchDecision)
    initial = budget.demand(req, ResearchDecision)
    assert initial.tail_tool_calls == initial.tail_steps == actions
    assert initial.tail_model_calls == 4 + 2 + actions - 1

    class Provider:
        async def generate(self, request, output_type):
            return ModelResponse(output={}, provider="fixture", model="fixture", usage=ModelUsage())

    asyncio.run(budget.wrap(Provider()).generate(req, ResearchDecision))
    executed = actions if batch else 1
    budget.finish_acquisition_decision(executed)
    for index in range(executed):
        ref = f"tool:{index}"
        demand = budget.tool_demand(ref, 0.007)
        assert demand.tail_tool_calls == actions - index - 1
        assert demand.tail_model_calls == 6 + actions - executed
        budget.claim_tool(ref)
        budget.claim_tool(ref)  # Same claim never consumes another slot.
    budget.finish_acquisition()
    assert budget.roles == {"synthesis": 2, "evaluation": 2, "decision": 2}
    assert budget.tool_calls == budget.tail_steps == 0


@pytest.mark.parametrize("cost", [float("inf"), float("nan"), -1])
def test_invalid_tool_bound_is_not_a_financial_estimate(cost):
    with pytest.raises(ValueError):
        ResearchSequence(
            {},
            OutputCapacityPolicy(),
            provider="fixture",
            input_price=0,
            output_price=0,
            scope="scope",
            funding="funding",
            context="context",
            acquisition_actions=1,
            tool_cost_usd=cost,
        )


@pytest.mark.parametrize("resource", ["TOKENS", "MODEL_CALLS", "TOOL_CALLS", "STEPS", "COST"])
def test_current_tool_and_whole_tail_enforce_every_runtime_limit(resource):
    from pib.runtime.feasibility import check_sequence_capacity

    budget = bounded()
    plan = budget.tool_demand("tool:bounded", 0.007)
    current = record(available=1000000)
    thresholds = {
        "max_total_tokens": plan.tail_tokens,
        "max_model_calls": plan.tail_model_calls,
        "max_tool_calls": 1 + plan.tail_tool_calls,
        "max_steps": plan.tail_steps,
        "max_cost_usd": 0.007 + plan.tail_cost_usd,
    }
    current = current.model_copy(update={"limits": current.limits.model_copy(update=thresholds)})
    check_sequence_capacity(current, plan, 0, 0.007, model_calls=0, tool_calls=1)
    key = {
        "TOKENS": "max_total_tokens",
        "MODEL_CALLS": "max_model_calls",
        "TOOL_CALLS": "max_tool_calls",
        "STEPS": "max_steps",
        "COST": "max_cost_usd",
    }[resource]
    smaller = current.model_copy(
        update={
            "limits": current.limits.model_copy(
                update={key: thresholds[key] - (0.000001 if resource == "COST" else 1)}
            )
        }
    )
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_" + resource):
        check_sequence_capacity(smaller, plan, 0, 0.007, model_calls=0, tool_calls=1)


def test_no_implicit_activation_or_legacy_plan_change():
    assert "research-review-acquisition" not in research_capability_snapshot()["versions"]
    legacy = sequence(record(), OutputCapacityPolicy())
    assert legacy.tool_calls == legacy.tail_steps == 0
    for cost in [0.008, 1]:
        with pytest.raises(PortError, match="CORRECTION_SEQUENCE_UNKNOWN"):
            bounded().tool_demand("tool", cost)


@pytest.mark.parametrize(
    "missing",
    [
        None,
        "research-review-remedy",
        "research-sequence-feasibility",
        "research-evidence-gap-recovery",
        "root",
    ],
)
def test_activation_requires_complete_existing_capability_contract(missing):
    _, stored, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"].update(
        {
            "research-review-remedy": "v0.1",
            "research-sequence-feasibility": "v0.1",
            "research-review-acquisition": "v0.1",
        }
    )
    versions = stored.start.versions.model_copy(
        update={
            "capability_versions": {
                **stored.start.versions.capability_versions,
                "research-revision": "v0.2",
                "evidence-sufficiency": "v0.1",
            }
        }
    )
    if missing == "root":
        versions = versions.model_copy(
            update={
                "capability_versions": {
                    **versions.capability_versions,
                    "research-review-acquisition": "v0.1",
                }
            }
        )
    elif missing:
        snapshot["versions"].pop(missing)
    start = stored.start.model_copy(
        update={"input": {"research_capabilities": snapshot}, "versions": versions}
    )
    if missing:
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)
    else:
        assert component_versions(start)["research-review-acquisition"] == "v0.1"


@pytest.mark.parametrize(
    "defect", ["none", "foreign-review", "digest", "row", "duplicate", "established"]
)
def test_targets_bind_exact_review_and_only_classified_missing_rows(monkeypatch, defect):
    async def exercise():
        execution, current, *_ = await remedy_fixture(monkeypatch, missing=True)
        result = await execution.step(current)
        completion = ResearchCompletion.model_validate(result.working_state["correction_original"])
        from pib.core.research_remedy import ReviewRemedyCheckpoint

        decision = ReviewRemedyCheckpoint.model_validate(
            result.working_state["review_remedy"]
        ).decision
        if defect == "foreign-review":
            decision = decision.model_copy(update={"review_ref": "foreign-review"})
        elif defect == "digest":
            decision = decision.model_copy(update={"review_fingerprint": "0" * 64})
        elif defect == "row":
            decision = decision.model_copy(update={"requirement_refs": ("gap:foreign:0",)})
        elif defect == "duplicate":
            decision = decision.model_copy(
                update={"requirement_refs": decision.requirement_refs * 2}
            )
        elif defect == "established":
            # Keep the expected digest but target a non-missing retained row.
            first = decision.requirement_refs[0].rsplit(":", 1)[0] + ":0"
            decision = decision.model_copy(update={"requirement_refs": (first,)})
        if defect == "none":
            assert any(acquisition_requirement_refs(completion, decision))
        else:
            with pytest.raises(ValueError):
                acquisition_requirement_refs(completion, decision)

    asyncio.run(exercise())
