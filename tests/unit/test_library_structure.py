"""Structure-aware extraction, chunking and writer context on synthetic documents."""

import asyncio

from pib.library import extract_worker as w
from pib.library.answer import AnswerCheck, AnswerDraft, Passage, verify
from pib.library.chunking import chunk_document, embedding_text, new_text
from pib.library.context import opening_keys, opening_sentence, widen
from pib.library.extraction import ExtractedDocument
from tests.library_fixtures import make_text_pdf


def extract(body: bytes, media_type: str) -> ExtractedDocument:
    return ExtractedDocument.model_validate(w.extract(body, media_type))


FILLER = "The person concerned may ask for a summary of the processing at any time. "


def test_plain_law_text_splits_at_chapters_sections_and_clauses():
    law = (
        "CHAPTER II OBLIGATIONS OF CONTROLLER\n"
        "4. (1) A person may process personal information only for a lawful purpose. "
        + FILLER * 3
        + "\n5. Every request for consent shall be accompanied by a notice. "
        + FILLER * 3
        + "\n6. A Controller may process personal information for these uses: "
        + " ".join(f"({c}) for use {c}. {FILLER * 2}" for c in "abcdefg")
        + "(h) for the purposes of employment of the person concerned."
    )
    chunks = chunk_document(extract(law.encode(), w.TEXT))
    sections = [c.locator.get("section") for c in chunks]
    assert sections[:2] == ["4", "5"] and set(sections[2:]) == {"6"}
    assert chunks[0].body.startswith("CHAPTER II OBLIGATIONS OF CONTROLLER\n\n4. (1)")
    assert all(
        c.locator["headings"] == ["CHAPTER II OBLIGATIONS OF CONTROLLER"] for c in chunks[1:]
    )
    assert embedding_text(chunks[1]).startswith(
        "CHAPTER II OBLIGATIONS OF CONTROLLER > Section 5\n5. Every request"
    )
    # A long section is cut at clause starts, never inside a clause.
    assert all(c.body.startswith(("5.", "6.", "(")) for c in chunks[1:])
    assert any(c.body.startswith("(h)") or "(h) for the purposes" in c.body for c in chunks)


def test_numbers_inside_sentences_are_not_sections():
    text = (
        "Rated power is 1.1 kW. Maximum flow is 4.2 cubic metres per hour. "
        "The pump has 2. modes listed on page 2. of the guide. " + FILLER * 4
    )
    chunks = chunk_document(extract(text.encode(), w.TEXT))
    assert all("section" not in c.locator for c in chunks)


def test_size_cuts_repeat_one_sentence_and_record_it():
    text = " ".join(f"Sentence number {n} talks about renewal pricing." for n in range(80))
    chunks = chunk_document(extract(text.encode(), w.TEXT))
    assert len(chunks) > 2
    for before, after in zip(chunks, chunks[1:], strict=False):
        overlap = after.locator["overlap"]
        assert before.body.endswith(after.body[: overlap - 1])
    rebuilt = " ".join(new_text(c.body, c.locator) for c in chunks)
    assert " ".join(rebuilt.split()) == text


def test_pdf_headings_come_from_font_size_and_running_headers_are_removed():
    paragraphs = [(1, "Maintenance Schedule")] + [
        (0, f"Paragraph {n}. " + FILLER * 3) for n in range(40)
    ]
    paragraphs.insert(20, (1, "Troubleshooting"))
    body = make_text_pdf(paragraphs, styled_headings=True, running_header="ACME MANUAL PAGE #")
    document = extract(body, w.PDF)
    headings = [b.text for b in document.blocks if b.heading]
    assert headings == ["Maintenance Schedule", "Troubleshooting"]
    assert not any("ACME MANUAL" in b.text for b in document.blocks)
    assert len({b.page for b in document.blocks}) > 2
    # Paragraph breaks come from line spacing, so paragraphs stay separate blocks
    # (a paragraph that continues on the next page also starts a block there).
    assert all(b.text.count("Paragraph ") <= 1 for b in document.blocks)
    assert sum(b.text.count("Paragraph ") for b in document.blocks) == 40


