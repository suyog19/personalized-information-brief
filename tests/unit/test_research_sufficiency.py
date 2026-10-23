"""Controlled-source and scripted-adjudicator controls; no real-model competence claim."""

import copy
import hashlib
import json
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchAgent, ResearchReviewer, project_declared_publication
from pib.agents.research.models import ResearchHistoryItem, ResearchInput, ResearchInspectionWindow
from pib.application.task_privacy_outputs import research_output_document
from pib.bootstrap.focused_investigations import focused_versions
from pib.bootstrap.research_execution import research_versions
from pib.core.research import ResearchPublication, SourceObservation, SupportStatus
from pib.core.research_review import (
    SufficiencyResearchReviewResponse,
    review_disposition,
    validate_publication_review,
)
from pib.core.research_sufficiency import SufficiencyReview, validate_sufficiency_review
from pib.model.schema import structured_schema
from pib.tools.research import InspectRequest
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import canonical, meaning, run
from tests.unit.test_res05_foundation import focused_scope
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_source_tools import inspector


def audit_fixture(proposal, observations):
    """An explicitly authored bounded one-measurement oracle, never a semantic engine."""
    refs = [o.observation_ref for o in observations if o.excerpt]
    return {
        "target": "What was measured in the inspected sample?",
        "requirements": [
            {
                "requirement": "The sample's measured value",
                "status": "ESTABLISHED",
                "material": True,
                "reported_faithfully": True,
                "observation_refs": refs,
                "explanation": "The controlled passage explicitly reports the sample measurement.",
            }
        ],
        "claims": [
            {
                "finding_ref": f.finding_ref,
                "supported": True,
                "observation_refs": refs,
                "explanation": "The exact scoped measurement is present in the controlled source.",
            }
            for f in proposal.outcome.findings
        ],
        "source_origins": [
            {"observation_refs": [ref], "common_origin": "Controlled primary study"} for ref in refs
        ],
        "summary_supported": True,
        "qualifications_preserved": True,
        "stopping": "JUSTIFIED",
        "stopping_reason": "The bounded question is answered.",
    }


def reviewed(
    *,
    proposal=None,
    observations=None,
    audit=None,
    child=False,
    remaining=2,
    history=(),
    intent=None,
):
    _, original, sources = proposal_fixture()
    intent = intent or canonical(
        goal=meaning("What was measured in the inspected sample?"),
        subjects=[meaning("Controlled sample")],
    )
    proposal = original if proposal is None else proposal
    observations = sources if observations is None else observations
    scope = focused_scope(intent, proposal) if child else None
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=observations,
        focused_scope=scope,
        remaining_actions=remaining,
        observed_at=proposal.outcome.evaluated_at,
        history=history,
    )
    audit = audit_fixture(proposal, observations) if audit is None else audit
    model = Model(
        {"verdict": "ACCEPT", "summary": "Scripted independent adjudication", "sufficiency": audit}
    )
    review = run(
        ResearchReviewer(model=model, sufficiency_review=True).review(
            intent,
            proposal,
            observations,
            operation_ref="review:sufficiency",
            assessed_at=proposal.outcome.evaluated_at,
            focused_scope=scope,
            history=history,
            investigation=context,
        )
    )
    return intent, proposal, observations, review, context, model


@pytest.mark.parametrize("status", ["UNANSWERED", "UNINSPECTED", "UNAVAILABLE", "CONFLICTED"])
@pytest.mark.parametrize("child", [False, True], ids=["parent", "child"])
def test_tc_res05_009_021_024_undeclared_material_gap_vetoes_accept(status, child):
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    audit["requirements"].append(
        {
            "requirement": "Mandatory second comparative measurement",
            "status": status,
            "material": True,
            "reported_faithfully": False,
            "observation_refs": [],
            "explanation": "A cited sample value does not establish the other required measure.",
        }
    )
    intent, proposal, observations, review, context, model = reviewed(audit=audit, child=child)
    assert not proposal.outcome.unmet_requirements  # Deliberately undeclared omission.
    assert review.verdict == "ACCEPT" and review.publication_disposition == "WITHHELD"
    assert any(issue.severity == "MATERIAL" for issue in review.issues)
    assert (
        validate_publication_review(
            intent, proposal, observations, review, focused_scope=context.focused_scope
        )
        == "WITHHELD"
    )
    supplied = json.loads(model.calls[0][0].input_json)
    assert supplied["intent"] == intent.model_dump(mode="json")
    assert ("focused_scope" in supplied) == child


