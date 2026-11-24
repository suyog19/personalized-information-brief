"""Structure-aware passages sized for citation and for the embedding model's input.

Documents are cut at their own structure first: headings, then chapters and numbered
sections found in the text (so a plain PDF of a law or contract still splits at
"7." and "CHAPTER II"), then clauses such as "(1)", "(a)" or "(iv)", then sentences
and finally words. Passages are small enough to be precise when searched; the
answer writer later receives each found passage together with its neighbours.
When a passage is cut for size inside one section, the next one repeats its last
sentence; `locator["overlap"]` records how many leading characters repeat, so the
original text can always be rebuilt exactly.
"""

import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import Field

from pib.core.types import Contract
from pib.library.extraction import Block, ExtractedDocument, ExtractionFailure

CHUNKER_VERSION = "library-chunk-v0.2"
TARGET_CHARACTERS = 800
MAX_CHARACTERS = 1200
MIN_CHARACTERS = 250
MAX_OVERLAP_CHARACTERS = 250
MAX_CHUNKS = 5000
MAX_HEADING_CHARACTERS = 200
# The stored body may carry a repeated sentence in front of a full-sized passage.
MAX_BODY_CHARACTERS = MAX_CHARACTERS + MAX_OVERLAP_CHARACTERS + 1

# Structure found inside text. A chapter or part heading is the keyword, a numeral
# and the upper-case title words that follow. A numbered section is a number and a
# full stop at the start of a line or after the end of a sentence, followed by a
# capital letter or a parenthesis (so "1.1 kW" and "page 2." never match).
_AFTER = r"(?:^|(?<=\n)|(?<=[.;:!?\"'\)\]”’—–]\s))"
STRUCTURE = re.compile(
    _AFTER + r"(?:(?P<chapter>(?:CHAPTER|PART|SCHEDULE)\s+[IVXLC0-9]+[A-Z]?\b"
    r"(?:[ \t]*\n?[ \t]*[A-Z][A-Z,'’&\-]+(?=\s))*)"
    r"|(?P<section>\d{1,3}[A-Z]?)\.\s+(?=[A-Z(\"“']))"
)
# Clause markers inside a section, preferred places to cut a long section.
CLAUSE = re.compile(r"(?<=[\s;:—–])\((?:\d{1,2}|[a-z]{1,2}|[ivxl]{1,5})\)\s")
CLAUSE_START = re.compile(r"\((?:\d{1,2}|[a-z]{1,2}|[ivxl]{1,5})\)\s")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[\"'(“]?[A-Z0-9])")


class Chunk(Contract):
    body: str = Field(min_length=1, max_length=MAX_BODY_CHARACTERS)
    locator: dict[str, Any]


def context_prefix(locator: dict[str, Any]) -> str:
    parts = [str(h) for h in locator.get("headings") or []]
    if locator.get("section"):
        parts.append(f"Section {locator['section']}")
    return " > ".join(parts)


def embedding_text(chunk: Chunk) -> str:
    """Passage text plus its heading path and section, so a short passage keeps its context."""
    prefix = context_prefix(chunk.locator)
    headings = chunk.locator.get("headings") or []
    if not prefix or (not chunk.locator.get("section") and chunk.body.startswith(headings[-1])):
        return chunk.body
    return prefix + "\n" + chunk.body


def new_text(body: str, locator: dict[str, Any]) -> str:
    """The passage without the sentence it repeats from the previous passage."""
    return body[int(locator.get("overlap") or 0) :]


