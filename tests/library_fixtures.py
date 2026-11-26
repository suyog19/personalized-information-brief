"""Synthetic Library documents built from scratch; no third-party writers, no real data."""

import io
import zipfile
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def _zip(parts: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in parts.items():
            archive.writestr(name, body)
    return buffer.getvalue()


def make_docx(paragraphs: list[tuple[str | None, str]]) -> bytes:
    """paragraphs: (style id or None, text). Style ids like 'Heading1' mark headings."""

    def paragraph(style: str | None, text: str) -> str:
        properties = '<w:pPr><w:pStyle w:val="' + style + '"/></w:pPr>' if style else ""
        run = '<w:r><w:t xml:space="preserve">' + escape(text) + "</w:t></w:r>"
        return "<w:p>" + properties + run + "</w:p>"

    body = "".join(paragraph(style, text) for style, text in paragraphs)
    styles = (
        f'<w:styles xmlns:w="{W_NS}">'
        + "".join(
            f'<w:style w:styleId="Heading{n}"><w:name w:val="heading {n}"/></w:style>'
            for n in range(1, 4)
        )
        + "</w:styles>"
    )
    return _zip(
        {
            "[Content_Types].xml": "<Types/>",
            "word/document.xml": (
                f'<w:document xmlns:w="{W_NS}"><w:body>{body}</w:body></w:document>'
            ),
            "word/styles.xml": styles,
        }
    )


def make_pptx(slides: list[tuple[str, list[str], str | None]]) -> bytes:
    """slides: (title, body paragraphs, speaker notes or None), stored out of file order."""
    parts = {"[Content_Types].xml": "<Types/>"}
    ids, rels = [], []
    for index, (title, lines, notes) in enumerate(slides, start=1):
        number = len(slides) - index + 1  # file names reversed to prove ordering by rels
        ids.append(f'<p:sldId id="{255 + index}" r:id="rId{index}"/>')
        rels.append(
            f'<Relationship Id="rId{index}" Target="slides/slide{number}.xml" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
        )
        paragraphs = "".join(f"<a:p><a:r><a:t>{escape(t)}</a:t></a:r></a:p>" for t in lines)
        parts[f"ppt/slides/slide{number}.xml"] = (
            f'<p:sld xmlns:p="{P_NS}" xmlns:a="{A_NS}"><p:cSld><p:spTree>'
            f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            f"<p:txBody><a:p><a:r><a:t>{escape(title)}</a:t></a:r></a:p></p:txBody></p:sp>"
            f"<p:sp><p:nvSpPr><p:nvPr/></p:nvSpPr><p:txBody>{paragraphs}</p:txBody></p:sp>"
            f"</p:spTree></p:cSld></p:sld>"
        )
        if notes:
            parts[f"ppt/slides/_rels/slide{number}.xml.rels"] = (
                f'<Relationships xmlns="{PKG}"><Relationship Id="rId9" '
                f'Target="../notesSlides/notesSlide{number}.xml" '
                f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"/>'
                f"</Relationships>"
            )
            parts[f"ppt/notesSlides/notesSlide{number}.xml"] = (
                f'<p:notes xmlns:p="{P_NS}" xmlns:a="{A_NS}"><p:cSld><p:spTree>'
                f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
                f"<p:txBody><a:p><a:r><a:t>{escape(notes)}</a:t></a:r></a:p></p:txBody></p:sp>"
                f"</p:spTree></p:cSld></p:notes>"
            )
    parts["ppt/presentation.xml"] = (
        f'<p:presentation xmlns:p="{P_NS}" xmlns:r="{R_NS}"><p:sldIdLst>{"".join(ids)}'
        f"</p:sldIdLst></p:presentation>"
    )
    parts["ppt/_rels/presentation.xml.rels"] = (
        f'<Relationships xmlns="{PKG}">{"".join(rels)}</Relationships>'
    )
    return _zip(parts)


def make_pdf(pages: list[list[str]]) -> bytes:
    """A minimal text PDF: one Helvetica line per entry, one page per list."""
    objects: list[bytes] = []
    kids = " ".join(f"{3 + i * 2} 0 R" for i in range(len(pages)))
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    font_ref = 3 + len(pages) * 2
    for index, lines in enumerate(pages):
        content_ref = 4 + index * 2
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_ref} 0 R >> >> "
            f"/Contents {content_ref} 0 R >>".encode()
        )
        commands = ["BT", "/F1 11 Tf", "14 TL", "72 720 Td"]
        for line in lines:
            safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"({safe}) Tj T*" if line else "T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1")
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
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


LINE_CHARACTERS = 95
LINES_PER_PAGE = 52


def _wrap(text: str, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


def make_text_pdf(
    paragraphs: list[tuple[int, str]],
    *,
    styled_headings: bool,
    running_header: str | None = None,
) -> bytes:
    """A text PDF with wrapped lines, blank lines between paragraphs and page breaks.

    With styled_headings, headings use a larger bold font, as in most manuals; without,
    every line uses the same font, as in gazettes and many scanned-then-OCRed files.
    A running header (with # for the page number) repeats at the top of every page.
    """

    def new_page() -> list[tuple[str, str]]:
        return (
            [("F1", running_header.replace("#", str(len(pages) + 1))), ("F1", "")]
            if running_header
            else []
        )

    pages: list[list[tuple[str, str]]] = []
    pages.append(new_page())
    for level, text in paragraphs:
        font = "F2" if (level and styled_headings) else "F1"
        lines = _wrap(text, LINE_CHARACTERS if font == "F1" else 70)
        if len(pages[-1]) + len(lines) + 1 > LINES_PER_PAGE:
            pages.append(new_page())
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
