"""Historical review input/lineage/veto controls, not claims of model semantic quality."""

import json
from datetime import timedelta

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.fulfilment import HistoricalResearchContext
from pib.core.research import Finding
from pib.core.research_review import (
    IndependentResearchReview,
    review_fingerprint,
    review_history_fingerprint,
    validate_publication_review,
)
from pib.runtime.policy import fingerprint
from tests.presentation_support import run
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture, review_fixture


def historical():
    intent, proposal, _ = proposal_fixture()
    return HistoricalResearchContext(
        run_ref="prior:run",
        canonical_ref=intent.canonical_ref,
        canonical_version=intent.version,
        observed_at=proposal.outcome.evaluated_at - timedelta(days=7),
        findings=(
            Finding(
                finding_ref="prior:finding",
                claim="The earlier bulletin reported 7 units.",
                assessment_refs=("prior:assessment",),
                uncertainty="Provisional measurement.",
            ),
        ),
        limitations=("Calibration unknown.",),
        unresolved_questions=("Has calibration been confirmed?",),
        evidence_refs=("prior:observation",),
        observation_times=(proposal.outcome.evaluated_at - timedelta(days=7),),
        source_attribution=(
            {
                "observation_ref": "prior:observation",
                "source_url": "https://example.org/prior",
                "observed_at": proposal.outcome.evaluated_at - timedelta(days=7),
                "attribution_notice": "Authorized synthetic fixture.",
                "license_url": None,
            },
        ),
        brief_refs=("prior:brief",),
        published_briefs=('"Earlier bulletin: 7 units, provisional; calibration unknown."',),
        status="PARTIAL:PUBLISHED",
    )


def reviewed(model, *, context=None, summary=None):
    intent, proposal, observations = proposal_fixture()
    if summary:
        proposal = proposal.model_copy(
            update={"briefing": proposal.briefing.model_copy(update={"summary": summary})}
        )
    context = (historical(),) if context is None else context
    review = run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="review:historical",
            assessed_at=proposal.outcome.evaluated_at,
            historical_context=context,
        )
    )
    return intent, proposal, observations, review


def test_attributed_prior_reporting_is_inspectable_separate_from_current_evidence():
    model = Model({"verdict": "ACCEPT", "summary": "Synthetic faithful attribution control"})
    intent, proposal, observations, review = reviewed(
        model, summary="Earlier research reported 7 provisional units; this sample measured 42."
    )
    payload = json.loads(model.calls[0][0].input_json)
    assert payload["historical_context"] == [historical().model_dump(mode="json")]
    assert payload["observations"] == [v.model_dump(mode="json") for v in observations]
    assert payload["observed_history"] == []
    assert payload["historical_context"][0]["authority"] == "HISTORICAL_CONTEXT_ONLY"
    assert review.assessment_version == "independent-research-review-v0.2"
    assert review.historical_context_fingerprint == fingerprint(payload["historical_context"])
    assert (
        validate_publication_review(
            intent, proposal, observations, review, historical_context=(historical(),)
        )
        == "SUPPORTED"
    )


@pytest.mark.parametrize(
    "adverse_summary",
    [
        "The previous brief reported 99 units.",  # Fabricated previous reporting.
        "The earlier 7-unit measurement was definitive and calibrated.",  # Erased qualifications.
        "The week-old brief proves today's count is 7.",  # Stale-to-current promotion.
    ],
)
def test_historical_objections_still_veto_even_a_false_accept_label(adverse_summary):
    model = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Synthetic adverse control",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "Historical attribution/freshness",
                    "summary": "The prior brief does not support the displayed assertion.",
                }
            ],
        }
    )
    intent, proposal, observations, review = reviewed(model, summary=adverse_summary)
    payload = json.loads(model.calls[0][0].input_json)
    assert payload["proposal"]["briefing"]["summary"] == adverse_summary
    assert payload["historical_context"] == [historical().model_dump(mode="json")]
    assert (
        validate_publication_review(
            intent, proposal, observations, review, historical_context=(historical(),)
        )
        == "WITHHELD"
    )


def test_historical_only_evidence_cannot_support_current_findings_even_with_context():
    intent, proposal, _ = proposal_fixture()
    model = Model({"verdict": "ACCEPT", "summary": "Must never be called"})
    with pytest.raises(ValueError, match="evidence assessment has missing source"):
        run(
            ResearchReviewer(model=model).review(
                intent,
                proposal,
                (),
                operation_ref="review:historical-only",
                assessed_at=proposal.outcome.evaluated_at,
                historical_context=(historical(),),
            )
        )
    assert not model.calls


def test_changed_removed_or_replaced_historical_context_invalidates_review():
    model = Model({"verdict": "ACCEPT", "summary": "Synthetic faithful control"})
    intent, proposal, observations, review = reviewed(model)
    changed = historical().model_copy(update={"limitations": ("Different retained limitation.",)})
    for context in [(), (changed,)]:
        with pytest.raises(ValueError, match="historical review context is stale"):
            validate_publication_review(
                intent, proposal, observations, review, historical_context=context
            )
    forged = review.model_copy(
        update={"historical_context_fingerprint": review_history_fingerprint((changed,))}
    )
    with pytest.raises(ValueError, match="review is stale"):
        validate_publication_review(intent, proposal, observations, forged)


def test_historical_review_bounds_and_legacy_fingerprints_remain_enforced():
    oversized = historical().model_copy(update={"published_briefs": ("x" * 24000,)})
    for context in [(historical(),) * 4, (historical(),) * 2, (oversized,)]:
        with pytest.raises(ValueError, match="exceeds bounds"):
            review_history_fingerprint(context)
    intent, proposal, observations = proposal_fixture()
    legacy = review_fixture(intent, proposal, observations)
    assert "historical_context_fingerprint" not in legacy.model_dump(mode="json")
    assert legacy.input_fingerprint == review_fingerprint(intent, proposal, observations)
    assert validate_publication_review(intent, proposal, observations, legacy) == "SUPPORTED"
    with pytest.raises(ValueError, match="version differs"):
        IndependentResearchReview.model_validate(
            {
                **legacy.model_dump(mode="json"),
                "assessment_version": "independent-research-review-v0.2",
            }
        )
