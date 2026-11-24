"""Standalone Library text extractor, run as a resource-limited child process.

Resource containment, not an OS security sandbox. Reads one owner-uploaded document
from stdin and writes ordered text blocks as JSON. No PIB types cross the pipe and
nothing here imports PIB, so it can run with ``python -I``. It never executes document
actions, follows links, loads external entities or reads embedded media.
"""

import io
import json
import logging
import re
import sys
import warnings
import zipfile
from typing import Any
from xml.etree import ElementTree

EXTRACTOR_VERSION = "library-extract-v0.3"
MAX_DOCUMENT_BYTES = 25 * 1024 * 1024
MAX_UNZIPPED_BYTES = 200 * 1024 * 1024
MAX_XML_PART_BYTES = 64 * 1024 * 1024
MAX_PAGES = 1000
MAX_SLIDES = 1000
MAX_TEXT_CHARACTERS = 2_000_000
MAX_BLOCKS = 100_000
MEMORY_BYTES = 1024 * 1024 * 1024
CPU_SECONDS = 120
WALL_SECONDS = 180
MAX_OUTPUT_BYTES = 12 * 1024 * 1024

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
MARKDOWN = "text/markdown"
TEXT = "text/plain"
MEDIA_TYPES = (PDF, DOCX, PPTX, MARKDOWN, TEXT)
FAILURES = (
    "DOCUMENT_ENCRYPTED",
    "DOCUMENT_LIMIT",
    "DOCUMENT_NO_TEXT",
    "DOCUMENT_UNREADABLE",
    "PARSER_UNAVAILABLE",
)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class Rejected(Exception):
    pass


class Collector:
    """Ordered blocks with bounded total size. A block is heading or text."""

    def __init__(self) -> None:
        self.blocks: list[dict[str, Any]] = []
        self.characters = 0

    def add(self, text: str, *, level: int = 0, **locator: int) -> None:
        text = CONTROL.sub("", text).replace("\r\n", "\n").replace("\r", "\n").strip()
        if not text:
            return
        self.characters += len(text)
        if self.characters > MAX_TEXT_CHARACTERS or len(self.blocks) >= MAX_BLOCKS:
            raise Rejected("DOCUMENT_LIMIT")
        block: dict[str, Any] = {"text": text}
        if level:
            block["heading"] = level
        block.update(locator)
        self.blocks.append(block)


def extract(body: bytes, media_type: str) -> dict[str, Any]:
    if len(body) > MAX_DOCUMENT_BYTES:
        raise Rejected("DOCUMENT_LIMIT")
    collector = Collector()
    units = 0
    if media_type == PDF:
        units = _pdf(body, collector)
    elif media_type == DOCX:
        _docx(body, collector)
    elif media_type == PPTX:
        units = _pptx(body, collector)
    elif media_type in (MARKDOWN, TEXT):
        _plain(_decode(body), collector, markdown=media_type == MARKDOWN)
    else:
        raise Rejected("DOCUMENT_UNREADABLE")
    if (
        collector.characters < 20
        or sum(c.isalnum() for b in collector.blocks for c in b["text"]) < 10
    ):
        raise Rejected("DOCUMENT_NO_TEXT")
    return {"extractor": EXTRACTOR_VERSION, "units": units, "blocks": collector.blocks}


def _decode(body: bytes) -> str:
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Rejected("DOCUMENT_UNREADABLE") from None
    if "\x00" in text:
        raise Rejected("DOCUMENT_UNREADABLE")
    return text


def _plain(text: str, out: Collector, *, markdown: bool) -> None:
    paragraph: list[str] = []
    fence = False

    def flush() -> None:
        if paragraph:
            out.add("\n".join(paragraph))
            paragraph.clear()

    for line in text.splitlines():
        if markdown and line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            paragraph.append(line)
            continue
        heading = re.fullmatch(r" {0,3}(#{1,6})\s+(.*?)\s*#*\s*", line) if markdown else None
        if heading and not fence and heading[2]:
            flush()
            out.add(heading[2], level=len(heading[1]))
        elif not line.strip() and not fence:
            flush()
        else:
            paragraph.append(line.rstrip())
    flush()


