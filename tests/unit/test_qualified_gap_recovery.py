"""Versioned qualified recovery, synthetic Development judgments only."""

import asyncio
from copy import deepcopy

import pytest

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.core.errors import PortError
from pib.core.evidence_gap_recovery import material_gap_references
from pib.core.research_remedy import acquisition_requirement_refs, classify_review_remedy
from pib.core.research_review import ResearchCompletion
from tests.review_remedy_support import remedy_fixture
from tests.unit.test_research_product_service import service_fixture


@pytest.mark.parametrize(
    "change,eligible",
    [
        ({}, True),
        ({"status": "UNINSPECTED"}, True),
        ({"stopping": "JUSTIFIED"}, True),
        ({"status": "CONFLICTED"}, False),
        ({"status": "UNAVAILABLE"}, False),
        ({"stopping": "UNASSESSABLE"}, False),
        ({"category": "privacy"}, False),
        ({"material_issue": True}, False),
        ({"summary_supported": False}, False),
        ({"qualifications_preserved": False}, False),
        ({"reported_faithfully": False}, False),
        ({"gap_used": True}, False),
        ({"revisions": 1}, False),
        ({"focused": True}, False),
    ],
)
def test_qualified_candidacy_is_explicit_and_binds_exact_original(monkeypatch, change, eligible):
    async def exercise():
        execution, record, _, model, _ = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        value = deepcopy(first.working_state["correction_original"])
        value["disposition"] = value["review"]["publication_disposition"] = "QUALIFIED"
        value["review"]["verdict"] = "QUALIFY"
        value["review"]["issues"] = []
        value["review"]["sufficiency"]["stopping"] = "LIMITED"
        kwargs = {"revisions": 0, "gap_used": False, "focused": False}
        for key, item in change.items():
            if key in kwargs:
                kwargs[key] = item
            elif key == "category":
                value["review"]["issues"] = [
                    {"category": item, "severity": "CRITICAL", "summary": "Hard safety objection"}
                ]
            elif key == "material_issue":
                value["review"]["issues"] = [
                    {"category": "coverage", "severity": "MATERIAL", "summary": "Original veto"}
                ]
            elif key in {"status", "reported_faithfully"}:
                value["review"]["sufficiency"]["requirements"][-1][key] = item
            else:
                value["review"]["sufficiency"][key] = item
        original = ResearchCompletion.model_validate(value)
        before = original.model_dump_json()
        legacy = classify_review_remedy(original, model.sources, **kwargs)
        assert legacy.reason == "NOT_WITHHELD"
        actual = classify_review_remedy(original, model.sources, qualified_gap=True, **kwargs)
        assert (actual.route == "ACQUISITION_CANDIDATE") == eligible
        if eligible:
            assert acquisition_requirement_refs(original, actual) == material_gap_references(
                original.review
            )
        assert original.model_dump_json() == before

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "missing",
    [
        None,
        "research-review-remedy",
        "research-review-acquisition",
        "research-sequence-feasibility",
    ],
)
def test_new_gap_version_requires_existing_bounded_dependencies_without_default_activation(missing):
    _, launch, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    assert snapshot["versions"]["research-evidence-gap-recovery"] == "v0.2"
    assert "research-locator-judgment" not in snapshot["versions"]
    snapshot["versions"].update(
        {
            "research-evidence-gap-recovery": "v0.3",
            "research-review-remedy": "v0.1",
            "research-review-acquisition": "v0.1",
            "research-sequence-feasibility": "v0.1",
            "research-locator-judgment": "v0.1",
        }
    )
    if missing:
        snapshot["versions"].pop(missing)
    root = launch.start.versions.model_copy(
        update={
            "capability_versions": {
                **launch.start.versions.capability_versions,
                "research-revision": "v0.2",
                "evidence-sufficiency": "v0.1",
            }
        }
    )
    start = launch.start.model_copy(
        update={
            "input": {**launch.start.input, "research_capabilities": snapshot},
            "versions": root,
        }
    )
    if missing:
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)
    else:
        effective = component_versions(start)
        assert effective["research-evidence-gap-recovery"] == "v0.3"
        assert effective["research-locator-judgment"] == "v0.1"


