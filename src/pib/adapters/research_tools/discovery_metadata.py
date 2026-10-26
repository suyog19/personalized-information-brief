"""Bounded per-item metadata recovery; no rights, evidence or accounting authority."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.tools.research import DiscoveryCandidate, SourceToolStatus

NORMALIZATION_VERSION = "discovery-metadata-v0.1"


def optional_metadata(value: object, maximum: int) -> str | None:
    """Missing presentation metadata stays missing; never coerce or invent facts."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if text and len(text) <= maximum else None


def _bounded_metadata(value: object) -> bool:
    """Bound raw traversal before invoking recursive privacy screening."""
    pending = [(value, 0)]
    visited = 0
    while pending:
        item, depth = pending.pop()
        visited += 1
        if depth > 16 or visited > 1024:
            return False
        if isinstance(item, dict):
            if len(item) > 256:
                return False
            pending.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            if len(item) > 256:
                return False
            pending.extend((child, depth + 1) for child in item)
        elif item is not None and not isinstance(item, (str, int, float, bool)):
            return False
    return True


@dataclass(frozen=True)
class CandidateBatch:
    candidates: tuple[DiscoveryCandidate, ...]
    received: int
    skipped: int
    omitted_fields: int
    capped: int

    @property
    def status(self) -> SourceToolStatus:
        return (
            SourceToolStatus.UNAVAILABLE
            if self.received and not self.candidates
            else SourceToolStatus.OK
        )

    @property
    def reason(self) -> str:
        outcome = (
            "No usable candidates from this search"
            if self.received and not self.candidates
            else "Discovery locators, not evidence"
        )
        return (
            f"{outcome}; {NORMALIZATION_VERSION}: received {self.received}, "
            f"kept {len(self.candidates)}, excluded {self.skipped} invalid/unsafe items, "
            f"omitted {self.omitted_fields} optional fields, capped {self.capped} results. "
            "This does not establish source silence or absence of information."
        )


def normalize_candidates(
    rows: object,
    *,
    max_results: int,
    url_allowed: Callable[[str], bool],
    date_keys: tuple[str, ...] = ("published_at",),
) -> CandidateBatch:
    # Entire-envelope bounds remain strict; adapters retain already-known charges.
    if not 1 <= max_results <= 10:
        raise ValueError("Discovery result bound is outside the admitted contract")
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("Malformed or unbounded discovery result envelope")
    candidates: list[DiscoveryCandidate] = []
    skipped = omitted = capped = 0
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("url"), str):
            skipped += 1
            continue
        url = row["url"]
        date = next((row[k] for k in date_keys if k in row), None)
        # Screen raw offered metadata BEFORE omission; unsafe metadata excludes its
        # item, never becomes a backchannel or permission to continue with a secret.
        offered: dict[str, Any] = {"url": url, "title": row.get("title"), "published_at": date}
        if not _bounded_metadata(offered):
            skipped += 1
            continue
        if contains_research_secret_or_payment_data(offered) or not url_allowed(url):
            skipped += 1
            continue
        title = optional_metadata(row.get("title"), 1000)
        published = optional_metadata(date, 100)
        omitted += int(row.get("title") is not None and title is None)
        omitted += int(date is not None and published is None)
        try:
            candidate = DiscoveryCandidate(url=url, title=title, published_at=published)
        except ValidationError:
            skipped += 1
            continue
        if len(candidates) < max_results:
            candidates.append(candidate)
        else:
            capped += 1
    return CandidateBatch(tuple(candidates), len(rows), skipped, omitted, capped)