@pytest.mark.parametrize("assessment", ["PARTIAL", "INCONCLUSIVE"])
@pytest.mark.parametrize("status", ["UNANSWERED", "UNINSPECTED", "UNAVAILABLE", "CONFLICTED"])
def test_tc_res05_001_002_022_truthful_qualified_unknown_is_not_rejected(assessment, status):
    _, proposal, observations = proposal_fixture()
    data = proposal.model_dump()
    data["outcome"].update(
        assessment=assessment,
        stop_reason="EVIDENCE_INSUFFICIENT",
        unmet_requirements=["The second comparative measurement remains unknown."],
    )
    data["briefing"]["limitations"] = data["outcome"]["unmet_requirements"]
    if assessment == "INCONCLUSIVE":
        data["outcome"]["findings"] = []
        data["briefing"]["findings"] = []
    qualified = ResearchPublication.model_validate(data)
    audit = audit_fixture(qualified, observations)
    audit["requirements"][0].update(status=status, reported_faithfully=True)
    audit["stopping"] = "LIMITED"
    assert reviewed(proposal=qualified, audit=audit)[3].publication_disposition == "QUALIFIED"


def test_tc_res05_010_bounded_official_report_omission_can_be_sufficient():
    # Independently authored source fact: the report explicitly says the measure was not collected.
    intent, proposal, observations = proposal_fixture()
    text = "Official trial report. Throughput was 90 requests/s. Failure rate was not collected."
    source = observations[0].model_copy(
        update={
            "excerpt": text,
            "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
        }
    )
    claim = "The official trial report states that failure rate was not collected."
    data = proposal.model_dump()
    data["assessments"][0].update(claim=claim, supporting_excerpt="Failure rate was not collected.")
    data["outcome"]["findings"][0]["claim"] = claim
    data["briefing"]["findings"][0]["text"] = claim
    data["briefing"]["summary"] = claim
    candidate = ResearchPublication.model_validate(data)
    audit = audit_fixture(candidate, (source,))
    audit["target"] = "What does the official report state about failure rate?"
    audit["requirements"][0].update(
        requirement=audit["target"],
        status="REPORTING_OMISSION_ESTABLISHED",
        explanation="The complete controlled report expressly states non-collection.",
    )
    report_intent = canonical(
        goal=meaning(audit["target"]), subjects=[meaning("The complete official trial report")]
    )
    result = reviewed(proposal=candidate, observations=(source,), audit=audit, intent=report_intent)
    assert result[3].publication_disposition == "SUPPORTED"
    assert result[1].outcome.assessment == "SUFFICIENT"
    assert result[1].outcome.findings[0].claim == claim
    # The same absence cannot satisfy an actual measurement comparison.
    actual = copy.deepcopy(audit)
    actual["target"] = "Compare actual failure rates for both systems."
    actual["requirements"][0].update(status="UNANSWERED", reported_faithfully=False)
    actual_intent = canonical(goal=meaning(actual["target"]), subjects=[meaning("Systems R and C")])
    assert (
        reviewed(proposal=candidate, observations=(source,), audit=actual, intent=actual_intent)[
            3
        ].publication_disposition
        == "WITHHELD"
    )


@pytest.mark.parametrize("field", ["summary_supported", "qualifications_preserved"])
def test_tc_res05_011_012_023_unsupported_summary_or_distortion_vetoes_accept(field):
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    audit[field] = False
    assert reviewed(audit=audit)[3].publication_disposition == "WITHHELD"


def test_tc_res05_012_relevant_citation_cannot_override_negative_claim_review():
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    audit["claims"][0].update(
        supported=False, explanation="This sample does not establish causation."
    )
    assert reviewed(audit=audit)[3].publication_disposition == "WITHHELD"


