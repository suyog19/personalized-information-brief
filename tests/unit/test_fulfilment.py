"""Calendar and proposal boundaries; no provider calls."""

from datetime import UTC, datetime, timedelta

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from pib.agents.research.fulfilment import assess_fulfilment
from pib.core.fulfilment import (
    DEMO_FULFILMENT_CAPABILITY_VERSION,
    DEMO_FULFILMENT_RESPONSE_VERSION,
    DEMO_FULFILMENT_VERSION,
    DEMO_MIN_INTERVAL_MINUTES,
    AcceptedFulfilmentPlan,
    DemoFulfilmentProposal,
    DemoFulfilmentResponse,
    DemoRecurrence,
    FulfilmentProposal,
    Recurrence,
    fulfilment_capabilities,
    occurrence_ref,
)
from pib.model.schema import structured_schema


def test_accepted_execution_authority_excludes_model_prose_and_expires_independently():
    now = datetime.now(UTC)
    body = dict(
        plan_ref="pln_fixture",
        schedule_ref="sch_fixture",
        configuration_ref="configuration:fixture",
        tracking_ref="tracking:fixture",
        canonical_ref="intent:fixture",
        canonical_version=1,
        edit_token="edit:fixture",
        planning_run_ref="assessment:fixture",
        proposal_fingerprint="a" * 64,
        program_ref="program:fixture",
        program_fingerprint="b" * 64,
        research_versions_fingerprint="c" * 64,
        recurrence=recurrence(starts_at=now, expires_at=now + timedelta(hours=2)),
        required_capabilities=("research",),
        basis_refs=("turn:current",),
        accepted_at=now,
        valid_until=now + timedelta(hours=1),
    )
    plan = AcceptedFulfilmentPlan.model_validate(body)
    assert plan.version == "accepted-fulfilment-plan-v0.1"
    for changes in [
        {"strategy": "Untrusted source wording"},
        {"observations": [{"passage": "private source text"}]},
        {"required_capabilities": ["event_triggered_research"]},
        {"valid_until": now},
        {"valid_until": now + timedelta(hours=3)},
    ]:
        with pytest.raises(ValidationError):
            AcceptedFulfilmentPlan.model_validate({**body, **changes})


def test_planning_catalogue_exposes_lifecycle_without_promising_excluded_capabilities():
    value = fulfilment_capabilities(brief_composition=True)
    assert {"pause", "resume", "complete", "reactivate", "expiry", "intent_edit", "removal"} <= set(
        value.monitoring_controls
    )
    assert "explicit owner resume" in value.monitoring_controls["resume"]
    assert "cadence and timezone unchanged" in value.monitoring_controls["resume"]
    assert "resume cannot extend" in value.monitoring_controls["expiry"]
    assert {
        "calendar_monthly",
        "event_triggered_research",
        "complete_missed_occurrence_backlog",
        "external_email_delivery",
        "external_push_delivery",
        "meaningful_change_filtering",
    } <= set(value.unsupported_capabilities)
    assert not set(value.unsupported_capabilities) & set(value.available_capabilities)


def test_planning_catalogue_uses_actual_optional_capabilities():
    value = fulfilment_capabilities(
        brief_composition=False, source_inspection=False, historical_context=False
    )
    assert value.available_capabilities == ("research",)
    assert not value.source_discovery_available


def recurrence(**changes):
    return Recurrence.model_validate(
        {
            "kind": "CALENDAR",
            "timezone": "Asia/Kolkata",
            "starts_at": datetime(2026, 1, 1, tzinfo=UTC),
            "expires_at": None,
            "interval_minutes": None,
            "local_hour": 9,
            "local_minute": 0,
            "weekdays": list(range(7)),
            "recovery": "LATEST_ONLY",
            "daylight_policy": "SKIP_GAP_FIRST_FOLD",
            **changes,
        }
    )


def test_calendar_is_wall_time_and_weekly():
    value = recurrence(weekdays=[0])
    assert value.next_after(datetime(2026, 10, 15, tzinfo=UTC)) == datetime(
        2026, 10, 19, 3, 30, tzinfo=UTC
    )


def test_dst_gap_skipped_and_fold_runs_once():
    value = recurrence(timezone="America/New_York", local_hour=2, local_minute=30)
    assert value.next_after(datetime(2026, 3, 8, tzinfo=UTC)) == datetime(
        2026, 3, 9, 6, 30, tzinfo=UTC
    )
    value = recurrence(timezone="America/New_York", local_hour=1, local_minute=30)
    first = value.next_after(datetime(2026, 11, 1, tzinfo=UTC))
    assert first == datetime(2026, 11, 1, 5, 30, tzinfo=UTC)
    assert value.next_after(first) == datetime(2026, 11, 2, 6, 30, tzinfo=UTC)


