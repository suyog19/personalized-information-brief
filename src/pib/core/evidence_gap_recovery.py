"""Bounds over existing independent coverage; no alternate requirements or workflow."""

from pib.core.research_review import IndependentResearchReview


def material_gaps(review: IndependentResearchReview) -> tuple[str, ...]:
    if review.sufficiency is None or review.publication_disposition == "WITHHELD":
        return ()  # No follow-up may override an independent veto.
    return tuple(
        r.requirement
        for r in review.sufficiency.requirements
        if r.material and r.status not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
    )


def recovery_remaining(*, used: bool, actions: int, ordinary_remaining: int) -> int:
    if actions < 0 or actions > 3 or (actions and not used):
        raise ValueError("invalid durable evidence-gap recovery allowance")
    return min(max(0, ordinary_remaining), 3 - actions) if used else 0
