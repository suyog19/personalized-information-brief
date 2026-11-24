"""Render the synthetic retrieval corpus into the real upload formats.

Sources are plain text so they are easy to review; each is rendered the way such a
document usually arrives: a statute as a uniformly typeset PDF (no visual headings,
like a gazette), a contract as Word, a deck as PowerPoint with speaker notes, a
manual as a PDF with bold headings, and notes as plain text. Rendering is
deterministic, so the corpus digest identifies exactly what was measured.
"""

import hashlib
import json
from pathlib import Path

from tests.library_fixtures import make_docx, make_pptx, make_text_pdf

HERE = Path(__file__).resolve().parent
CORPUS = HERE / "corpus"
MANIFEST = CORPUS / "manifest.json"


def _paragraphs(source: str) -> list[tuple[int, str]]:
    """(heading level or 0, text) for each blank-line separated paragraph."""
    out: list[tuple[int, str]] = []
    for block in source.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        level = len(block) - len(block.lstrip("#"))
        out.append((level, block.lstrip("#").strip() if level else " ".join(block.split())))
    return out


def _slides(source: str) -> list[tuple[str, list[str], str | None]]:
    slides: list[tuple[str, list[str], str | None]] = []
    for block in source.split("\n\n"):
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if not lines:
            continue
        title = lines[0].lstrip("#").strip()
        bullets = [line[2:] for line in lines[1:] if line.startswith("- ")]
        notes = next(
            (line[len("Notes:") :].strip() for line in lines if line.startswith("Notes:")), None
        )
        slides.append((title, bullets, notes))
    return slides


def render(entry: dict[str, str]) -> tuple[str, bytes]:
    source = (CORPUS / entry["source"]).read_text(encoding="utf-8")
    name, form = entry["name"], entry["format"]
    if form == "pdf-plain":
        return name + ".pdf", make_text_pdf(_paragraphs(source), styled_headings=False)
    if form == "pdf-styled":
        return name + ".pdf", make_text_pdf(_paragraphs(source), styled_headings=True)
    if form == "docx":
        styled = [
            (f"Heading{level}" if level else None, text) for level, text in _paragraphs(source)
        ]
        return name + ".docx", make_docx(styled)
    if form == "pptx":
        return name + ".pptx", make_pptx(_slides(source))
    if form in ("md", "txt"):
        return f"{name}.{form}", source.encode("utf-8")
    raise ValueError(f"unknown format {form}")


def corpus() -> tuple[list[dict[str, str]], str]:
    """Manifest entries and a digest over the manifest, sources and rendered bytes."""
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))["documents"]
    digest = hashlib.sha256()
    for entry in entries:
        filename, body = render(entry)
        digest.update(filename.encode() + b"\0" + hashlib.sha256(body).digest())
    return entries, digest.hexdigest()
