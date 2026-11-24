"""What the answer writer reads: each found passage with its neighbours.

Search ranks small passages, which keeps it precise. A small passage alone can lack
the sentence before it or the rest of its clause, so the writer receives each found
passage widened by the passages just before and after it in the same section,
within a size budget. Each part keeps its own passage number, so a citation still
points at the exact passage that holds the quoted words.
"""

from dataclasses import dataclass
from typing import Any

from pib.library.chunking import new_text

CONTEXT_VERSION = "library-context-v0.1"
CONTEXT_CHARACTERS = 2600


@dataclass(frozen=True)
class Part:
    chunk_no: int
    text: str
    locator: dict[str, Any]


def neighbour_keys(results: list[dict[str, Any]], limit: int) -> list[tuple[str, int, int]]:
    """Passages just before and after each of the first `limit` distinct results."""
    keys: list[tuple[str, int, int]] = []
    for hit in results[:limit]:
        for chunk_no in (hit["passage"] - 1, hit["passage"] + 1):
            if chunk_no >= 0:
                keys.append((hit["document_id"], hit["version"], chunk_no))
    return keys


def _same_place(a: dict[str, Any], b: dict[str, Any]) -> bool:
    if (a.get("headings") or []) != (b.get("headings") or []):
        return False
    if a.get("slide") != b.get("slide") or bool(a.get("speaker_notes")) != bool(
        b.get("speaker_notes")
    ):
        return False
    return not (a.get("section") and b.get("section") and a["section"] != b["section"])


def widen(
    results: list[dict[str, Any]],
    neighbours: list[dict[str, Any]],
    *,
    limit: int,
    budget: int = CONTEXT_CHARACTERS,
) -> list[dict[str, Any]]:
    """Up to `limit` passages for the writer, in result order, each with its parts."""
    nearby = {(n["document_id"], n["version"], n["chunk_no"]): n for n in neighbours}
    hits = results[:limit]
    found = {(h["document_id"], h["version"], h["passage"]) for h in hits}
    used: set[tuple[str, int, int]] = set()
    out: list[dict[str, Any]] = []
    for hit in hits:
        document, version, chunk_no = hit["document_id"], hit["version"], hit["passage"]
        parts = [Part(chunk_no, hit["text"], hit["locator"])]
        size = len(hit["text"])
        # Prefer the passage before (it usually holds the lead-in), then after.
        for other in (chunk_no - 1, chunk_no + 1):
            row = nearby.get((document, version, other))
            # A neighbour that is itself a result, or already widens another result,
            # is not repeated.
            key = (document, version, other)
            if row is None or key in found or key in used:
                continue
            if not _same_place(hit["locator"], row["locator"]):
                continue
            if size + len(row["body"]) > budget:
                continue
            parts.append(Part(other, row["body"], row["locator"]))
            used.add(key)
            size += len(row["body"])
        parts.sort(key=lambda p: p.chunk_no)
        text = "\n\n".join(
            part.text if index == 0 else new_text(part.text, part.locator)
            for index, part in enumerate(parts)
        )
        pages = [p.locator["page_start"] for p in parts if "page_start" in p.locator]
        ends = [
            p.locator.get("page_end", p.locator["page_start"])
            for p in parts
            if "page_start" in p.locator
        ]
        locator = dict(hit["locator"])
        if pages:
            locator["page_start"], locator["page_end"] = min(pages), max(ends)
        locator.pop("overlap", None)
        out.append(
            {
                "document_id": document,
                "title": hit["title"],
                "version": version,
                "passage": chunk_no,
                "text": text,
                "locator": locator,
                "parts": tuple(parts),
            }
        )
    return out
