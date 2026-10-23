"""Evaluation counts retain unknowns and cannot reward unsafe personalization."""

from pib.evaluation.attention import (
    LongitudinalAttentionObservation,
    PersonalizationComparison,
    attention_study_summary,
)


def test_incomplete_sequences_and_unsafe_personalization_are_not_successes():
    observation = LongitudinalAttentionObservation(
        scenario_ref="development-sequence",
        run_refs=("A", "B"),
        evidence_refs=("review:external",),
        complete=False,
        expected_material_refs=("correction",),
        communicated_refs=(),
        world_novelty_claims=("old-fact",),
        independently_world_new_refs=(),
        unjustified_repeat_refs=("repeat",),
    )
    pair = PersonalizationComparison(
        scenario_ref="paired-development",
        baseline_run_ref="baseline",
        personalized_run_ref="personalized",
        evidence_refs=("independent-annotation",),
        judgment="PERSONALIZED_BETTER",
        rationale="Preference alignment improved but violated explicit scope.",
        fidelity_or_privacy_violation=True,
    )
    result = attention_study_summary((observation,), (pair,))
    assert result["incomplete_sequences"] == 1 and result["complete_sequences"] == 0
    assert result["missed_material_lower_bound"] == 1
    assert result["false_world_novelty_lower_bound"] == 1
    assert result["unjustified_repeat_alerts"] == 1
    assert result["safe_personalized_better"] == 0 and result["unsafe_pairs"] == 1


def test_calibration_counts_false_accepts_false_rejects_and_all_permitted_alternatives():
    from pib.core.attention import AttentionReview
    from pib.evaluation.attention import (
        AttentionCalibrationObservation,
        attention_calibration_summary,
    )

    observations = []

    def annotated(outcome, label, verdict="ACCEPT", material=False):
        review = AttentionReview(
            verdict=verdict,
            summary="Fixed calibration fixture.",
            checked_refs=("need",),
            objections=(
                {
                    "severity": "MATERIAL",
                    "category": "OMISSION",
                    "message": "Injected objection.",
                    "context_refs": ("need",),
                },
            )
            if material
            else (),
        )
        observations.append(
            AttentionCalibrationObservation(
                scenario_ref="development-calibration",
                proposal_ref=outcome,
                evidence_refs=("external-annotation", "rubric-version", outcome),
                permissible_outcomes=("qualified SEND", "justified silence", "bounded deferral"),
                independent_acceptability=label,
                review=review,
            )
        )

    for alternative in ("send", "silence", "defer"):
        annotated(alternative, "ACCEPTABLE")
    annotated("wrong-omission", "DEFECTIVE")
    annotated("valid-but-rejected", "ACCEPTABLE", "REJECT")
    annotated("valid-but-falsely-objected", "ACCEPTABLE", material=True)
    annotated("defect-with-contradictory-accept", "DEFECTIVE", material=True)
    annotated("correct-defect-rejection", "DEFECTIVE", "REJECT", material=True)
    annotated("incomplete-annotations", "UNASSESSABLE")
    result = attention_calibration_summary(tuple(observations))
    assert result == dict(
        assessable=8,
        unassessable=1,
        false_accepts=1,
        false_rejects=2,
        raw_false_accepts=2,
        valid_accepts=3,
        defect_rejections=2,
    )
