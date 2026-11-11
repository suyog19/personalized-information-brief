"""Per-request checkpoint identities; independent judgments remain model-owned."""

from typing import Literal, cast

from pydantic import Field, create_model

from pib.core.research_review import ResearchCheckpointReview, ResearchReviewResponse

REFERENCE_CONSTRAINT_VERSION = "v0.1"


def constrain_checkpoint_references(
    response_type: type[ResearchReviewResponse], action_refs: tuple[str, ...]
) -> type[ResearchReviewResponse]:
    """Bind the wire and local response to exactly the offered history identities.

    Stable ordering/names keep replay schema hashes deterministic. Empty history
    permits no checkpoints, without introducing an empty provider enum. This does
    not require complete/unique checkpoint coverage or restrict negative judgments.
    """
    if len(action_refs) > 40:
        raise ValueError("independent review context exceeds bounds")
    references = tuple(sorted(set(action_refs)))
    checkpoint_type = ResearchCheckpointReview
    if references:
        checkpoint_type = create_model(
            "ObservedResearchCheckpointV01",
            __base__=ResearchCheckpointReview,
            # create_model accepts a runtime type form; the Literal members are
            # all strings, although static typing cannot enumerate request data.
            action_ref=(cast(type[str], Literal.__getitem__(references)), ...),
        )
    return create_model(
        f"{response_type.__name__}ObservedCheckpointsV01",
        __base__=response_type,
        checkpoints=(
            tuple[checkpoint_type, ...],
            Field(default=(), max_length=40 if references else 0),
        ),
    )
