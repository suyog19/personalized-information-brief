"""Synthetic PDF writing with the real library; no fixture parser or external files."""

import io

from pypdf import PdfWriter
from pypdf.actions import JavaScript
from pypdf.generic import (
    ByteStringObject,
    ContentStream,
    DictionaryObject,
    NameObject,
    NumberObject,
)

REPORT = (
    "Coastal observation study: measured concentration was 1.5 mg/L.",
    "Uncertainty was +/-0.2 mg/L; the sample contains twelve locations.",
    "These observational results do not establish a causal relationship.",
)


def pdf_bytes(pages=None, *, encrypted=False, metadata=None, action=False):
    writer = PdfWriter()
    pages = pages if pages is not None else [REPORT, REPORT]
    font = writer._add_object(
        DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
                NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
            }
        )
    )
    for lines in pages:
        page = writer.add_blank_page(width=612, height=792)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = ContentStream(None, writer)
        operations = []
        for i, item in enumerate(lines):
            text, x, y = item if isinstance(item, tuple) else (item, 50, 742 - i * 8)
            operations.extend(
                [
                    ([], b"BT"),
                    ([NameObject("/F1"), NumberObject(7)], b"Tf"),
                    (
                        [
                            NumberObject(1),
                            NumberObject(0),
                            NumberObject(0),
                            NumberObject(1),
                            NumberObject(x),
                            NumberObject(y),
                        ],
                        b"Tm",
                    ),
                    ([ByteStringObject(text.encode("cp1252"))], b"Tj"),
                    ([], b"ET"),
                ]
            )
        stream.operations = operations
        page[NameObject("/Contents")] = writer._add_object(stream)
    if metadata:
        writer.add_metadata(metadata)
    if action:
        writer.add_open_action(JavaScript("throw new Error('Never execute document actions');"))
        writer.add_attachment("never-open.txt", b"Never read embedded document content")
    if encrypted:
        writer.encrypt("synthetic-password")
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()
