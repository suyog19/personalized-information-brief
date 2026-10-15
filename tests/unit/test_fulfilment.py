"""Calendar and proposal boundaries; no provider calls."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from pib.core.fulfilment import FulfilmentProposal, Recurrence, occurrence_ref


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
    with pytest.raises(ValueError, match="foreign citation evidence"):
        run(
            ResearchAgent(model=Model(publication.model_dump(mode="json"))).propose(
                current, operation_ref="current-proposal"
            )
        )


@pytest.mark.parametrize("limit,expected", [(1000, 1000), (7000, 4000)])
def test_semantic_assessment_respects_the_admitted_output_limit(limit, expected):
    from pib.agents.research.fulfilment import assess_fulfilment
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