@dataclass
class _Builder:
    chunks: list[Chunk] = field(default_factory=list)
    stack: list[tuple[int, str]] = field(default_factory=list)
    section: str | None = None
    texts: list[str] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    chunk_section: str | None = None
    size: int = 0
    carry: str = ""  # sentence to repeat at the start of the next passage

    def emit(
        self, body: str, blocks: list[Block], headings: list[str], section: str | None
    ) -> None:
        overlap = 0
        if self.carry and len(self.carry) + 1 + len(body) <= MAX_BODY_CHARACTERS:
            body = self.carry + " " + body
            overlap = len(self.carry) + 1
        self.carry = ""
        self.chunks.append(_chunk(body, blocks, headings, section, overlap))
        if len(self.chunks) > MAX_CHUNKS:
            raise ExtractionFailure("DOCUMENT_LIMIT")

    def flush(self, *, for_size: bool = False) -> None:
        if self.texts:
            body = "\n\n".join(self.texts)
            self.emit(body, self.blocks, self.headings, self.chunk_section)
            if for_size:
                self.carry = _last_sentence(body)
        self.texts, self.blocks, self.size = [], [], 0

    def context(self, *, opening_heading: bool = False) -> list[str]:
        stack = self.stack[:-1] if opening_heading else self.stack
        return [text for _, text in stack]

    def heading(self, level: int, text: str, block: Block) -> None:
        if self.texts and (self.size >= MIN_CHARACTERS or level <= 2):
            self.flush()
        self.carry = ""
        while self.stack and self.stack[-1][0] >= level:
            self.stack.pop()
        self.stack.append((level, text[:MAX_HEADING_CHARACTERS]))
        self.section = None
        self.add(text, block, opening_heading=True)

    def section_start(self, number: str) -> None:
        if self.texts and self.size >= MIN_CHARACTERS:
            self.flush()
        self.carry = ""
        self.section = number
        if self.chunk_section is None or not self.texts:
            # A passage that so far holds only a heading belongs to this section.
            self.chunk_section = number

    def add(self, text: str, block: Block, *, opening_heading: bool = False) -> None:
        if len(text) > MAX_CHARACTERS:
            self.flush(for_size=bool(self.texts))
            pieces = _split(text)
            for number, piece in enumerate(pieces):
                self.emit(piece, [block], self.context(), self.section)
                # A cut at a clause start is structural; only size cuts repeat a sentence.
                following = pieces[number + 1] if number < len(pieces) - 1 else None
                if following is not None and not CLAUSE_START.match(following):
                    self.carry = _last_sentence(piece)
            return
        if self.texts and self.size >= MIN_CHARACTERS and CLAUSE_START.match(text):
            self.flush()  # a new clause is a natural place to start a passage
        elif self.texts and self.size + 2 + len(text) > MAX_CHARACTERS:
            self.flush(for_size=True)
        if not self.texts:
            self.headings = self.context(opening_heading=opening_heading)
            self.chunk_section = self.section
        self.texts.append(text)
        self.blocks.append(block)
        self.size += len(text) + (2 if self.size else 0)
        if self.size >= TARGET_CHARACTERS:
            self.flush(for_size=True)


def chunk_document(document: ExtractedDocument) -> tuple[Chunk, ...]:
    builder = _Builder()
    previous: Block | None = None
    for block in document.blocks:
        if previous is not None and block.slide != previous.slide:
            builder.flush()
            builder.carry = ""
            builder.stack, builder.section = [], None
        previous = block
        if block.heading:
            builder.heading(block.heading, block.text, block)
            continue
        for kind, value in _structure(block.text):
            if kind == "chapter":
                builder.heading(1, value, block)
            elif kind == "section":
                builder.section_start(value)
            else:
                builder.add(value, block)
    builder.flush()
    if not builder.chunks:
        raise ExtractionFailure("DOCUMENT_NO_TEXT")
    return tuple(builder.chunks)


def _structure(text: str) -> list[tuple[str, str]]:
    """Split one block's text at chapters and numbered sections, in order."""
    out: list[tuple[str, str]] = []
    position = 0
    for match in STRUCTURE.finditer(text):
        before = text[position : match.start()].strip()
        if before:
            out.append(("text", before))
        if match["chapter"]:
            out.append(("chapter", " ".join(match["chapter"].split())))
            position = match.end()
        else:
            out.append(("section", match["section"]))
            position = match.start()  # the number stays in the passage text
    rest = text[position:].strip()
    if rest:
        out.append(("text", rest))
    return out


def _chunk(
    body: str, blocks: list[Block], headings: list[str], section: str | None, overlap: int
) -> Chunk:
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
    if section:
        locator["section"] = section
    if overlap:
        locator["overlap"] = overlap
    return Chunk(body=body, locator=locator)


def _last_sentence(text: str) -> str:
    sentences = SENTENCE.split(text.strip())
    last = sentences[-1].strip() if len(sentences) > 1 else ""
    return last if 0 < len(last) <= MAX_OVERLAP_CHARACTERS else ""


def _pack(pieces: list[str], target: int) -> list[str]:
    out: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > target:
            out.append(current)
            current = piece
        else:
            current = (current + " " + piece).strip()
    if current:
        out.append(current)
    return out


def _cut(text: str, pattern: re.Pattern[str]) -> list[str]:
    starts = [0] + [m.start() for m in pattern.finditer(text)]
    return [text[a:b].strip() for a, b in zip(starts, starts[1:] + [len(text)], strict=False)]


def _split(text: str) -> list[str]:
    """Split an oversized paragraph at clauses, then sentences, then words."""
    pieces: list[str] = []
    for clause in _cut(text, CLAUSE):
        if len(clause) <= MAX_CHARACTERS:
            pieces.append(clause)
            continue
        for sentence in SENTENCE.split(clause):
            while len(sentence) > MAX_CHARACTERS:
                cut = sentence.rfind(" ", 0, TARGET_CHARACTERS)
                cut = cut if cut > MIN_CHARACTERS else TARGET_CHARACTERS
                pieces.append(sentence[:cut].strip())
                sentence = sentence[cut:].strip()
            pieces.append(sentence)
    return [p for p in _pack([p for p in pieces if p], TARGET_CHARACTERS) if p]