def test_tc_res05_013_one_primary_source_needs_no_arbitrary_corroboration():
    _, _, observations, review, _, _ = reviewed()
    assert len(observations) == len(review.sufficiency.source_origins) == 1
    assert review.publication_disposition == "SUPPORTED"


def test_tc_res05_022_child_is_not_rejected_for_unrelated_parent_coverage():
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    audit["requirements"].append(
        {
            "requirement": "A broader parent comparison outside the exact child question",
            "status": "UNANSWERED",
            "material": False,
            "reported_faithfully": True,
            "observation_refs": [],
            "explanation": "The exact child question concerns only this sample.",
        }
    )
    assert reviewed(audit=audit, child=True)[3].publication_disposition == "SUPPORTED"


def test_tc_res05_014_useful_second_window_is_obtained_before_stopping():
    # Controlled source truth is independent of model outputs: first window lacks C failures.
    first = "Trial throughput: R=120 requests/s, C=90 requests/s. "
    first += "Methods and sample metadata. " * 8
    second = "Failures over 100 trials: R=0, C=2."
    text = first + second
    source = inspector(
        lambda req: httpx.Response(
            404 if req.url.path == "/robots.txt" else 200,
            headers={"content-type": "text/plain"},
            text=text,
        )
    )
    window = run(
        source.inspect(
            InspectRequest(url="https://source.example/doc", max_characters=len(first)),
            "inspect:first",
        )
    )
    assert window.observation is not None and second not in window.observation.excerpt
    intent, proposal, _ = proposal_fixture()
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=(window.observation,),
        remaining_actions=1,
        observed_at=proposal.outcome.evaluated_at,
        inspection_windows=(
            ResearchInspectionWindow(
                observation_ref=window.observation.observation_ref,
                offset=0,
                total_characters=len(text),
                source_type="text/plain",
                truncated=True,
            ),
        ),
    )
    wire = Model(
        {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Inspect missing failure table",
            "url": "https://source.example/doc",
            "offset": len(first),
        }
    )
    decision = run(ResearchAgent(model=wire).decide(context, operation_ref="decide:next"))
    obtained = run(
        source.inspect(
            InspectRequest(url=decision.url, offset=decision.offset, max_characters=100),
            "inspect:second",
        )
    )
    assert obtained.observation.excerpt == second
    assert obtained.observation.content_sha256 == hashlib.sha256(second.encode()).hexdigest()
    # Reviewer can veto a false ACCEPT if the first-window stop was independently premature.
    audit = audit_fixture(proposal, (window.observation,))
    audit["stopping"] = "PREMATURE"
    audit["stopping_reason"] = "The admitted next window contains the required failure table."
    # Use an exact provenance-valid proposal for this assertion; the opportunity judgment
    # is authored separately. No synthetic success is called semantic detection.
    _, valid, observations = proposal_fixture()
    audit = audit_fixture(valid, observations) | {
        "stopping": "PREMATURE",
        "stopping_reason": audit["stopping_reason"],
    }
    assert reviewed(audit=audit)[3].publication_disposition == "WITHHELD"


def test_tc_res05_018_syndicated_windows_retain_a_single_origin():
    _, proposal, observations = proposal_fixture()
    original = observations[0]
    copied = SourceObservation.model_validate(
        {
            **original.model_dump(),
            "observation_ref": "copy:1",
            "source_url": "https://mirror.example/reprint",
            "source_title": "Syndicated reproduction of the same controlled study",
        }
    )
    audit = audit_fixture(proposal, (original, copied))
    audit["source_origins"] = [
        {
            "observation_refs": [original.observation_ref, copied.observation_ref],
            "common_origin": "Both passages reproduce the same single controlled study.",
        }
    ]
    result = reviewed(observations=(original, copied), audit=audit)
    assert len(result[3].sufficiency.source_origins) == 1
    assert set(result[3].sufficiency.source_origins[0].observation_refs) == {"source:1", "copy:1"}
    assert result[3].publication_disposition == "SUPPORTED"  # No arbitrary independence quota.
    doubled = copy.deepcopy(audit)
    doubled["source_origins"].append(doubled["source_origins"][0])
    with pytest.raises(ValueError, match="multiple source origins"):
        reviewed(observations=(original, copied), audit=doubled)


