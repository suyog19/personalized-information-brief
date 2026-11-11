"""Bounded local parser execution, within a single inspection action."""

import asyncio
import hashlib
import json
import os
import re
import sys
import threading
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from pib.adapters.research_tools.pdf_worker import (
    MAX_DOCUMENT_BYTES,
    MAX_OUTPUT_BYTES,
    MAX_PAGE_CHARACTERS,
    MAX_PAGES,
    WALL_SECONDS,
)
from pib.core.pdf import PdfPageProvenance

PDF_FAILURES = {
    "PDF_ENCRYPTED",
    "PDF_NO_TEXT",
    "PDF_LAYOUT_UNSUPPORTED",
    "PDF_LIMIT",
    "PDF_UNREADABLE",
    "PDF_PAGE_UNAVAILABLE",
    "PDF_PARSER_UNAVAILABLE",
}
_SLOTS = threading.BoundedSemaphore(2)


class PdfFailure(Exception):
    pass


class ParsedPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=12_000)
    page_number: int
    page_count: int
    page_characters: int
    text_offset: int
    page_text_sha256: str


async def inspect_pdf(
    body: bytes, section: str | None, offset: int, maximum: int
) -> tuple[str, PdfPageProvenance]:
    if sys.platform != "linux":
        raise PdfFailure("PDF_PARSER_UNAVAILABLE")
    if len(body) > MAX_DOCUMENT_BYTES:
        raise PdfFailure("PDF_LIMIT")
    match = re.fullmatch(r"Page ([1-9][0-9]{0,2})", section) if section else None
    if section and match is None:
        raise PdfFailure("PDF_PAGE_UNAVAILABLE")
    page = int(match[1]) if match else 1
    if not (
        1 <= page <= MAX_PAGES and 0 <= offset <= MAX_PAGE_CHARACTERS and 100 <= maximum <= 12_000
    ):
        raise PdfFailure("PDF_PAGE_UNAVAILABLE")
    if not _SLOTS.acquire(blocking=False):
        raise PdfFailure("PDF_LIMIT")
    try:
        return await _run_pdf(body, page, offset, maximum)
    finally:
        _SLOTS.release()


async def _run_pdf(
    body: bytes, page: int, offset: int, maximum: int
) -> tuple[str, PdfPageProvenance]:
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-B",
            str(Path(__file__).with_name("pdf_worker.py")),
            str(page),
            str(offset),
            str(maximum),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={"LANG": "C.UTF-8", "PATH": os.defpath},
            close_fds=True,
            limit=MAX_OUTPUT_BYTES + 1,
        )
    except OSError:
        raise PdfFailure("PDF_PARSER_UNAVAILABLE") from None
    assert process.stdin is not None and process.stdout is not None
    try:
        async with asyncio.timeout(WALL_SECONDS):
            process.stdin.write(body)
            await process.stdin.drain()
            process.stdin.close()
            output = bytearray()
            while chunk := await process.stdout.read(min(8192, MAX_OUTPUT_BYTES + 1 - len(output))):
                output.extend(chunk)
                if len(output) > MAX_OUTPUT_BYTES:
                    raise PdfFailure("PDF_LIMIT")
            await process.wait()
            if process.returncode != 0:
                raise PdfFailure("PDF_UNREADABLE")
            result = json.loads(output)
            if isinstance(result, dict) and result.get("failure") in PDF_FAILURES:
                raise PdfFailure(result["failure"])
            parsed = ParsedPage.model_validate(result)
            if (
                parsed.page_number != page
                or parsed.text_offset != offset
                or len(parsed.text) > maximum
                or offset + len(parsed.text) > parsed.page_characters
            ):
                raise PdfFailure("PDF_UNREADABLE")
            provenance = PdfPageProvenance(
                document_sha256=hashlib.sha256(body).hexdigest(),
                **parsed.model_dump(exclude={"text"}),
            )
            return parsed.text, provenance
    except TimeoutError:
        raise PdfFailure("PDF_LIMIT") from None
    except (ValueError, BrokenPipeError, ConnectionResetError):
        raise PdfFailure("PDF_UNREADABLE") from None
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        process.stdin.close()
        # A killed writer may leave its bounded pipe/StreamReader buffer paused.
        # Drain/discard it before wait(), otherwise asyncio can wait forever for
        # pipe closure even though the OS child is dead. No further writer exists.
        while await process.stdout.read(8192):
            pass
        await process.wait()  # Reap on success, timeout and caller cancellation.
