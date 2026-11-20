"""Heading-aware passages sized for citation and for BGE's 512-token input."""

import re
from typing import Any

from pydantic import Field

from pib.core.types import Contract
from pib.library.extraction import Block, ExtractedDocument, ExtractionFailure

CHUNKER_VERSION = "library-chunk-v0.1"
TARGET_CHARACTERS = 1200
MAX_CHARACTERS = 1800
MIN_CHARACTERS = 300
MAX_CHUNKS = 5000
MAX_HEADING_CHARACTERS = 200


class Chunk(Contract):
    body: str = Field(min_length=1, max_length=MAX_CHARACTERS)
    locator: dict[str, Any]


def embedding_text(chunk: Chunk) -> str:
    """Passage text plus its heading path, so a short passage keeps its context."""
    headings = chunk.locator.get("headings") or []
    prefix = " > ".join(headings)
    if not prefix or chunk.body.startswith(headings[-1]):
        return chunk.body
    return prefix + "\n" + chunk.body


def chunk_document(document: ExtractedDocument) -> tuple[Chunk, ...]:
    chunks: list[Chunk] = []
    stack: list[tuple[int, str]] = []
    current: list[Block] = []
    current_headings: list[str] = []
    size = 0

    def emit(body: str, blocks: list[Block], headings: list[str]) -> None:
        chunks.append(_chunk(body, blocks, headings))
        if len(chunks) > MAX_CHUNKS:
            raise ExtractionFailure("DOCUMENT_LIMIT")

    def flush() -> None:
        nonlocal current, size
        if current:
            emit("\n\n".join(b.text for b in current), current, current_headings)
        current, size = [], 0

    for block in document.blocks:
        if current and block.slide != current[-1].slide:
            flush()
        if block.heading:
            if current and (size >= MIN_CHARACTERS or block.heading <= 2):
                flush()
            while stack and stack[-1][0] >= block.heading:
                stack.pop()
            stack.append((block.heading, block.text[:MAX_HEADING_CHARACTERS]))
        # A passage that opens with a heading carries only that heading's parents.
        context = [text for _, text in (stack[:-1] if block.heading else stack)]
        if len(block.text) > MAX_CHARACTERS:
            flush()
            for piece in _split(block.text):
                emit(piece, [block], [text for _, text in stack])
            continue
        if current and size + 2 + len(block.text) > MAX_CHARACTERS:
            flush()
        if not current:
            current_headings = context
        current.append(block)
        size += len(block.text) + (2 if size else 0)
        if size >= TARGET_CHARACTERS:
            flush()
    flush()
    if not chunks:
        raise ExtractionFailure("DOCUMENT_NO_TEXT")
    return tuple(chunks)


def _chunk(body: str, blocks: list[Block], headings: list[str]) -> Chunk:
    locator: dict[str, Any] = {}
    pages = [b.page for b in blocks if b.page is not None]
    if pages:
        locator["page_start"], locator["page_end"] = min(pages), max(pages)
    slides = [b.slide for b in blocks if b.slide is not None]
    if slides:
        locator["slide"] = slides[0]
        if all(b.notes for b in blocks):
            locator["speaker_notes"] = True
    if headings:
        locator["headings"] = headings[-6:]
    return Chunk(body=body, locator=locator)


def _split(text: str) -> list[str]:
    """Split an oversized paragraph at sentence, then word, boundaries."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        while len(sentence) > MAX_CHARACTERS:
            cut = sentence.rfind(" ", 0, TARGET_CHARACTERS)
            cut = cut if cut > MIN_CHARACTERS else TARGET_CHARACTERS
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > TARGET_CHARACTERS:
            pieces.append(current)
            current = sentence
        else:
            current = (current + " " + sentence).strip()
    if current:
        pieces.append(current)
    return [p for p in pieces if p]