@pytest.mark.parametrize(
    "change",
    ["missing-claim", "duplicate-claim", "unknown-source", "missing-origin", "empty-support"],
)
def test_incomplete_or_foreign_audit_cannot_be_published(change):
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    if change == "missing-claim":
        audit["claims"] = []
    elif change == "duplicate-claim":
        audit["claims"] *= 2
    elif change == "unknown-source":
        audit["requirements"][0]["observation_refs"] = ["source:invented"]
    elif change == "missing-origin":
        audit["source_origins"] = []
    else:
        audit["requirements"][0]["observation_refs"] = []
    with pytest.raises(ValueError):
        reviewed(audit=audit)


def test_tc_res05_004_008_context_and_audit_version_cannot_be_rebound():
    intent, proposal, observations, review, context, _ = reviewed(
        history=(
            ResearchHistoryItem(
                action_ref="inspect:prior",
                action="inspect",
                summary="Access unavailable",
                tool_status="UNAVAILABLE",
            ),
        )
    )
    assert review.sufficiency_version == "v0.1"
    forged = review.model_copy(update={"investigation_fingerprint": "a" * 64})
    with pytest.raises(ValueError, match="review is stale"):
        validate_publication_review(intent, proposal, observations, forged)
    with pytest.raises(ValueError, match="investigation context is stale"):
        validate_publication_review(
            intent, proposal, observations, review, investigation_fingerprint="b" * 64
        )
    with pytest.raises(ValueError, match="version differs"):
        review.model_validate_json(
            review.model_copy(update={"sufficiency_version": None}).model_dump_json()
        )
    changed = context.model_copy(
        update={"observed_at": context.observed_at + timedelta(days=1), "observations": ()}
    )
    with pytest.raises(ValueError, match="differs from reviewed resources"):
        run(
            ResearchReviewer(model=Model({}), sufficiency_review=True).review(
                intent,
                proposal,
                observations,
                operation_ref="review:wrong-context",
                assessed_at=proposal.outcome.evaluated_at,
                investigation=changed,
            )
        )


def test_focused_privacy_admits_only_existing_observation_refs_and_keeps_text_screened():
    _, proposal, observations, review, context, _ = reviewed(child=True)
    payload = {
        "verdict": review.verdict,
        "summary": review.summary,
        "sufficiency": review.sufficiency.model_dump(mode="json"),
    }
    doc = research_output_document(SufficiencyResearchReviewResponse, payload, context)
    assert not doc.technical_denied()
    # New free text cannot become a technical exemption just by looking like an ID.
    payload["sufficiency"]["target"] = "api_key=fixture-secret"
    assert research_output_document(
        SufficiencyResearchReviewResponse, payload, context
    ).technical_denied()
    payload["sufficiency"]["claims"][0]["observation_refs"] = ["not:admitted"]
    with pytest.raises(ValueError, match="outside admitted resources"):
        research_output_document(SufficiencyResearchReviewResponse, payload, context)


def test_runtime_versions_preserve_focused_boundaries_and_require_new_audit_schema():
    parent = research_versions(program())
    child = focused_versions(parent)
    assert child.capability_versions["evidence-sufficiency"] == "v0.1"
    assert "world-knowledge" not in child.capability_versions
    assert child.prompt.startswith(parent.prompt)
    schema = structured_schema(SufficiencyResearchReviewResponse)
    assert "sufficiency" in schema["required"]
    with pytest.raises(ValidationError):
        SufficiencyResearchReviewResponse(verdict="ACCEPT", summary="No audit")


def test_gate_enforces_audit_even_if_material_issue_was_removed():
    _, proposal, observations = proposal_fixture()
    audit = audit_fixture(proposal, observations)
    audit["claims"][0]["supported"] = False
    result = reviewed(audit=audit)
    stripped = result[3].model_copy(update={"issues": ()})
    assert review_disposition(proposal, stripped) == "WITHHELD"
    validate_sufficiency_review(SufficiencyReview.model_validate(audit), proposal, observations)


