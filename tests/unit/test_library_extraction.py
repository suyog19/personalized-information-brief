"""Library text extraction and chunking on synthetic documents; no model, no network."""

import asyncio
import io
import zipfile

import pytest

from pib.application.library import clean_filename, media_type
from pib.application.models import ProductError
from pib.library import extract_worker as w
from pib.library.chunking import MAX_BODY_CHARACTERS, chunk_document, embedding_text, new_text
from pib.library.extraction import ExtractionFailure, extract_document
from tests.library_fixtures import make_docx, make_pdf, make_pptx


def extract(body: bytes, kind: str):
    return asyncio.run(extract_document(body, kind))


def failure(body: bytes, kind: str) -> str:
    with pytest.raises(ExtractionFailure) as raised:
        extract(body, kind)
    return raised.value.code


def test_word_headings_become_passage_context():
    document = extract(
        make_docx(
            [
                ("Heading1", "Pricing strategy"),
                (None, "Customers churn when renewal price rises above ten percent."),
                ("Heading2", "Renewals"),
                (None, "Renewal emails go out thirty days before expiry."),
            ]
        ),
        w.DOCX,
    )
    assert [b.heading for b in document.blocks] == [1, None, 2, None]
    chunks = chunk_document(document)
    assert chunks[0].body.startswith("Pricing strategy")
    assert chunks[1].locator == {"headings": ["Pricing strategy"]}
    assert embedding_text(chunks[1]).startswith("Pricing strategy\nRenewals")


def test_powerpoint_follows_presentation_order_and_keeps_speaker_notes():
    document = extract(
        make_pptx(
            [
                ("Q3 review", ["Revenue grew 12 percent"], "Mention the regional launch"),
                ("Next steps", ["Hire two engineers"], None),
            ]
        ),
        w.PPTX,
    )
    assert document.units == 2
    chunks = chunk_document(document)
    # File names are reversed in the fixture; order comes from the presentation.
    assert [c.locator["slide"] for c in chunks] == [1, 2]
    assert chunks[0].body.startswith("Q3 review")
    assert "Mention the regional launch" in chunks[0].body
    assert "Hire two engineers" in chunks[1].body


def test_pdf_pages_are_cited_by_page_range():
    document = extract(
        make_pdf(
            [
                ["Board minutes for October.", "The board approved the new pricing model."],
                ["Second page discusses hiring plans for next year."],
            ]
        ),
        w.PDF,
    )
    assert document.units == 2
    assert {b.page for b in document.blocks} == {1, 2}
    (chunk,) = chunk_document(document)
    assert chunk.locator == {"page_start": 1, "page_end": 2}


def test_markdown_headings_fences_and_plain_paragraphs():
    text = "# Guide\n\nIntro line here.\n\n```\n# not a heading\n```\n\n## Part\n\nBody of part."
    document = extract(text.encode(), w.MARKDOWN)
    headings = [(b.heading, b.text) for b in document.blocks if b.heading]
    assert headings == [(1, "Guide"), (2, "Part")]
    assert any("# not a heading" in b.text for b in document.blocks)
    plain = extract(b"First paragraph of notes.\n\nSecond paragraph of notes.", w.TEXT)
    assert [b.text for b in plain.blocks] == [
        "First paragraph of notes.",
        "Second paragraph of notes.",
    ]


def test_long_paragraphs_split_within_the_model_input_size():
    sentence = "Renewal pricing affects churn in every customer segment we studied. "
    document = extract((sentence * 200).encode(), w.TEXT)
    chunks = chunk_document(document)
    assert len(chunks) > 5
    assert all(len(c.body) <= MAX_BODY_CHARACTERS for c in chunks)
    # Each passage after the first repeats one sentence; without it the text is exact.
    assert all(c.locator["overlap"] == len(sentence) for c in chunks[1:])
    rebuilt = "".join(new_text(c.body, c.locator).replace(" ", "") for c in chunks)
    assert rebuilt == (sentence * 200).replace(" ", "")


@pytest.mark.parametrize(
    "body,kind,code",
    [
        (b"%PDF-1.4 not really a pdf", w.PDF, "DOCUMENT_UNREADABLE"),
        (b"PK\x03\x04broken", w.DOCX, "DOCUMENT_UNREADABLE"),
        (b"\xff\xfe\x00\x00", w.TEXT, "DOCUMENT_UNREADABLE"),
        (b"   \n\n  ", w.TEXT, "DOCUMENT_NO_TEXT"),
        (b"%PDF-1.4", "application/x-unknown", "DOCUMENT_UNREADABLE"),
    ],
)
def test_unreadable_documents_fail_with_safe_codes(body, kind, code):
    assert failure(body, kind) == code


def test_entity_declarations_and_oversized_files_are_refused():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(
            "word/document.xml",
            '<!DOCTYPE x [<!ENTITY a "aaaa">]><w:document '
            'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>&a;</w:t></w:r></w:p></w:body></w:document>",
        )
    assert failure(archive.getvalue(), w.DOCX) == "DOCUMENT_UNREADABLE"
    assert failure(b"x" * (w.MAX_DOCUMENT_BYTES + 1), w.TEXT) == "DOCUMENT_LIMIT"


def test_type_is_decided_from_name_and_bytes_not_the_browser():
    assert media_type("notes.MD", b"# hi") == w.MARKDOWN
    assert media_type("deck.pptx", make_pptx([("t", ["b"], None)])) == w.PPTX
    for name, body in (
        ("report.pdf", b"not a pdf"),
        ("report.docx", make_pptx([("t", ["b"], None)])),
        ("photo.png", b"\x89PNG"),
        ("notes.txt", b"\x00\x01binary"),
        ("noextension", b"text"),
    ):
        with pytest.raises(ProductError, match="LIBRARY_UNSUPPORTED_TYPE"):
            media_type(name, body)
    assert clean_filename("C:\\Users\\x\\Q3 plan.docx") == "Q3 plan.docx"
    with pytest.raises(ProductError):
        clean_filename("..")
