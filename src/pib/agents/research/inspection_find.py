"""Versioned find-in-page decision for denial-guarded ordinary investigation (v0.1).

The base decision schemas stay digest-locked; this adds one optional field in a
separately versioned subclass, selected only when the run pins research-inspection-find.
"""

from pydantic import Field, model_validator

from pib.agents.research.inspection_denials import (
    DirectoryGuardedResearchDecision,
    GuardedResearchDecision,
)
from pib.tools.inspection_find import (
    INSPECTION_FIND_VERSION,
    MAX_FIND_CHARACTERS,
    MIN_FIND_CHARACTERS,
)

INSPECTION_FIND_SUFFIX = "-inspection-find-" + INSPECTION_FIND_VERSION

INSPECTION_FIND_GUIDANCE = """
Inspection find v0.1. When a page is long (total_characters well beyond the window) and
you already know a short distinctive term the needed passage should contain, set find on
an inspect decision to a 2-80 character phrase, for example a named measure, programme,
or figure label. The reader places the ordinary window at the first literal,
case-insensitive occurrence at or after offset (after section, when given) and reports
where further matches start; set offset to one of those positions to continue. Find
locates text only: it does not establish relevance or support, and a missing phrase
admits no evidence. Find is not applied to PDF pages. Set find to null otherwise.
"""


class FindGuardedResearchDecision(GuardedResearchDecision):
    find: str | None = Field(
        default=None,
        min_length=MIN_FIND_CHARACTERS,
        max_length=MAX_FIND_CHARACTERS,
        pattern=r"\S",
    )

    @model_validator(mode="after")
    def inspection_find(self) -> "FindGuardedResearchDecision":
        if self.find is not None and self.action != "inspect":
            raise ValueError("Only inspection may request find")
        return self


class DirectoryFindGuardedResearchDecision(
    DirectoryGuardedResearchDecision, FindGuardedResearchDecision
):
    pass


def decision_find(decision: object) -> str | None:
    if isinstance(decision, FindGuardedResearchDecision) and decision.action == "inspect":
        return decision.find
    return None
