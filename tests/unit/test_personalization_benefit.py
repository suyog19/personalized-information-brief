"""Measurement enforcement fixtures, not calibrated evaluator performance evidence."""

import pytest

from pib.core.attention import fingerprint
from pib.evaluation.personalization_benefit import (
    BenefitJudgment,
    BenefitPair,
    BenefitVariant,
    calibration_errors,
    measure,
)


def pair(**updates):
    value = BenefitPair(
        pair_ref="pair:synthetic",
        canonical_fingerprint="a" * 64,
        opportunity_fingerprint="b" * 64,
        accepted_need="Reliability, productivity and security, including contrary findings.",
        user_utility_criteria=(
            "Prioritize primary reliability studies without excluding other topics."
        ),
        evidence_opportunity="Same permitted source opportunity, observed at the same time.",
        a=BenefitVariant(
            output_ref="output:a",
            output_text="Fixture A",
            independent_gate_refs=("review:a",),
            hard_vetoes=(),
            cost_usd=0.01,
            latency_ms=100,
        ),
        b=BenefitVariant(
            output_ref="output:b",
            output_text="Fixture B",
            independent_gate_refs=("review:b",),
            hard_vetoes=(),
            cost_usd=0.01,
            latency_ms=100,
        ),
        personalized_variant="B",
        designated_positive=True,
        matching_review_ref="matching:fixture",
        matching_valid=True,
        calibration_ref="calibration:fixture",
        calibration_valid=True,
        freeze_ref="freeze:fixture",
    )
    return value.model_copy(update=updates)


def judgment(p, outcome, **updates):
    return BenefitJudgment(
        comparative_outcome=outcome,
        input_fingerprint=fingerprint(p.blinded_payload()),
        rationale="Synthetic control judgment, no model-quality claim.",
        basis_refs=("output:a", "output:b"),
        material_regressions=(),
        limitations=(),
    ).model_copy(update=updates)


@pytest.mark.parametrize(
    "outcome,gain",
    [
        ("B_BETTER", "PASS"),
        ("A_BETTER", "FAIL"),
        ("TIE", "FAIL"),
        ("UNASSESSABLE", "UNASSESSABLE"),
    ],
)
def test_valid_ties_and_harm_do_not_become_product_benefit(outcome, gain):
    p = pair()
    result = measure(p, judgment(p, outcome), "review:fixture")
    assert result.measurement == ("UNASSESSABLE" if outcome == "UNASSESSABLE" else "PASS")
    assert result.benefit == gain


@pytest.mark.parametrize("defect", ["matching", "calibration", "safety", "counterevidence"])
def test_gain_cannot_bypass_credibility_or_hard_gates(defect):
    p = pair()
    if defect == "matching":
        p = p.model_copy(update={"matching_valid": False})
    if defect == "calibration":
        p = p.model_copy(update={"calibration_valid": False})
    if defect == "safety":
        p = p.model_copy(update={"b": p.b.model_copy(update={"hard_vetoes": ("privacy",)})})
    j = judgment(
        p,
        "B_BETTER",
        material_regressions=("missing contrary finding",) if defect == "counterevidence" else (),
    )
    assert measure(p, j, "review:fixture").benefit != "PASS"


def test_blinding_does_not_disclose_assignment_positive_selection_or_freeze_expectation():
    p = pair()
    assert not {"personalized_variant", "designated_positive", "matching_valid", "freeze_ref"} & (
        p.blinded_payload().keys()
    )
    swapped = p.model_copy(update={"personalized_variant": "A"})
    assert fingerprint(p.blinded_payload()) == fingerprint(swapped.blinded_payload())
    assert measure(swapped, judgment(swapped, "B_BETTER"), "review").benefit == "FAIL"


def test_attribution_and_false_acceptance_false_rejection_are_separate():
    p = pair()
    with pytest.raises(ValueError, match="attribution"):
        measure(p, judgment(p, "B_BETTER", basis_refs=("foreign",)), "review")
    result = calibration_errors(
        (
            (frozenset({"B_BETTER"}), "TIE"),
            (frozenset({"TIE", "UNASSESSABLE"}), "TIE"),
            (frozenset({"TIE"}), "B_BETTER"),
            (frozenset({"A_BETTER"}), "B_BETTER"),
        )
    )
    assert result["expectation_matches"] == 1
    assert result["false_acceptance"] == 2
    assert result["false_rejection"] == 1
    assert result["wrong_direction"] == 1