@pytest.mark.parametrize("cite_missing", [False, True], ids=["explain-only", "foreign-citation"])
def test_tc_res05_022_missing_history_is_explainable_without_admitting_its_source(cite_missing):
    intent, proposal, observations, _, context, _ = reviewed()
    missing = ResearchHistoryItem(
        action_ref="inspect:missing",
        action="inspect",
        summary="Prior window unavailable",
        observation_refs=("source:history-only",),
    )
    context = context.model_copy(update={"history": (missing,)})
    model = Model(
        {
            "verdict": "ACCEPT",
            "summary": "The supplied sample answers the bounded question.",
            "issues": [
                {
                    "severity": "MINOR",
                    "category": "Missing history record",
                    "summary": "The earlier inspection's observation was not supplied.",
                    "observation_refs": ["source:history-only"] if cite_missing else [],
                }
            ],
            "checkpoints": [
                {
                    "action_ref": missing.action_ref,
                    "assessment": "UNASSESSABLE",
                    "summary": "Missing observation is not inspected evidence.",
                }
            ],
            "sufficiency": audit_fixture(proposal, observations),
        }
    )

    def evaluate():
        return run(
            ResearchReviewer(model=model, sufficiency_review=True).review(
                intent,
                proposal,
                observations,
                operation_ref="review:missing-history",
                assessed_at=context.observed_at,
                history=context.history,
                investigation=context,
            )
        )

    if cite_missing:
        with pytest.raises(ValueError, match="unknown evidence references"):
            evaluate()
    else:
        assert evaluate().publication_disposition == "SUPPORTED"
        request = model.calls[0][0]
        assert request.prompt_version.endswith("sufficiency-v0.5")
        assert request.output_schema_version.endswith("sufficiency-v0.1")


def test_tc_res05_011_023_combined_support_cites_all_linked_support_not_competitors():
    evidence = json.loads(
        (
            Path(__file__).resolve().parents[2]
            / "docs/quality/reports/res05-semantic-execution.json"
        ).read_text()
    )
    case = next(c for c in evidence["attempts"] if c["attempt"] == "multi-source-2")
    original = ResearchPublication.model_validate(case["proposal"])
    sources = tuple(SourceObservation.model_validate(o) for o in case["context"]["observations"])
    finding = next(f for f in original.outcome.findings if f.finding_ref == "finding:birch")
    before = project_declared_publication(original, sources)
    assert next(
        f for f in before.briefing.findings if f.finding_ref == finding.finding_ref
    ).citation_observation_refs == ("source:3",)
    # A competing reference alone is not a supporting citation. Add the explicit
    # first-report assessment; projection must now retain both supporting roles.
    source = next(o for o in sources if o.observation_ref == "source:2")
    assessment = original.assessments[1].model_copy(
        update={
            "assessment_ref": "assessment:birch-first-support",
            "observation_ref": source.observation_ref,
            "claim": finding.claim,
            "supporting_excerpt": source.excerpt,
            "support": SupportStatus.SUPPORTED,
            "limitations": (
                "Supports the first attributed report; the second report remains disputed.",
            ),
            "competing_observation_refs": (),
        }
    )
    updated = original.model_copy(
        update={
            "assessments": (*original.assessments, assessment),
            "outcome": original.outcome.model_copy(
                update={
                    "findings": tuple(
                        f.model_copy(
                            update={
                                "assessment_refs": (*f.assessment_refs, assessment.assessment_ref)
                            }
                        )
                        if f.finding_ref == finding.finding_ref
                        else f
                        for f in original.outcome.findings
                    ),
                }
            ),
        }
    )
    projected = project_declared_publication(updated, sources)
    actual = next(f for f in projected.briefing.findings if f.finding_ref == finding.finding_ref)
    assert actual.citation_observation_refs == ("source:3", "source:2")
    assert "source:1" not in actual.citation_observation_refs