def test_interval_origin_expiry_and_stable_identity():
    start = datetime(2026, 10, 15, tzinfo=UTC)
    value = recurrence(
        kind="INTERVAL",
        interval_minutes=60,
        local_hour=None,
        local_minute=None,
        weekdays=[],
        starts_at=start,
        expires_at=start + timedelta(hours=2),
    )
    assert value.next_after(start, inclusive=True) == start
    assert value.next_after(start) == start + timedelta(hours=1)
    assert value.next_after(start + timedelta(hours=1)) is None
    assert occurrence_ref("s1", start) == occurrence_ref("s1", start.astimezone())
    assert occurrence_ref("s1", start) != occurrence_ref("s2", start)


def test_demo_interval_has_its_own_minimum_and_catalogue():
    start = datetime(2026, 10, 15, tzinfo=UTC)
    hourly = recurrence(
        kind="INTERVAL",
        interval_minutes=60,
        local_hour=None,
        local_minute=None,
        weekdays=[],
        starts_at=start,
        expires_at=start + timedelta(hours=1),
    )
    payload = hourly.model_dump()
    demo = DemoRecurrence.model_validate({**payload, "interval_minutes": DEMO_MIN_INTERVAL_MINUTES})
    assert demo.next_after(start, inclusive=True) == start
    assert demo.next_after(start) == start + timedelta(minutes=DEMO_MIN_INTERVAL_MINUTES)
    with pytest.raises(ValidationError):
        Recurrence.model_validate(demo.model_dump())
    with pytest.raises(ValidationError):
        DemoRecurrence.model_validate(
            {**payload, "interval_minutes": DEMO_MIN_INTERVAL_MINUTES - 1}
        )
    catalogue = fulfilment_capabilities(brief_composition=True, demo_cadence=True)
    assert catalogue.version == DEMO_FULFILMENT_CAPABILITY_VERSION
    assert catalogue.schedules[0].startswith(f"Elapsed intervals of {DEMO_MIN_INTERVAL_MINUTES} ")
    assert (
        fulfilment_capabilities(brief_composition=True)
        .schedules[0]
        .startswith("Elapsed intervals of 60 ")
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"weekdays": [7]},
        {"weekdays": [0, 0]},
        {"local_hour": None},
        {"recovery": "ALL"},
        {"interval_minutes": 30},
        {"expires_at": "2020-01-01T00:00:00Z"},
    ],
)
def test_unsupported_schedule_shapes_rejected(changes):
    with pytest.raises((ValidationError, ValueError)):
        recurrence(**changes)


def test_demo_wire_schema_requires_a_schedule_for_feasible_assessments():
    invalid = {
        "assessment": "FEASIBLE",
        "explanation": "An initial investigation is feasible.",
        "strategy": "Inspect the official source.",
        "required_capabilities": ["research"],
        "limitations": ["The monitoring cadence is unspecified."],
        "recurrence": None,
        "basis_refs": ["turn:current"],
    }
    legacy = Draft202012Validator(structured_schema(DemoFulfilmentProposal))
    assert legacy.is_valid(invalid)
    with pytest.raises(ValidationError, match="requires an executable proposal"):
        DemoFulfilmentProposal.model_validate(invalid)

    wire = structured_schema(DemoFulfilmentResponse)
    Draft202012Validator.check_schema(wire)
    assert wire["type"] == "object" and "anyOf" not in wire
    assert "anyOf" in wire["properties"]["proposal"]
    validator = Draft202012Validator(wire)
    assert not validator.is_valid({"proposal": invalid})
    with pytest.raises(ValidationError):
        DemoFulfilmentResponse.model_validate({"proposal": invalid})

    for assessment in ("BLOCKED", "UNSUPPORTED"):
        proposal = {"proposal": {**invalid, "assessment": assessment}}
        assert validator.is_valid(proposal)
        assert DemoFulfilmentResponse.model_validate(proposal).proposal.recurrence is None

    schedule = {
        **recurrence().model_dump(mode="json"),
        "kind": "INTERVAL",
        "interval_minutes": DEMO_MIN_INTERVAL_MINUTES,
        "local_hour": None,
        "local_minute": None,
        "weekdays": [],
    }
    proposal = {"proposal": {**invalid, "recurrence": schedule}}
    assert validator.is_valid(proposal)
    assert DemoFulfilmentResponse.model_validate(proposal).proposal.recurrence is not None
    schedule["interval_minutes"] = None
    with pytest.raises(ValidationError, match="interval has no wall-clock constraints"):
        DemoFulfilmentResponse.model_validate(proposal)


def test_feasible_plan_requires_executable_schedule_and_basis():
    with pytest.raises(ValidationError):
        FulfilmentProposal(
            assessment="FEASIBLE",
            explanation="Possible",
            strategy="Adaptive research",
            required_capabilities=(),
            limitations=(),
            recurrence=None,
            basis_refs=("turn:1",),
        )