def _archive(body: bytes) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
        infos = archive.infolist()
    except (zipfile.BadZipFile, ValueError, OSError):
        raise Rejected("DOCUMENT_UNREADABLE") from None
    if len(infos) > 10_000 or sum(i.file_size for i in infos) > MAX_UNZIPPED_BYTES:
        raise Rejected("DOCUMENT_LIMIT")
    if any(i.flag_bits & 0x1 for i in infos):
        raise Rejected("DOCUMENT_ENCRYPTED")
    return archive


def _xml(archive: zipfile.ZipFile, name: str) -> ElementTree.Element:
    try:
        info = archive.getinfo(name)
    except KeyError:
        raise Rejected("DOCUMENT_UNREADABLE") from None
    if info.file_size > MAX_XML_PART_BYTES:
        raise Rejected("DOCUMENT_LIMIT")
    with archive.open(info) as stream:
        data = stream.read(MAX_XML_PART_BYTES + 1)
    if len(data) > MAX_XML_PART_BYTES:
        raise Rejected("DOCUMENT_LIMIT")
    if b"<!DOCTYPE" in data[:4096] or b"<!ENTITY" in data:
        # OOXML never needs a DTD; refuse entity expansion outright.
        raise Rejected("DOCUMENT_UNREADABLE")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError:
        raise Rejected("DOCUMENT_UNREADABLE") from None


def _run_text(paragraph: ElementTree.Element, namespace: str) -> str:
    """Text of one paragraph; nested paragraphs (text boxes) are visited on their own."""
    parts: list[str] = []
    pending = list(reversed(list(paragraph)))
    while pending:
        node = pending.pop()
        if node.tag == namespace + "p":
            continue
        if node.tag == namespace + "t" and node.text:
            parts.append(node.text)
        elif node.tag == namespace + "tab":
            parts.append("\t")
        elif node.tag in (namespace + "br", namespace + "cr"):
            parts.append("\n")
        pending.extend(reversed(list(node)))
    return "".join(parts)


def _docx(body: bytes, out: Collector) -> None:
    archive = _archive(body)
    if "word/document.xml" not in archive.namelist():
        raise Rejected("DOCUMENT_UNREADABLE")
    root = _xml(archive, "word/document.xml")
    styles: dict[str, int] = {}
    if "word/styles.xml" in archive.namelist():
        for style in _xml(archive, "word/styles.xml").iter(W + "style"):
            style_id = style.get(W + "styleId") or ""
            name = style.find(W + "name")
            label = (name.get(W + "val") if name is not None else "") or style_id
            level = _heading_level(label)
            if level:
                styles[style_id] = level
    document = root.find(W + "body")
    if document is None:
        raise Rejected("DOCUMENT_UNREADABLE")
    for paragraph in document.iter(W + "p"):
        marker = paragraph.find(f"{W}pPr/{W}pStyle")
        marker_id = (marker.get(W + "val") if marker is not None else None) or ""
        level = styles.get(marker_id, 0) or _heading_level(marker_id)
        out.add(_run_text(paragraph, W), level=level)


def _heading_level(label: str) -> int:
    match = re.fullmatch(r"(?i)heading\s*([1-6])", label.strip())
    if match:
        return int(match[1])
    return 1 if label.strip().lower() == "title" else 0


