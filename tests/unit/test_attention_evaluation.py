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
