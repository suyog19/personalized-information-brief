"""Study accounting from independent case annotations, never internal ACCEPT labels."""

from typing import Literal

from pydantic import Field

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