def _pptx(body: bytes, out: Collector) -> int:
    archive = _archive(body)
    names = set(archive.namelist())
    if "ppt/presentation.xml" not in names:
        raise Rejected("DOCUMENT_UNREADABLE")
    order: list[str] = []
    if "ppt/_rels/presentation.xml.rels" in names:
        targets = {
            rel.get("Id"): rel.get("Target", "")
            for rel in _xml(archive, "ppt/_rels/presentation.xml.rels").iter(
                PKG_REL + "Relationship"
            )
        }
        listing = _xml(archive, "ppt/presentation.xml").find(f"{P}sldIdLst")
        for slide in listing if listing is not None else ():
            target = targets.get(slide.get(R + "id"), "")
            path = "ppt/" + target.lstrip("/").removeprefix("ppt/") if target else ""
            if path in names:
                order.append(path)
    if not order:
        order = sorted(
            (n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
            key=lambda n: int(re.findall(r"\d+", n)[-1]),
        )
    if len(order) > MAX_SLIDES:
        raise Rejected("DOCUMENT_LIMIT")
    for number, path in enumerate(order, start=1):
        root = _xml(archive, path)
        for shape in root.iter(P + "sp"):
            placeholder = shape.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
            title = placeholder is not None and placeholder.get("type") in ("title", "ctrTitle")
            for paragraph in shape.iter(A + "p"):
                out.add(_run_text(paragraph, A), level=1 if title else 0, slide=number)
        for table_cell in root.iter(A + "tc"):
            for paragraph in table_cell.iter(A + "p"):
                out.add(_run_text(paragraph, A), slide=number)
        notes = _notes_path(archive, path, names)
        if notes:
            for shape in _xml(archive, notes).iter(P + "sp"):
                placeholder = shape.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
                if placeholder is None or placeholder.get("type") != "body":
                    continue
                for paragraph in shape.iter(A + "p"):
                    out.add(_run_text(paragraph, A), slide=number, notes=1)
    return len(order)


def _notes_path(archive: zipfile.ZipFile, slide: str, names: set[str]) -> str | None:
    rels = slide.replace("ppt/slides/", "ppt/slides/_rels/") + ".rels"
    if rels not in names:
        return None
    for rel in _xml(archive, rels).iter(PKG_REL + "Relationship"):
        if rel.get("Type", "").endswith("/notesSlide"):
            target = rel.get("Target", "")
            path = "ppt/" + target.replace("../", "") if target.startswith("../") else target
            return path if path in names else None
    return None


def _pdf(body: bytes, out: Collector) -> int:
    import pypdf
    from pypdf import PdfReader
    from pypdf.errors import FileNotDecryptedError, LimitReachedError, PdfReadError

    if not body.startswith(b"%PDF-"):
        raise Rejected("DOCUMENT_UNREADABLE")
    stream_limit = 64 * 1024 * 1024
    pypdf.overwrite_configuration(
        maximum_declared_stream_length=stream_limit,
        array_based_stream_maximum_output_length=stream_limit,
        jbig2_maximum_output_length=stream_limit,
        lzw_maximum_output_length=stream_limit,
        run_length_maximum_output_length=stream_limit,
        zlib_maximum_output_length=stream_limit,
        image_maximum_buffer_size=stream_limit,
        jbig2dec_binary=None,
    )
    try:
        reader = PdfReader(io.BytesIO(body), strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            raise Rejected("DOCUMENT_ENCRYPTED")
        count = len(reader.pages)
        if count > MAX_PAGES:
            raise Rejected("DOCUMENT_LIMIT")
        _pdf_blocks([_pdf_lines(page) for page in reader.pages], out)
        return count
    except FileNotDecryptedError:
        raise Rejected("DOCUMENT_ENCRYPTED") from None
    except LimitReachedError:
        raise Rejected("DOCUMENT_LIMIT") from None
    except (PdfReadError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        raise Rejected("DOCUMENT_UNREADABLE") from None


BOLD = re.compile(r"(?i)bold|black|heavy|semibold|demibold")
# A style run is a heading when larger than body text (or bold body text), short,
# at most three lines, and not ending like a sentence or clause.
HEADING_SCALE = 1.15
SMALL_SCALE = 0.85
HEADING_MAX_CHARACTERS = 160
RUNNING_MIN_PAGES = 3
RUNNING_MAX_CHARACTERS = 80


def _pdf_lines(page: Any) -> list[tuple[str, float, bool]]:
    """(text, dominant font size, bold) per line, from pypdf's own text output.

    The visitor receives exactly the text extract_text returns, piece by piece, with
    its font, so line text is unchanged and only style is added. A vertical gap
    clearly wider than the page's usual line spacing becomes an empty line, which
    marks a paragraph break.
    """
    lines: list[tuple[str, float, bool]] = []
    tops: list[float | None] = []
    parts: list[str] = []
    styles: dict[tuple[float, bool], int] = {}
    top: list[float | None] = [None]

    def finish() -> None:
        text = "".join(parts)
        size, bold = max(styles, key=lambda k: styles[k]) if styles else (0.0, False)
        lines.append((text, size, bold))
        tops.append(top[0])
        parts.clear()
        styles.clear()
        top[0] = None

    def visit(text: str, cm: Any, tm: Any, font: Any, font_size: Any) -> None:
        try:
            scale = abs(float(tm[3]) * float(cm[3])) or 1.0
            size = round(float(font_size or 0) * scale * 2) / 2
            y = float(tm[5]) * float(cm[3]) + float(cm[5])
        except (TypeError, ValueError, IndexError):
            size, y = 0.0, None
        name = str(font.get("/BaseFont", "")) if hasattr(font, "get") else ""
        pieces = text.split("\n")
        for index, piece in enumerate(pieces):
            if index:
                finish()
            if piece:
                if top[0] is None and piece.strip():
                    top[0] = y
                parts.append(piece)
                weight = sum(not c.isspace() for c in piece)
                if weight:
                    key = (size, bool(BOLD.search(name)))
                    styles[key] = styles.get(key, 0) + weight

    page.extract_text(visitor_text=visit)
    if parts:
        finish()
    lines, tops = _reading_order(lines, tops)
    gaps = sorted(
        a - b
        for a, b in zip(tops, tops[1:], strict=False)
        if a is not None and b is not None and a - b > 0
    )
    if not gaps:
        return lines
    usual = gaps[len(gaps) // 2]
    spaced: list[tuple[str, float, bool]] = [lines[0]]
    for index in range(1, len(lines)):
        above, here = tops[index - 1], tops[index]
        if above is not None and here is not None and above - here > usual * 1.4:
            spaced.append(("", 0.0, False))
        spaced.append(lines[index])
    return spaced


def _reading_order(
    lines: list[tuple[str, float, bool]], tops: list[float | None]
) -> tuple[list[tuple[str, float, bool]], list[float | None]]:
    """Put text a PDF draws late but places above everything else back at the top.

    PDFs store text in drawing order, not reading order. A masthead, banner or page
    header is often drawn after the body although it sits at the top of the page;
    read in drawing order it lands after the body and its lines become headings for
    the following pages. The page is split into runs where the text jumps back up
    the page; a run lying wholly above the page's first run moves before it, top
    first. Side notes and second columns overlap the first run vertically and keep
    their place, so ordinary layouts are unchanged.
    """
    runs: list[list[int]] = []
    for index, top in enumerate(tops):
        previous = tops[index - 1] if index else None
        if not runs or (top is not None and previous is not None and top > previous + 1):
            runs.append([index])
        else:
            runs[-1].append(index)
    if len(runs) < 2:
        return lines, tops

    def known(run: list[int]) -> list[float]:
        return [t for i in run if (t := tops[i]) is not None]

    first = known(runs[0])
    if not first:
        return lines, tops
    ceiling = max(first)
    above: list[list[int]] = []
    rest: list[list[int]] = [runs[0]]
    for run in runs[1:]:
        placed = known(run)
        (above if placed and min(placed) > ceiling + 1 else rest).append(run)
    if not above:
        return lines, tops
    above.sort(key=lambda run: -max(known(run)))
    order = [i for run in above + rest for i in run]
    return [lines[i] for i in order], [tops[i] for i in order]


def _running_key(text: str) -> str:
    return re.sub(r"\d+", "#", " ".join(text.split())).lower()


def _flush(paragraph: list[str], page: int, out: Collector) -> None:
    if paragraph:
        for part in re.split(r"\n\s*\n", "\n".join(paragraph)):
            out.add(part, page=page)
        paragraph.clear()


def _pdf_blocks(pages: list[list[tuple[str, float, bool]]], out: Collector) -> None:
    """Headings from font size and weight; running headers and footers removed."""
    weights: dict[float, int] = {}
    for lines in pages:
        for text, size, _ in lines:
            weights[size] = weights.get(size, 0) + len(text.strip())
    body = max(weights, key=lambda k: weights[k]) if weights else 0.0
    # A short line repeated at the same edge (top or bottom) of many pages is a
    # running header or footer. Page numbers are ignored when comparing.
    edges: dict[tuple[str, str], int] = {}
    for lines in pages:
        filled = [t for t, _, _ in lines if t.strip()]
        for key in {("top", _running_key(t)) for t in filled[:2]} | {
            ("bottom", _running_key(t)) for t in filled[-2:]
        }:
            edges[key] = edges.get(key, 0) + 1
    running = {
        k
        for k, n in edges.items()
        if n >= max(RUNNING_MIN_PAGES, len(pages) * 0.3) and len(k[1]) <= RUNNING_MAX_CHARACTERS
    }
    heading_sizes = sorted(
        {s for lines in pages for _, s, _ in lines if body and s >= body * HEADING_SCALE},
        reverse=True,
    )
    for number, lines in enumerate(pages, start=1):
        present = [line for line in lines if line[0].strip()]
        top = {id(x) for x in present[:2]}
        bottom = {id(x) for x in present[-2:]}
        runs: list[tuple[list[str], float, bool]] = []
        for line in lines:
            text, size, bold = line
            if not text.strip():
                runs.append(([], 0.0, False))  # paragraph break
                continue
            repeated = _running_key(text)
            if (id(line) in top and ("top", repeated) in running) or (
                id(line) in bottom and ("bottom", repeated) in running
            ):
                continue
            if runs and runs[-1][0] and runs[-1][1:] == (size, bold):
                runs[-1][0].append(text)
            else:
                runs.append(([text], size, bold))
        paragraph: list[str] = []
        for texts, size, bold in runs:
            if not texts:
                _flush(paragraph, number, out)
                continue
            joined = " ".join(" ".join(texts).split())
            larger = bool(body) and size >= body * HEADING_SCALE
            emphasised = bold and bool(body) and abs(size - body) < 0.5
            if (
                (larger or emphasised)
                and len(texts) <= 3
                and len(joined) <= HEADING_MAX_CHARACTERS
                and not re.search(r"[.,;:]$", joined)
                and any(c.isalpha() for c in joined)
            ):
                _flush(paragraph, number, out)
                level = heading_sizes.index(size) + 1 if larger else len(heading_sizes) + 1
                out.add(joined, level=min(level, 6), page=number)
            elif body and 0 < size <= body * SMALL_SCALE:
                # Margin notes and footnotes stay apart from the body text they sit beside.
                _flush(paragraph, number, out)
                out.add("\n".join(texts), page=number)
            else:
                paragraph.extend(texts)
        _flush(paragraph, number, out)


def main() -> None:
    import resource

    # Limits are set in this single-threaded child, never via preexec_fn in the app.
    if sys.platform == "linux":
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")
    try:
        media_type = sys.argv[1] if len(sys.argv) == 2 else ""
        if media_type not in MEDIA_TYPES:
            raise Rejected("DOCUMENT_UNREADABLE")
        result = extract(sys.stdin.buffer.read(MAX_DOCUMENT_BYTES + 1), media_type)
    except Rejected as error:
        result = {"failure": str(error)}
    except MemoryError:
        result = {"failure": "DOCUMENT_LIMIT"}
    except (ImportError, ModuleNotFoundError):
        result = {"failure": "PARSER_UNAVAILABLE"}
    except RecursionError:
        result = {"failure": "DOCUMENT_LIMIT"}
    except Exception:
        result = {"failure": "DOCUMENT_UNREADABLE"}
    encoded = json.dumps(result, ensure_ascii=False).encode()
    if len(encoded) > MAX_OUTPUT_BYTES:
        encoded = b'{"failure":"DOCUMENT_LIMIT"}'
    sys.stdout.buffer.write(encoded)


if __name__ == "__main__":
    main()