def test_uniform_pdf_has_no_font_headings():
    body = make_text_pdf([(1, "Plain Title"), (0, FILLER * 3)], styled_headings=False)
    assert not any(b.heading for b in extract(body, w.PDF).blocks)


def hit(chunk_no, text, **locator):
    return {
        "document_id": "doc_" + "a" * 32,
        "title": "Law",
        "version": 1,
        "passage": chunk_no,
        "text": text,
        "locator": locator,
    }


def row(chunk_no, body, **locator):
    return {
        "document_id": "doc_" + "a" * 32,
        "version": 1,
        "chunk_no": chunk_no,
        "body": body,
        "locator": locator,
    }


def test_writer_context_adds_same_section_neighbours_within_budget():
    results = [hit(5, "(i) for the purposes of employment.", section="7")]
    neighbours = [
        row(4, "7. A Controller may process data for these uses:", section="7"),
        row(6, "8. A Controller shall be responsible.", section="8"),
    ]
    (passage,) = widen(results, neighbours, limit=8)
    assert [p.chunk_no for p in passage["parts"]] == [4, 5]
    assert passage["text"].startswith("7. A Controller may process")
    assert widen(results, neighbours, limit=8, budget=40)[0]["parts"][0].chunk_no == 5


def test_writer_context_never_repeats_a_result_or_a_neighbour():
    results = [hit(1, "One."), hit(3, "Three."), hit(2, "Two.")]
    neighbours = [row(0, "Zero."), row(2, "Two."), row(4, "Four.")]
    passages = widen(results, neighbours, limit=8)
    used = [p.chunk_no for passage in passages for p in passage["parts"]]
    assert sorted(used) == [0, 1, 2, 3, 4] and len(used) == len(set(used))


def test_overlap_is_not_shown_twice_in_widened_text():
    results = [hit(1, "Second sentence. Third sentence.", overlap=17)]
    neighbours = [row(0, "First sentence. Second sentence.")]
    (passage,) = widen(results, neighbours, limit=8)
    assert passage["text"] == "First sentence. Second sentence.\n\nThird sentence."


def test_a_citation_points_at_the_part_that_holds_the_quote():
    results = [hit(5, "(i) for the purposes of employment.", section="7", page_start=7)]
    neighbours = [row(4, "7. A Controller may process data for these uses:", section="7")]
    (context,) = widen(results, neighbours, limit=8)
    passage = Passage(
        1,
        context["document_id"],
        context["title"],
        context["version"],
        context["passage"],
        context["text"],
        context["locator"],
        context["parts"],
    )
    draft = AnswerDraft.model_validate(
        {
            "status": "ANSWERED",
            "sentences": [{"text": "Controllers may process data for uses.", "citations": [1]}],
        }
    )
    check = AnswerCheck.model_validate(
        {
            "verdicts": [
                {
                    "sentence": 1,
                    "verdict": "SUPPORTED",
                    "reason": "NONE",
                    "quotes": [{"passage": 1, "quote": "A Controller may process data"}],
                }
            ]
        }
    )
    (citation,) = asyncio.run(_verify(draft, check, [passage])).citations
    assert citation.passage.chunk_no == 4
    assert citation.passage.text.startswith("7. A Controller")


async def _verify(draft, check, passages):
    return verify(draft, check, passages)


def test_text_drawn_late_but_placed_at_the_top_is_read_first():
    # Body drawn first (y 700 down to 500), then a masthead drawn last at the top.
    body = [(f"Body line {n}", 10.0, False) for n in range(5)]
    masthead = [("GAZETTE MASTHEAD", 14.0, True), ("Ministry banner", 12.0, False)]
    lines, tops = w._reading_order(
        body + masthead, [700.0, 680.0, 660.0, 640.0, 620.0, 790.0, 770.0]
    )
    assert [text for text, _, _ in lines][:2] == ["GAZETTE MASTHEAD", "Ministry banner"]
    assert tops[:2] == [790.0, 770.0] and len(lines) == 7


