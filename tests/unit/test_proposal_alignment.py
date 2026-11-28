"""Deterministic proposal checks that replace a model repair call (synthetic data)."""

from pib.agents.research.agent import align_briefing_findings, project_declared_publication
from pib.agents.research.quote_suggestions import typographic_source_span
from pib.core.research import BriefingFinding, supporting_excerpt_present
from pib.core.research_review import validate_research_proposal
from tests.unit.test_research_review import proposal_fixture

SOURCE = (
    "Import one compiled package that hasn’t opted in, psycopg2 for example, and the GIL "
    "comes back for your entire process. You get a warning — not an error.\n \n Next part."
)


# ---- quotes: typography and spacing only ---------------------------------------------------


def test_straight_apostrophe_and_dash_match_the_exact_source_span():
    quote = (
        "Import one compiled package that hasn't opted in, psycopg2 for example, and the GIL "
        "comes back for your entire process. You get a warning - not an error."
    )
    span = typographic_source_span(SOURCE, quote)
    assert span is not None and span in SOURCE  # stored quote stays exact source text
    assert "hasn’t" in span and "—" in span
    assert not supporting_excerpt_present(SOURCE, quote)
    assert supporting_excerpt_present(SOURCE, span)


def test_extra_spacing_is_tolerated_but_words_and_digits_are_not():
    assert (
        typographic_source_span(SOURCE, "for  your\nentire process.") == "for your entire process."
    )
    assert typographic_source_span(SOURCE, "for your whole process.") is None
    assert typographic_source_span("Measured 42 units.", "Measured 43 units.") is None


def test_ambiguous_short_or_already_exact_quotes_are_left_alone():
    assert typographic_source_span("a warning here; a warning here", "a warning here") is None
    assert typographic_source_span(SOURCE, "not an") is None  # too short to be meaningful
    exact = "You get a warning — not an error."
    assert typographic_source_span(SOURCE, exact) is None  # nothing to reconcile


# ---- briefing alignment ------------------------------------------------------------------------


def test_valid_proposal_passes_through_unchanged():
    _, proposal, _ = proposal_fixture()
    aligned, notes = align_briefing_findings(proposal)
    assert aligned is proposal and notes == {}


def test_renamed_briefing_references_are_aligned_and_then_validate():
    intent, proposal, observations = proposal_fixture()
    renamed = tuple(
        item.model_copy(update={"finding_ref": f"briefing_finding:{n}"})
        for n, item in enumerate(proposal.briefing.findings, start=1)
    )
    broken = proposal.model_copy(
        update={"briefing": proposal.briefing.model_copy(update={"findings": renamed})}
    )
    aligned, notes = align_briefing_findings(broken)
    assert notes == {"renamed": len(renamed)}
    assert [i.finding_ref for i in aligned.briefing.findings] == [
        f.finding_ref for f in proposal.outcome.findings
    ]
    validate_research_proposal(
        intent, project_declared_publication(aligned, observations), observations
    )


def test_missing_items_are_added_but_altered_text_and_strays_are_left_for_validation():
    intent, proposal, observations = proposal_fixture()
    missing = proposal.model_copy(
        update={"briefing": proposal.briefing.model_copy(update={"findings": ()})}
    )
    aligned, notes = align_briefing_findings(missing)
    assert notes == {"added": 1}
    assert aligned.briefing.findings[0].citation_observation_refs
    validate_research_proposal(
        intent, project_declared_publication(aligned, observations), observations
    )

    # A paraphrase under the right reference is a changed claim: not repaired.
    paraphrased = proposal.briefing.findings[0].model_copy(
        update={"text": "Roughly the same idea."}
    )
    case = proposal.model_copy(
        update={"briefing": proposal.briefing.model_copy(update={"findings": (paraphrased,)})}
    )
    aligned, notes = align_briefing_findings(case)
    assert aligned is case and notes == {}

    # A briefing claim with no outcome finding is not silently dropped.
    stray = BriefingFinding(
        finding_ref="finding:invented",
        text="A claim with no outcome finding.",
        citation_observation_refs=proposal.briefing.findings[0].citation_observation_refs,
    )
    extra = proposal.model_copy(
        update={
            "briefing": proposal.briefing.model_copy(
                update={"findings": (*proposal.briefing.findings, stray)}
            )
        }
    )
    aligned, notes = align_briefing_findings(extra)
    assert aligned is extra and notes == {}


def test_the_watch_run_failure_now_validates():
    """Renamed briefing refs plus a curly-apostrophe quote, as in the 2026-11-28 run."""
    intent, proposal, (observation,) = proposal_fixture()
    observation = observation.model_copy(update={"excerpt": SOURCE})
    straight = (
        "Import one compiled package that hasn't opted in, psycopg2 for example, and the GIL "
        "comes back for your entire process."
    )
    assessment = proposal.assessments[0].model_copy(update={"supporting_excerpt": straight})
    renamed = tuple(
        item.model_copy(update={"finding_ref": f"briefing_finding:{n}"})
        for n, item in enumerate(proposal.briefing.findings, start=1)
    )
    broken = proposal.model_copy(
        update={
            "assessments": (assessment, *proposal.assessments[1:]),
            "briefing": proposal.briefing.model_copy(update={"findings": renamed}),
        }
    )
    span = typographic_source_span(observation.excerpt, assessment.supporting_excerpt)
    fixed_quote = broken.model_copy(
        update={
            "assessments": (
                assessment.model_copy(update={"supporting_excerpt": span}),
                *broken.assessments[1:],
            )
        }
    )
    aligned, _ = align_briefing_findings(fixed_quote)
    validate_research_proposal(
        intent, project_declared_publication(aligned, (observation,)), (observation,)
    )


def test_independent_review_accepts_a_typographic_reconciliation():
    """Regression (PEP 779 run cf0359): the reviewer re-verifies a typographic
    reconciliation with the same rule the producer used, instead of rejecting it."""
    import asyncio

    from pib.agents.research.agent import ResearchAgent, ResearchReviewer
    from tests.unit.test_final_brief import ScriptedModel
    from tests.unit.test_research_agent import context
    from tests.unit.test_research_review import proposal_fixture

    intent, valid, observations = proposal_fixture()
    source = observations[0].model_copy(
        update={"excerpt": "The PEP says “free-threaded builds” are supported — for now."}
    )
    original = valid.model_dump(mode="json")
    original["assessments"][0]["supporting_excerpt"] = (
        'The PEP says "free-threaded builds" are supported - for now.'
    )
    agent = ResearchAgent(
        model=ScriptedModel([original]), quote_reference_repair=True, quote_source_span=True
    )
    result = asyncio.run(
        agent.propose(context(observations=(source,)), operation_ref="typo:propose")
    )
    assert result.assessments[0].supporting_excerpt == source.excerpt
    evaluator = ScriptedModel(
        [{"verdict": "ACCEPT", "summary": "Fixture accept", "issues": [], "caveats": []}]
    )
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent,
            result,
            (source,),
            operation_ref="typo:review",
            assessed_at=result.outcome.evaluated_at,
            quote_reconciliations=tuple(agent.quote_reconciliations),
        )
    )
    assert review.quote_reconciliation_fingerprint is not None
