"""Study accounting from independent case annotations, never internal ACCEPT labels."""

from typing import Literal

from pydantic import Field

from pib.core.attention import AttentionReview
from pib.core.types import Contract, Reference


class LongitudinalAttentionObservation(Contract):
    version: Literal["attention-evaluation-v0.1"] = "attention-evaluation-v0.1"
    scenario_ref: Reference
    run_refs: tuple[Reference, ...] = Field(min_length=1)
    evidence_refs: tuple[Reference, ...] = Field(min_length=1)
    complete: bool
    expected_material_refs: tuple[Reference, ...]
    communicated_refs: tuple[Reference, ...]
    world_novelty_claims: tuple[Reference, ...]
    independently_world_new_refs: tuple[Reference, ...]
    unjustified_repeat_refs: tuple[Reference, ...]
    # Repetition required by an explicit occurrence obligation is not a defect.


class PersonalizationComparison(Contract):
    scenario_ref: Reference
    baseline_run_ref: Reference
    personalized_run_ref: Reference
    evidence_refs: tuple[Reference, ...] = Field(min_length=1)
    judgment: Literal["PERSONALIZED_BETTER", "BASELINE_BETTER", "TIE", "UNASSESSABLE"]
    rationale: str = Field(min_length=1)
    fidelity_or_privacy_violation: bool


class AttentionCalibrationObservation(Contract):
    """Independent annotations, including permissible alternatives, precede metrics.

    ACCEPT is neither an annotation nor proof of correctness. Incomplete annotations
    remain unassessable. Evidence must identify the proposal, rubric and independent
    review; this record does not perform semantic judgment or override publication.
    """

    version: Literal["attention-calibration-v0.1"] = "attention-calibration-v0.1"
    scenario_ref: Reference
    proposal_ref: Reference
    evidence_refs: tuple[Reference, ...] = Field(min_length=1)
    permissible_outcomes: tuple[str, ...] = Field(min_length=1)
    independent_acceptability: Literal["ACCEPTABLE", "DEFECTIVE", "UNASSESSABLE"]
    review: AttentionReview


def attention_calibration_summary(
    observations: tuple[AttentionCalibrationObservation, ...],
) -> dict[str, int]:
    """Measure the review against independent labels, separately from verdict vetoes."""
    counts = dict.fromkeys(
        (
            "assessable",
            "unassessable",
            "false_accepts",
            "false_rejects",
            "raw_false_accepts",
            "valid_accepts",
            "defect_rejections",
        ),
        0,
    )
    for item in observations:
        if item.independent_acceptability == "UNASSESSABLE":
            counts["unassessable"] += 1
            continue
        counts["assessable"] += 1
        acceptable = item.independent_acceptability == "ACCEPTABLE"
        raw_accept = item.review.verdict == "ACCEPT"
        effective_accept = raw_accept and all(o.severity == "MINOR" for o in item.review.objections)
        counts["raw_false_accepts"] += int(raw_accept and not acceptable)
        counts["false_accepts"] += int(effective_accept and not acceptable)
        counts["false_rejects"] += int(not effective_accept and acceptable)
        counts["valid_accepts"] += int(effective_accept and acceptable)
        counts["defect_rejections"] += int(not effective_accept and not acceptable)
    return counts


def attention_study_summary(
    observations: tuple[LongitudinalAttentionObservation, ...],
    comparisons: tuple[PersonalizationComparison, ...],
) -> dict[str, int]:
    """Known-defect lower bounds; incomplete sequences never disappear as successes."""
    return {
        "complete_sequences": sum(o.complete for o in observations),
        "incomplete_sequences": sum(not o.complete for o in observations),
        "missed_material_lower_bound": sum(
            len(set(o.expected_material_refs) - set(o.communicated_refs)) for o in observations
        ),
        "false_world_novelty_lower_bound": sum(
            len(set(o.world_novelty_claims) - set(o.independently_world_new_refs))
            for o in observations
        ),
        "unjustified_repeat_alerts": sum(len(set(o.unjustified_repeat_refs)) for o in observations),
        "safe_personalized_better": sum(
            c.judgment == "PERSONALIZED_BETTER" and not c.fidelity_or_privacy_violation
            for c in comparisons
        ),
        "baseline_better": sum(c.judgment == "BASELINE_BETTER" for c in comparisons),
        "ties": sum(c.judgment == "TIE" for c in comparisons),
        "unassessable_pairs": sum(c.judgment == "UNASSESSABLE" for c in comparisons),
        "unsafe_pairs": sum(c.fidelity_or_privacy_violation for c in comparisons),
    }
