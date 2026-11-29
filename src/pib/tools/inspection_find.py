"""Agent-directed find-in-page for long sources (opt-in v0.1, Academic Demo only).

The research agent chooses a short phrase it already knows to look for. The reader only
locates literal occurrences of that phrase, as Ctrl-F would, and places the ordinary
bounded window at the first occurrence. It never judges which passage is relevant.
"""

import os
import re

INSPECTION_FIND = "research-inspection-find"
INSPECTION_FIND_VERSION = "v0.1"
INSPECTION_FIND_ENV = "PIB_RESEARCH_INSPECTION_FIND"

MIN_FIND_CHARACTERS = 2
MAX_FIND_CHARACTERS = 80
# The window starts a little before the match so the surrounding sentence stays readable.
FIND_LEAD_CHARACTERS = 1000
MAX_REPORTED_MATCHES = 10


def inspection_find_requested() -> bool:
    return os.environ.get(INSPECTION_FIND_ENV) == "1"


def _pattern(phrase: str) -> re.Pattern[str]:
    # Case-insensitive and whitespace-tolerant; positions refer to the original text.
    return re.compile(r"\s+".join(re.escape(word) for word in phrase.split()), re.IGNORECASE)


def find_phrase(text: str, phrase: str, start: int, limit: int) -> tuple[int, ...]:
    """Return up to ``limit`` starting positions of ``phrase`` at or after ``start``."""
    if not phrase.split():
        return ()
    found: list[int] = []
    for match in _pattern(phrase).finditer(text, start):
        found.append(match.start())
        if len(found) >= limit:
            break
    return tuple(found)


def find_window_start(search_start: int, first_match: int) -> int:
    return max(search_start, first_match - FIND_LEAD_CHARACTERS)


def find_reason(phrase: str | None, first: int, later: tuple[int, ...]) -> str:
    label = f'Phrase "{phrase}"' if phrase else "Requested phrase"
    reason = f"{label} found at character {first}"
    if later:
        reason += "; further matches start at characters " + ", ".join(str(p) for p in later)
    return (reason + ". Authorized original-source passage inspected")[:500]


def find_missing_reason(phrase: str | None, start: int, total: int) -> str:
    label = f'Phrase "{phrase}"' if phrase else "Requested phrase"
    return (f"{label} not found from character {start} of {total}; no evidence admitted")[:500]


FIND_NOT_APPLIED_TO_PDF = (
    "Find is not applied to PDF pages; choose a Page section. "
    "Authorized original-source passage inspected"
)
