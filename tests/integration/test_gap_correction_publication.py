"""Sanitized authored failure shape through real privacy/accounting/publication.

Every semantic response below is scripted from synthetic admitted inputs. No
captured provider output is rewritten and no semantic-quality success is claimed.
"""

import json

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.research.models import ResearchDecision
from pib.agents.research.skills import SYNTHESIS_RECONCILIATION_GUIDANCE
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse
from pib.model.models import ModelResponse, ModelUsage
from tests.integration.test_personalized_correction_sequence import (
    PrivacyScript,
    drive,
    fixture,
    run,
)
from tests.runtime.integrated_research_support import synthetic_publication_suffix

GAP = "The fictional system's current supported designation remains unverified."
GOAL = "Establish the measured result and the fictional system's current supported designation."


class GapScript(PrivacyScript):
    def __init__(self, database, mode):
        super().__init__(database, mode)
        self.proposals, self.reviews, self.decisions = [], [], []
        self.reject_correction = False
        self.honest_initial = False

    async def generate(self, request, output_type):
        if not issubclass(
            output_type, (ResearchDecision, ResearchPublication, ResearchReviewResponse)
        ):
            return await super().generate(request, output_type)
        value = json.loads(request.input_json)
        if issubclass(output_type, ResearchDecision):
            if not value["history"]:
                output = {
                    "action": "search",
                    "skill": "discovery",
                    "summary": "Find a primary study.",
                    "query": "fictional controlled measurement",
                }
            elif not value["observations"]:
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Inspect the study. " + GAP,
                    "url": "https://source.example/measurement",
                    "gaps": [GAP],
                }
            else:
                output = {"action": "finish", "skill": "synthesis", "summary": GAP, "gaps": [GAP]}
            self.decisions.append(output)
        elif issubclass(output_type, ResearchPublication):
            assert SYNTHESIS_RECONCILIATION_GUIDANCE in request.instructions
            assert any(GAP in h["summary"] for h in value["history"])
            source = value["observations"][0]
            corrected = bool(value.get("correction_feedback"))
            honest = corrected or self.honest_initial
            suffix = synthetic_publication_suffix(request.operation_ref)
            link = {
                "canonical_ref": value["intent"]["canonical_ref"],
                "canonical_version": value["intent"]["version"],
            }
            finding_ref, assessment_ref = "finding:" + suffix, "assessment:" + suffix
            excerpt = "Measured result 42."
            assert excerpt in source["excerpt"]
            claim = (
                "Measured result 42 establishes universal stability."
                if (corrected and self.reject_correction)
                else excerpt
            )
            output = {
                "outcome": {
                    "outcome_ref": "outcome:" + suffix,
                    "run_ref": value["run_ref"],
                    "intent": link,
                    "assessment": "PARTIAL" if honest else "SUFFICIENT",
                    "stop_reason": "LIMIT_REACHED" if honest else "EVIDENCE_SUFFICIENT",
                    "findings": [
                        {
                            "finding_ref": finding_ref,
                            "claim": claim,
                            "assessment_refs": [assessment_ref],
                            "uncertainty": None,
                        }
                    ],
                    "unmet_requirements": [GAP] if honest else [],
                    "limitations": [
                        "One controlled measurement is not a current-status determination."
                    ],
                    "evaluated_at": value["observed_at"],
                },
                "briefing": {
                    "briefing_ref": "briefing:" + suffix,
                    "outcome_ref": "outcome:" + suffix,
                    "run_ref": value["run_ref"],
                    "intent": link,
                    "title": "Fictional system study",
                    "summary": claim + (" " + GAP if honest else ""),
                    "findings": [
                        {
                            "finding_ref": finding_ref,
                            "text": claim,
                            "citation_observation_refs": [source["observation_ref"]],
                        }
                    ],
                    "limitations": [
                        "One controlled measurement is not a current-status determination."
                    ],
                    "observed_through": value["observed_at"],
                },
                "assessments": [
                    {
                        "assessment_ref": assessment_ref,
                        "observation_ref": source["observation_ref"],
                        "claim": claim,
                        "supporting_excerpt": excerpt,
                        "support": "SUPPORTED",
                        "limitations": [],
                        "competing_observation_refs": [],
                    }
                ],
            }
            self.proposals.append(output)
        else:
            proposal = value["proposal"]
            source = value["observations"][0]
            finding_ref = proposal["outcome"]["findings"][0]["finding_ref"]
            corrected = bool(value.get("correction_feedback"))
            faithful = corrected or self.honest_initial
            rejected = not faithful or self.reject_correction
            output = {
                "verdict": "REJECT" if rejected else "QUALIFY",
                "summary": "Current status is unresolved; the measured claim remains supported.",
                "issues": [
                    {
                        "severity": "MATERIAL",
                        "category": "support" if corrected else "coverage",
                        "summary": "The universal-stability inference is unsupported."
                        if corrected
                        else ("The complete-coverage claim is unsupported by retained evidence."),
                        "finding_refs": [finding_ref],
                        "observation_refs": [source["observation_ref"]],
                    }
                ]
                if rejected
                else [],
                "checkpoints": [
                    {
                        "action_ref": item["action_ref"],
                        "assessment": "SATISFACTORY",
                        "summary": "The scoped inspected measurement is retained.",
                    }
                    for item in value["observed_history"]
                ],
                "caveats": ["Scripted judgments demonstrate control paths only."],
                "sufficiency": {
                    "target": GOAL,
                    "requirements": [
                        {
                            "requirement": "The measured result",
                            "status": "ESTABLISHED",
                            "material": True,
                            "reported_faithfully": True,
                            "observation_refs": [source["observation_ref"]],
                            "explanation": "The inspected study explicitly states the measurement.",
                        },
                        {
                            "requirement": GAP,
                            "status": "UNANSWERED",
                            "material": True,
                            "reported_faithfully": faithful,
                            "observation_refs": [],
                            "explanation": "Measurement alone does not establish status.",
                        },
                    ],
                    "claims": [
                        {
                            "finding_ref": finding_ref,
                            "supported": not (corrected and self.reject_correction),
                            "observation_refs": [source["observation_ref"]],
                            "explanation": "The exact measurement is in the inspected passage.",
                        }
                    ],
                    "source_origins": [
                        {
                            "observation_refs": [source["observation_ref"]],
                            "common_origin": "One controlled primary study.",
                        }
                    ],
                    "summary_supported": not (corrected and self.reject_correction),
                    "qualifications_preserved": True,
                    "stopping": "LIMITED",
                    "stopping_reason": "The admitted investigation ended.",
                },
            }
            self.reviews.append(output)
        return ModelResponse(
            output=output_type.model_validate(output).model_dump(mode="json"),
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=100, output_tokens=100),
        )