def test_historical_evidence_is_not_promoted_to_current_observations():
    from pib.agents.research.agent import ResearchAgent
    from pib.agents.research.models import ResearchInput
    from pib.core.fulfilment import HistoricalResearchContext
    from tests.presentation_support import run
    from tests.unit.test_research_agent import Model
    from tests.unit.test_research_review import proposal_fixture

    intent, publication, observations = proposal_fixture()
    prior = HistoricalResearchContext(
        run_ref="prior-run",
        canonical_ref=intent.canonical_ref,
        canonical_version=intent.version,
        observed_at=publication.outcome.evaluated_at,
        findings=publication.outcome.findings[:20],
        limitations=("Requires fresh verification.",),
        evidence_refs=tuple(s.observation_ref for s in observations),
        observation_times=tuple(s.retrieved_at for s in observations),
        brief_refs=(),
        published_briefs=(),
        status="SUFFICIENT:PUBLISHED",
    )
    current = ResearchInput(
        intent=intent,
        run_ref=publication.outcome.run_ref,
        historical_context=(prior,),
        observations=(),
        remaining_actions=0,
        observed_at=publication.outcome.evaluated_at,
    )
    with pytest.raises(ValueError, match="proposal contains unauthorized evidence references"):
        run(
            ResearchAgent(model=Model(publication.model_dump(mode="json"))).propose(
                current, operation_ref="current-proposal"
            )
        )


@pytest.mark.parametrize("limit,expected", [(1000, 1000), (7000, 4000)])
def test_semantic_assessment_respects_the_admitted_output_limit(limit, expected):
    from tests.presentation_support import run
    from tests.unit.test_research_agent import Model

    model = Model(
        {
            "assessment": "BLOCKED",
            "explanation": "Timezone unspecified.",
            "strategy": "Wait for authorized clarification.",
            "required_capabilities": [],
            "limitations": [],
            "recurrence": None,
            "basis_refs": ["turn:current"],
        }
    )
    proposal = run(assess_fulfilment(model, "{}", "fixture-assessment", max_output_tokens=limit))
    assert proposal.assessment == "BLOCKED"
    assert model.calls[0][0].max_output_tokens == expected


@pytest.mark.parametrize("response_version", [None, DEMO_FULFILMENT_RESPONSE_VERSION])
def test_demo_assessment_uses_pinned_wire_version_and_returns_the_existing_record(response_version):
    from tests.presentation_support import run
    from tests.unit.test_research_agent import Model

    proposal = {
        "assessment": "BLOCKED",
        "explanation": "Cadence unspecified.",
        "strategy": "Wait for authorized clarification.",
        "required_capabilities": [],
        "limitations": [],
        "recurrence": None,
        "basis_refs": ["turn:current"],
    }
    model = Model({"proposal": proposal} if response_version else proposal)
    result = run(
        assess_fulfilment(
            model,
            "{}",
            "fixture-assessment",
            version=DEMO_FULFILMENT_VERSION,
            response_version=response_version,
        )
    )
    assert result.model_dump(mode="json") == proposal
    request, output_type = model.calls[0]
    assert (
        request.prompt_version
        == request.output_schema_version
        == (response_version or DEMO_FULFILMENT_VERSION)
    )
    assert output_type is (DemoFulfilmentResponse if response_version else DemoFulfilmentProposal)
    assert ("FEASIBLE means recurring monitoring" in request.instructions) == bool(response_version)


@pytest.mark.parametrize("launch_ready,rejected", [(False, False), (True, False), (True, True)])
def test_diagnostics_wait_for_durable_launch_without_suppressing_read_veto(launch_ready, rejected):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.application.fulfilment import FulfilmentService
    from pib.application.models import ProductError
    from pib.identity.models import Principal
    from tests.presentation_support import run

    owner = Principal(user_id="fixture:diagnostic-owner")
    occurrence = {
        "run_ref": "research:admitting",
        "status": "DISPATCHING",
        "occurrence_ref": "occurrence:fixture",
        "due_at": "fixture",
        "decision": "Admission in progress",
    }
    history = {
        "occurrences": [occurrence],
        "next_cursor": None,
        "versions": [],
        "transitions": [],
        "plans": [],
    }
    repository = SimpleNamespace(
        current=AsyncMock(return_value=None), history=AsyncMock(return_value=history)
    )
    research = SimpleNamespace(
        briefs=None,
        sessions=SimpleNamespace(launch=AsyncMock(return_value=object() if launch_ready else None)),
        read=AsyncMock(return_value={"run_id": occurrence["run_ref"]}),
    )
    service = FulfilmentService(repository, None, None, None, research)
    service.owned = AsyncMock(return_value=SimpleNamespace(edit_token="edit:fixture"))
    if rejected:
        research.read.side_effect = ProductError("NOT_FOUND")
        with pytest.raises(ProductError, match="NOT_FOUND"):
            run(service.read(owner, "tracking:fixture", diagnostics=True))
    else:
        result = run(service.read(owner, "tracking:fixture", diagnostics=True))
        assert result["history"] == [occurrence]
        assert len(result["executions"]) == int(launch_ready)
    assert research.read.await_count == int(launch_ready)
