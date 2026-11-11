"""Trusted standalone Linux parser runner. No PIB/vendor types cross its JSON pipe.

Resource containment, not an OS security sandbox. This entrypoint never executes
document actions, reads attachments/metadata or follows document/external links.
"""

import hashlib
import io
import json
import logging
import math
import sys
import warnings
from typing import Any

MAX_DOCUMENT_BYTES = 1_000_000
MAX_PAGES = 200
MAX_STREAM_BYTES = 2_000_000
MAX_PAGE_CHARACTERS = 50_000
MEMORY_BYTES = 256 * 1024 * 1024
CPU_SECONDS = 3
WALL_SECONDS = 5
MAX_OUTPUT_BYTES = 60_000


class RejectedPdf(Exception):
    pass


def extract_page(body: bytes, page_number: int, offset: int, maximum: int) -> dict[str, Any]:
    # All imports and potentially expanding work occur after limits in main().
    import pypdf
    from pypdf import PdfReader
    from pypdf.errors import LimitReachedError

    if pypdf.__version__ != "6.21.4":
        raise RejectedPdf("PDF_PARSER_UNAVAILABLE")
    if len(body) > MAX_DOCUMENT_BYTES:
        raise RejectedPdf("PDF_LIMIT")
    if not body.startswith(b"%PDF-"):
        raise RejectedPdf("PDF_UNREADABLE")
    original = pypdf.get_configuration()
    pypdf.overwrite_configuration(
        maximum_declared_stream_length=MAX_STREAM_BYTES,
        array_based_stream_maximum_output_length=MAX_STREAM_BYTES,
        jbig2_maximum_output_length=MAX_STREAM_BYTES,
        lzw_maximum_output_length=MAX_STREAM_BYTES,
        run_length_maximum_output_length=MAX_STREAM_BYTES,
        zlib_maximum_output_length=MAX_STREAM_BYTES,
        image_maximum_buffer_size=MAX_STREAM_BYTES,
        flate_maximum_row_length=MAX_STREAM_BYTES,
        stream_decoding_work_maximum_length=2 * MAX_STREAM_BYTES,
        stream_parsing_work_maximum_count=50_000,
        stream_filters_maximum_length=4,
        page_tree_maximum_entries=1000,
        page_tree_maximum_depth=32,
        page_tree_maximum_page_entries=20_000,
        dictionary_maximum_element_count=10_000,
        array_maximum_element_count=10_000,
        jbig2dec_binary=None,
    )
    try:
        reader = PdfReader(
            io.BytesIO(body),
            strict=True,
            root_object_recovery_limit=0,
            xref_stream_maximum_entries=100_000,
        )
        if reader.is_encrypted:
            raise RejectedPdf("PDF_ENCRYPTED")
        count = len(reader.pages)
        if not 1 <= count <= MAX_PAGES:
            raise RejectedPdf("PDF_LIMIT")
        if not 1 <= page_number <= count:
            raise RejectedPdf("PDF_PAGE_UNAVAILABLE")
        page = reader.pages[page_number - 1]
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        if page.rotation or not all(math.isfinite(n) and 0 < n <= 20_000 for n in (width, height)):
            raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
        resources = page.get("/Resources")
        resources = resources.get_object() if resources is not None else {}
        objects = resources.get("/XObject")
        for value in (objects.get_object() if objects is not None else {}).values():
            if value.get_object().get("/Subtype") == "/Form":
                raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
        stream = page.get_contents()
        if stream is None:
            raise RejectedPdf("PDF_NO_TEXT")
        if len(stream.get_data()) > MAX_STREAM_BYTES:
            raise RejectedPdf("PDF_LIMIT")
        positions: list[tuple[float, float, float]] = []
        operators = 0

        def operand(*_: Any) -> None:
            nonlocal operators
            operators += 1
            if operators > 50_000:
                raise RejectedPdf("PDF_LIMIT")

        def visitor(text: str, cm: Any, tm: Any, font: Any, size: float) -> None:
            if not text.strip():
                return
            if len(positions) >= 10_000:
                raise RejectedPdf("PDF_LIMIT")
            if font is None or font.get("/Subtype") == "/Type3":
                raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
            if (
                not all(math.isfinite(float(n)) for n in (*cm, *tm, size))
                or abs(cm[1]) > 0.001
                or abs(cm[2]) > 0.001
                or abs(tm[1]) > 0.001
                or abs(tm[2]) > 0.001
                or cm[0] <= 0
                or cm[3] <= 0
                or size <= 0
            ):
                raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
            x = float(tm[4] * cm[0] + tm[5] * cm[2] + cm[4])
            y = float(tm[4] * cm[1] + tm[5] * cm[3] + cm[5])
            size = float(size * cm[0])
            if not -72 <= x <= width + 72 or not -72 <= y <= height + 72:
                raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
            if positions:
                previous_x, previous_y, previous_size = positions[-1]
                if y > previous_y + 0.5 * max(size, previous_size) or (
                    abs(y - previous_y) <= 0.3 * max(size, previous_size)
                    and abs(x - previous_x) > 2 * max(size, previous_size)
                ):
                    raise RejectedPdf("PDF_LAYOUT_UNSUPPORTED")
            positions.append((x, y, size))

        text = page.extract_text(visitor_text=visitor, visitor_operand_before=operand)
        if len(text) > MAX_PAGE_CHARACTERS:
            raise RejectedPdf("PDF_LIMIT")
        if (
            len(text.strip()) < 40
            or sum(c.isalpha() for c in text) < 20
            or "\ufffd" in text
            or any(ord(c) < 32 and c not in "\n\r\t" for c in text)
        ):
            raise RejectedPdf("PDF_NO_TEXT")
        excerpt = text[offset : offset + maximum]
        if not excerpt.strip():
            raise RejectedPdf("PDF_PAGE_UNAVAILABLE")
        return {
            "text": excerpt,
            "page_number": page_number,
            "page_count": count,
            "page_characters": len(text),
            "text_offset": offset,
            "page_text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        }
    except LimitReachedError:
        raise RejectedPdf("PDF_LIMIT") from None
    finally:
        pypdf.overwrite_configuration(original)


def main() -> None:
    # Set limits in this single-threaded child, never via preexec_fn in the app.
    import resource

    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("error")
    try:
        page, offset, maximum = (int(value) for value in sys.argv[1:])
        if not (
            1 <= page <= MAX_PAGES
            and 0 <= offset <= MAX_PAGE_CHARACTERS
            and 100 <= maximum <= 12_000
        ):
            raise RejectedPdf("PDF_PAGE_UNAVAILABLE")
        result = extract_page(sys.stdin.buffer.read(MAX_DOCUMENT_BYTES + 1), page, offset, maximum)
    except RejectedPdf as error:
        result = {"failure": str(error)}
    except MemoryError:
        result = {"failure": "PDF_LIMIT"}
    except ImportError:
        result = {"failure": "PDF_PARSER_UNAVAILABLE"}
    except Exception:
        result = {"failure": "PDF_UNREADABLE"}
    encoded = json.dumps(result, ensure_ascii=False).encode()
    if len(encoded) > MAX_OUTPUT_BYTES:
        encoded = b'{"failure":"PDF_LIMIT"}'
    sys.stdout.buffer.write(encoded)


if __name__ == "__main__":
    main()