def test_side_notes_and_second_columns_keep_their_drawing_order():
    lines = [(f"Line {n}", 10.0, False) for n in range(6)]
    # A side note (back up to 680) and a second column (back up to 700) overlap the
    # first run vertically, so nothing moves.
    tops: list[float | None] = [700.0, 680.0, 660.0, 680.0, 700.0, 660.0]
    assert w._reading_order(lines, tops) == (lines, tops)


def opening(for_passage, chunk_no, body, **locator):
    return {**row(chunk_no, body, **locator), "for_passage": for_passage}


def test_a_clause_from_the_middle_of_a_section_carries_the_section_lead_in():
    lead = "7. A Controller may process personal data for any of these uses, namely:—"
    results = [hit(12, "(i) for the purposes of employment.", section="7")]
    assert opening_keys(results, 8) == [("doc_" + "a" * 32, 1, "7", 12)]
    openings = [opening(12, 8, lead + " (a) for the stated purpose; " + FILLER, section="7")]
    neighbours = [row(11, "(h) for disaster relief.", section="7")]
    (passage,) = widen(results, neighbours, limit=8, openings=openings)
    assert [p.chunk_no for p in passage["parts"]] == [8, 11, 12]
    # Only the lead-in is added, and the left-out passages are marked.
    assert passage["text"] == "\n\n".join(
        [lead, "[…]", "(h) for disaster relief.", "(i) for the purposes of employment."]
    )


def test_no_lead_in_when_the_passage_or_a_neighbour_already_opens_the_section():
    lead = "7. A Controller may process personal data for these uses:"
    results = [hit(9, "(a) for the stated purpose.", section="7")]
    openings = [opening(9, 8, lead, section="7")]
    neighbours = [row(8, lead, section="7")]
    (passage,) = widen(results, neighbours, limit=8, openings=openings)
    assert [p.chunk_no for p in passage["parts"]] == [8, 9]
    assert passage["text"].count(lead) == 1
    assert opening_keys([hit(0, "1. Title.", section="1"), hit(3, "Prose.")], 8) == []


def test_section_lead_ins_keep_the_first_sub_section_and_stay_short():
    body = (
        "CHAPTER II DUTIES\n\n4. (1) A person may process personal data only lawfully,— "
        "(a) with consent"
    )
    assert opening_sentence(body, {"section": "4"}) == (
        "4. (1) A person may process personal data only lawfully,—"
    )
    long = "5. " + "Every notice shall be clear and plain " * 20 + ". Second sentence."
    text = opening_sentence(long, {"section": "5"})
    assert text.startswith("5. Every notice") and text.endswith(" …") and len(text) <= 402
    short = "6. Every notice shall be plain. " + "It is given in writing. " * 20
    assert opening_sentence(short, {"section": "6"}) == "6. Every notice shall be plain."


def test_a_citation_can_point_at_the_section_lead_in():
    lead = "7. A Controller may process personal data for these uses:"
    results = [hit(12, "(i) for the purposes of employment.", section="7")]
    (context,) = widen(results, [], limit=8, openings=[opening(12, 8, lead, section="7")])
    passage = Passage(
        1,
        context["document_id"],
        context["title"],
        context["version"],
        context["passage"],
        context["text"],
        context["locator"],
        context["parts"],
    )
    draft = AnswerDraft.model_validate(
        {
            "status": "ANSWERED",
            "sentences": [
                {"text": "A Controller may process data for employment.", "citations": [1]}
            ],
        }
    )
    check = AnswerCheck.model_validate(
        {
            "verdicts": [
                {
                    "sentence": 1,
                    "verdict": "SUPPORTED",
                    "reason": "NONE",
                    "quotes": [
                        {"passage": 1, "quote": "A Controller may process personal data"},
                        {"passage": 1, "quote": "for the purposes of employment"},
                    ],
                }
            ]
        }
    )
    citations = asyncio.run(_verify(draft, check, [passage])).citations
    assert [c.passage.chunk_no for c in citations] == [8, 12]
