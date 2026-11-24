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

from tests.library_fixtures import make_docx, make_pptx

HERE = Path(__file__).resolve().parent
CORPUS = HERE / "corpus"
MANIFEST = CORPUS / "manifest.json"

LINE_CHARACTERS = 95
LINES_PER_PAGE = 52


def _wrap(text: str, width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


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


def make_pdf(paragraphs: list[tuple[int, str]], *, styled_headings: bool) -> bytes:
    """A text PDF with wrapped lines, blank lines between paragraphs and page breaks.

    With styled_headings, headings use a larger bold font, as in most manuals; without,
    every line uses the same font, as in gazettes and many scanned-then-OCRed files.
    """
    pages: list[list[tuple[str, str]]] = [[]]
    for level, text in paragraphs:
        font = "F2" if (level and styled_headings) else "F1"
        lines = _wrap(text, LINE_CHARACTERS if font == "F1" else 70)
        if len(pages[-1]) + len(lines) + 1 > LINES_PER_PAGE:
            pages.append([])
        for line in lines:
            pages[-1].append((font, line))
        pages[-1].append(("F1", ""))
    objects: list[bytes] = []
    kids = " ".join(f"{3 + i * 2} 0 R" for i in range(len(pages)))
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    regular = 3 + len(pages) * 2
    for index, page_lines in enumerate(pages):
        content_ref = 4 + index * 2
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {regular} 0 R /F2 {regular + 1} 0 R >> >> "
            f"/Contents {content_ref} 0 R >>".encode()
        )
        commands = ["BT", "14 TL", "56 740 Td"]
        for font, line in page_lines:
            size = 13 if font == "F2" else 10
            safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"/{font} {size} Tf ({safe}) Tj T*" if line else "T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1")
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref,
    )
    return bytes(out)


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
        return name + ".pdf", make_pdf(_paragraphs(source), styled_headings=False)
    if form == "pdf-styled":
        return name + ".pdf", make_pdf(_paragraphs(source), styled_headings=True)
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