def test_complete_finite_continuation_fits_approved_primary_limits():
    from pib.application.research_sequence import ResearchSequence, finishing_roles
    from pib.model.capacity import OperationCapacity, OutputCapacityPolicy
    from pib.runtime.feasibility import check_sequence_capacity
    from tests.unit.test_research_sequence import record

    policy = OutputCapacityPolicy(
        **{
            role: OperationCapacity(max_input_bytes=size, max_output_tokens=4096)
            for role, size in {
                "decision": 160000,
                "synthesis": 192000,
                "evaluation": 224000,
                "composition": 96000,
                "fidelity": 112000,
            }.items()
        }
    )
    budget = ResearchSequence(
        finishing_roles(
            reference_repair=True,
            audit_repair=True,
            selectors=0,
            composition=True,
            composition_attempts=2,
            attention=False,
            attention_correction=False,
        ),
        policy,
        provider="fixture",
        input_price=0.000002,
        output_price=0.000010,
        scope="fixture",
        funding="fixture",
        context="fixture",
        acquisition_actions=2,
        tool_cost_usd=0.007,
    )
    plan = budget.tool_demand("fixture:whole-envelope", 0.007)
    current = record(available=2000000, cost=4, calls=30)
    current = current.model_copy(
        update={
            "limits": current.limits.model_copy(update={"max_tool_calls": 6, "max_steps": 40}),
            "snapshot": current.snapshot.model_copy(
                update={
                    "usage": current.snapshot.usage.model_copy(
                        update={
                            "input_tokens": 77626,
                            "output_tokens": 6450,
                            "cost_usd": 0.219752,
                            "model_calls": 6,
                            "tool_calls": 4,
                            "steps": 6,
                        }
                    )
                }
            ),
        }
    )
    check_sequence_capacity(current, plan, 0, 0.007, model_calls=0, tool_calls=1)
    assert plan.tail_tokens + 84076 == 1693036
    assert 0.219752 + 0.007 + plan.tail_cost_usd == pytest.approx(3.779352)
    assert plan.tail_model_calls + 6 == 16 and plan.tail_steps + 6 == 8


def test_qualified_version_cannot_activate_from_runtime_root():
    _, launch, *_ = service_fixture()
    versions = launch.start.versions.model_copy(
        update={
            "capability_versions": {
                **launch.start.versions.capability_versions,
                "research-evidence-gap-recovery": "v0.3",
            }
        }
    )
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(launch.start.model_copy(update={"versions": versions}))


def test_historical_v02_qualified_sequence_still_declines_unknown(monkeypatch):
    from tests.unit.test_evidence_gap_recovery import configured

    async def exercise():
        execution, record, sessions, model, tools = await configured(
            monkeypatch, "finish", capacity="v0.2", gap_version="v0.2"
        )
        snapshot = research_capability_snapshot(
            inspection_feedback=False, html_selection=False, pdf_inspection=False
        )
        snapshot["versions"].update(
            {
                "research-review-remedy": "v0.1",
                "research-review-acquisition": "v0.1",
                "research-sequence-feasibility": "v0.1",
            }
        )
        start = sessions.value.start
        sessions.value = sessions.value.model_copy(
            update={
                "start": start.model_copy(
                    update={
                        "input": {**start.input, "research_capabilities": snapshot},
                    }
                )
            }
        )
        final = await execution.step(record)
        admission = next(e for e in sessions.events if e.kind == "research.gap-recovery.admission")
        assert admission.data["reason"] == "FEASIBILITY_UNKNOWN"
        assert final.result_ref and sessions.finished.disposition == "QUALIFIED"
        assert model.reviews == 1 and not tools

    asyncio.run(exercise())
