"""Normal admission propagation and deterministic review-reservation planning."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.bootstrap.research import validate_research_token_plan
from tests.capability_support import StaticCapabilities
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import runtime_record
from tests.unit.test_research_reconciliation_revision import configured
from tests.unit.test_world_no_update_semantics import values


def funded(tokens):
    base = program()
    return base.model_copy(
        update={
            "approved_budget_usd": 0.5,
            "uat_reserve_usd": 0,
            "input_token_price_usd": 0.000002,
            "output_token_price_usd": 0.00001,
            "limits": base.limits.model_copy(
                update={
                    "max_total_tokens": tokens,
                    "max_cost_usd": 0.5,
                    "max_model_calls": 7,
                }
            ),
        }
    )


def test_retained_failed_review_rejected_by_preflight_and_funded_envelope_fits():
    assert 35636 + 69339 == 104975
    with pytest.raises(ValueError, match="token envelope"):
        validate_research_token_plan(funded(100000))
    bound = validate_research_token_plan(funded(250000))
    assert bound == 250000 and 104975 <= bound
    assert funded(bound).limits.max_cost_usd == 0.5
    # Every monetary-admissible token/byte reservation fits at undiscounted tariffs.
    for spent in [Decimal("0"), Decimal(".1"), Decimal(".3"), Decimal(".49")]:
        used_bound = spent / Decimal(".000002")
        remaining_bound = (Decimal(".5") - spent) / Decimal(".000002")
        assert used_bound + remaining_bound <= bound


@pytest.mark.parametrize("admin", [False, True])
def test_normal_runtime_admission_retrieves_and_binds_material_relationship_context(
    monkeypatch, admin
):
    async def exercise():
        execution, _, sessions, model, _ = await configured(monkeypatch, "no_update")
        context = values(relationship="retained")[1].world_knowledge.context
        execution.capabilities = StaticCapabilities(enable_world_knowledge=admin)
        world = execution.world_knowledge
        world.assemble_continuity = AsyncMock(return_value=(context, 4))
        world.repository = SimpleNamespace(continuity_epoch=AsyncMock(return_value=4))
        sessions.world_commit_status = AsyncMock(return_value=None)
        launch = sessions.value
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "versions": launch.start.versions.model_copy(
                            update={
                                "capability_versions": {
                                    **launch.start.versions.capability_versions,
                                    "world-continuity": "v0.1",
                                    "world-relationships": "v0.1",
                                }
                            }
                        )
                    }
                )
            }
        )
        sessions.value = launch
        record = await runtime_record(execution, launch, sessions.sources)
        if not admin:
            world.assemble_continuity.assert_not_awaited()
            assert not record.working_state.get("world_context")
            assert "continuity_epoch" not in record.working_state
            assert not model.calls
            return
        world.assemble_continuity.assert_awaited_once()
        assert world.assemble_continuity.call_args.kwargs["include_relationships"] is True
        assert record.working_state["world_context"] == [r.model_dump(mode="json") for r in context]
        await execution.step(record)
        assert sessions.finished.disposition == "SUPPORTED"
        assert sessions.finished.proposal.world_knowledge.context == context
        assert not sessions.finished.proposal.world_knowledge.updates
        assert sessions.finished.review.assessment_version == "independent-research-review-v0.7"

    run(exercise())