@pytest.mark.parametrize("fresh_veto", [False, True])
def test_honest_partial_can_publish_only_after_new_review_and_all_existing_checks(fresh_veto):
    async def exercise():
        app, research, service, owner, launch, _ = await fixture(model_factory=GapScript, goal=GOAL)
        script = service.execution.model
        script.reject_correction = fresh_veto
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        assert len(script.proposals) == len(script.reviews) == 2
        assert (
            script.proposals[0]["outcome"]["assessment"] == "SUFFICIENT"
        )  # intentional invalid control
        original = final.working_state["correction_original"]
        assert original["disposition"] == "WITHHELD"
        assert original["review"]["sufficiency"]["requirements"][1]["status"] == "UNANSWERED"
        assert any(GAP in d["summary"] for d in script.decisions)
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert completion.proposal.outcome.assessment == "PARTIAL"
        assert completion.proposal.outcome.unmet_requirements == (GAP,)
        assert completion.review.assessment_ref != original["review"]["assessment_ref"]
        briefs = await PostgresFinalBriefs(app.database).list(owner, launch.admission.tracking_ref)
        if fresh_veto:
            assert completion.disposition == "WITHHELD" and not briefs
        else:
            assert completion.disposition == "QUALIFIED" and len(briefs) == 1
            assert GAP in briefs[0].content.unresolved_requirements
            assert GAP in completion.proposal.briefing.limitations
        children = [r for r in script.privacy_calls if r.operation_ref.endswith(":post-response:1")]
        assert len(children) == (2 if fresh_veto else 4)
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


def test_privacy_pin_does_not_enable_unbounded_personalized_gap_acquisition():
    class HonestPartial(GapScript):
        def __init__(self, database, mode):
            super().__init__(database, mode)
            self.honest_initial = True

    async def exercise():
        app, research, service, owner, launch, _ = await fixture(
            model_factory=HonestPartial,
            resource="gap-guard",
            goal=GOAL,
        )
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "COMPLETED", final.snapshot.error
        events = await research.sessions.events(owner, launch.admission.run_ref)
        gap = next(e for e in events if e["kind"] == "research.gap-recovery.admission")
        assert gap["data"]["reason"] in {
            "FEASIBILITY_UNKNOWN",
            "PRIVACY_WRAPPER_CAPACITY_UNKNOWN",
        }
        assert len(service.execution.model.proposals) == 1
        assert not final.working_state.get("correction_feedback")
        assert not any(
            r.operation_ref.endswith(":post-response:1")
            for r in service.execution.model.privacy_calls
        )
        briefs = await PostgresFinalBriefs(app.database).list(owner, launch.admission.tracking_ref)
        assert len(briefs) == 1 and GAP in briefs[0].content.unresolved_requirements

    run(exercise())
