"""Bounds over existing independent coverage; no alternate requirements or workflow."""

import hashlib
import json
from typing import Literal

from pydantic import Field

from pib.core.research_review import IndependentResearchReview
from pib.core.types import Contract


class GapRecoveryClosure(Contract):
    """Application decision about this pass, never an evidence/coverage judgment."""

    reason: Literal[
        "INVALID_REQUIREMENT_REFERENCE",
        "DUPLICATE_ACTION",
        "ACTION_ALLOWANCE_EXHAUSTED",
        "MODEL_STOP",
        "UNSUPPORTED_ACTION",
        "ADMISSION_REFUSED",
        "UNRETAINED_CANDIDATE",
        "SOURCE_PERMISSION_UNAVAILABLE",
    ]
    unused_actions: int = Field(ge=0, le=3)
    tool_actions: int = Field(ge=0, le=3)


def material_gap_references(review: IndependentResearchReview) -> tuple[str | None, ...]:
    """Aligned references to exact retained judgments; no second requirement inventory."""
    if review.sufficiency is None:
        return ()
    digest = (
        hashlib.sha256(
            json.dumps(
                review.model_dump(mode="json"),
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode()
        )
        .hexdigest()
        .translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
    )
    # Lossless 256-bit identity using letters only: generated numeric runs must
    # not resemble payment data to the unchanged conservative privacy guards.
    return tuple(
        f"gap:{digest}:{index}"
        if review.publication_disposition != "WITHHELD"
        and r.material
        and r.status not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
        else None
        for index, r in enumerate(review.sufficiency.requirements)
    )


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
