"""Structured continuity coverage/veto controls; semantic judgments are scripted."""

import asyncio

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.world import WorldProposal
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_world import NOW, revision, update


def exercise(*, proposed=False, mixed=False, second_candidate=False, **changes):
    intent, proposal, observations = proposal_fixture()
    candidate = revision(update=update(kind="SIGNAL"))
    new = update(kind="SIGNAL", identity_ref="different:situation")
    continuing = candidate.update.model_copy(
        update={
            "expected_version": 1,
            "previous_understanding": candidate.update.understanding,
            "evolution": "CORROBORATE",
        }
    )
    context = (candidate,)
    if second_candidate:
        context += (revision(update=update(kind="SIGNAL", identity_ref="another:situation")),)
    proposal = proposal.model_copy(
        update={
            "world_knowledge": WorldProposal(
                updates=(continuing, new) if mixed else (new,) if proposed else (), context=context
            )
        }
    )
    check = {
        "candidate_ref": candidate.update.identity_ref,
        "candidate_version": candidate.revision,
        "judgment": "NO_UPDATE_NEEDED",
        "proposed_signal_refs": [],
        "rationale": "The inspected one-off measurement does not substantiate a new situation.",
        **changes,
    }
    checks = [check]
    if mixed:
        checks = [
            {**check, "judgment": "CONTINUES", "proposed_signal_refs": [continuing.identity_ref]},
            {**check, "judgment": "DISTINCT", "proposed_signal_refs": [new.identity_ref]},
        ]
    if second_candidate:
        checks.append(
            {
                **check,
                "candidate_ref": context[1].update.identity_ref,
                "judgment": "NO_UPDATE_NEEDED",
                "proposed_signal_refs": [],
            }
        )
    return asyncio.run(
        ResearchReviewer(
            model=Model(
                {
                    "verdict": "ACCEPT",
                    "summary": "Scripted coverage judgment.",
                    "continuity_checks": checks,
                }
            )
        ).review(
            intent,
            proposal,
            observations,
            operation_ref="review:continuity",
            assessed_at=NOW,
            world_knowledge_available=True,
            continuity_review=True,
        )
    )


def test_candidate_does_not_force_a_signal_or_an_update():
    review = exercise()
    assert review.publication_disposition == "SUPPORTED"
    assert review.continuity_checks[0].judgment == "NO_UPDATE_NEEDED"


def test_continuation_and_distinct_signal_can_be_independently_assessed_in_one_batch():
    assert exercise(mixed=True).publication_disposition == "SUPPORTED"


def test_all_proposed_signals_need_comparison_against_each_candidate():
    with pytest.raises(ValueError, match="omitted proposed Signal"):
        exercise(
            proposed=True,
            second_candidate=True,
            judgment="DISTINCT",
            proposed_signal_refs=[
                update(kind="SIGNAL", identity_ref="different:situation").identity_ref
            ],
        )


@pytest.mark.parametrize("defect", ["foreign_version", "false_continues", "omitted_signal"])
def test_incomplete_or_inconsistent_comparisons_cannot_authorize_commit(defect):
    changes = {}
    if defect == "foreign_version":
        changes = {"candidate_version": 2}
    if defect == "false_continues":
        changes = {
            "judgment": "CONTINUES",
            "proposed_signal_refs": [
                update(kind="SIGNAL", identity_ref="different:situation").identity_ref
            ],
        }
    with pytest.raises(ValueError):
        exercise(proposed=defect != "foreign_version", **changes)
