"""What the answer writer reads: each found passage with its neighbours.

Search ranks small passages, which keeps it precise. A small passage alone can lack
the sentence before it or the rest of its clause, so the writer receives each found
passage widened by the passages just before and after it in the same section,
within a size budget. Inside a numbered section, a passage from the middle of the
section also carries the section's opening sentence ("7. A Controller may process
personal data for these uses:"), because a clause such as "(i) for employment"
means nothing without it, and the independent checker sees only the passages a
sentence cites. Each part keeps its own passage number, so a citation still points
at the exact passage that holds the quoted words.
"""

import re
from dataclasses import dataclass
from typing import Any

from pib.library.chunking import CLAUSE, SENTENCE, new_text

CONTEXT_VERSION = "library-context-v0.2"
CONTEXT_CHARACTERS = 2600
OPENING_CHARACTERS = 400
MIN_OPENING_CHARACTERS = 40
GAP = "[…]"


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


def opening_keys(results: list[dict[str, Any]], limit: int) -> list[tuple[str, int, str, int]]:
    """For results inside a numbered section: (document, version, section, passage)."""
    return [
        (hit["document_id"], hit["version"], str(hit["locator"]["section"]), hit["passage"])
        for hit in results[:limit]
        if hit["locator"].get("section") and hit["passage"] > 0
    ]


def opening_sentence(body: str, locator: dict[str, Any]) -> str:
    """A section's lead-in: its text up to the first clause, else its first sentence."""
    text = new_text(body, locator).strip()
    start = text.find(f"{locator.get('section')}.") if locator.get("section") else -1
    if start > 0:
        text = text[start:]  # skip a chapter heading the passage opens with
    # "4. (1) A person may ..." keeps its first sub-section's words: only a clause
    # that starts after a real lead-in ends it.
    clause = next((m for m in CLAUSE.finditer(text) if m.start() >= MIN_OPENING_CHARACTERS), None)
    if clause is not None:
        text = text[: clause.start()]
    elif len(text) > OPENING_CHARACTERS:
        # The first sentence after the section number ("5. " is not a sentence).
        number = re.match(r"\d{1,3}[A-Z]?\.\s+", text)
        skip = number.end() if number else 0
        text = text[:skip] + SENTENCE.split(text[skip:])[0]
    text = text.strip()
    if len(text) > OPENING_CHARACTERS:
        cut = text.rfind(" ", 0, OPENING_CHARACTERS)
        text = text[: cut if cut > 0 else OPENING_CHARACTERS] + " …"
    return text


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
    openings: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Up to `limit` passages for the writer, in result order, each with its parts.

    `openings` rows (from `section_openings`) name the passage they open in
    `for_passage`.
    """
    nearby = {(n["document_id"], n["version"], n["chunk_no"]): n for n in neighbours}
    firsts = {(o["document_id"], o["version"], o["for_passage"]): o for o in openings or []}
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
        # The section's opening sentence, when this passage does not already hold it.
        first = firsts.get((document, version, chunk_no))
        if first is not None and all(p.chunk_no > first["chunk_no"] for p in parts):
            lead = opening_sentence(first["body"], first["locator"])
            if lead:
                parts.append(Part(first["chunk_no"], lead, first["locator"]))
        parts.sort(key=lambda p: p.chunk_no)
        pieces: list[str] = []
        for index, part in enumerate(parts):
            if index and part.chunk_no > parts[index - 1].chunk_no + 1:
                pieces.append(GAP)  # passages left out between the two
            pieces.append(part.text if index == 0 else new_text(part.text, part.locator))
        text = "\n\n".join(pieces)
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
