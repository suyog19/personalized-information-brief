"""Run the Library extractor in a bounded child process and validate its output."""

import asyncio
import json
import os
import sys
import threading
from pathlib import Path

from pydantic import Field

from pib.core.types import Contract
from pib.library import extract_worker as worker

_SLOTS = threading.BoundedSemaphore(2)


class ExtractionFailure(Exception):
    """A stable safe code (never parser text) suitable for the owner and storage."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class Block(Contract):
    text: str = Field(min_length=1, max_length=worker.MAX_TEXT_CHARACTERS)
    heading: int | None = Field(default=None, ge=1, le=6, strict=True)
    page: int | None = Field(default=None, ge=1, le=worker.MAX_PAGES, strict=True)
    slide: int | None = Field(default=None, ge=1, le=worker.MAX_SLIDES, strict=True)
    notes: int | None = Field(default=None, ge=1, le=1, strict=True)


class ExtractedDocument(Contract):
    extractor: str = Field(pattern=r"^library-extract-v[0-9.]+$")
    units: int = Field(ge=0, le=max(worker.MAX_PAGES, worker.MAX_SLIDES), strict=True)
    blocks: tuple[Block, ...] = Field(min_length=1, max_length=worker.MAX_BLOCKS)


async def extract_document(body: bytes, media_type: str) -> ExtractedDocument:
    if media_type not in worker.MEDIA_TYPES:
        raise ExtractionFailure("DOCUMENT_UNREADABLE")
    if len(body) > worker.MAX_DOCUMENT_BYTES:
        raise ExtractionFailure("DOCUMENT_LIMIT")
    if not _SLOTS.acquire(blocking=False):
        raise ExtractionFailure("EXTRACTION_BUSY")
    try:
        return await _run(body, media_type)
    finally:
        _SLOTS.release()


async def _run(body: bytes, media_type: str) -> ExtractedDocument:
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-B",
            str(Path(worker.__file__)),
            media_type,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={"LANG": "C.UTF-8", "PATH": os.defpath},
            close_fds=True,
            limit=worker.MAX_OUTPUT_BYTES + 1,
        )
    except OSError:
        raise ExtractionFailure("PARSER_UNAVAILABLE") from None
    assert process.stdin is not None and process.stdout is not None
    try:
        async with asyncio.timeout(worker.WALL_SECONDS):
            process.stdin.write(body)
            await process.stdin.drain()
            process.stdin.close()
            output = bytearray()
            while chunk := await process.stdout.read(65536):
                output.extend(chunk)
                if len(output) > worker.MAX_OUTPUT_BYTES:
                    raise ExtractionFailure("DOCUMENT_LIMIT")
            await process.wait()
            if process.returncode != 0:
                # CPU or memory limit signals land here as well.
                raise ExtractionFailure(
                    "DOCUMENT_LIMIT" if (process.returncode or 0) < 0 else "DOCUMENT_UNREADABLE"
                )
            result = json.loads(output)
            if isinstance(result, dict) and "failure" in result:
                code = result["failure"]
                raise ExtractionFailure(code if code in worker.FAILURES else "DOCUMENT_UNREADABLE")
            return ExtractedDocument.model_validate(result)
    except TimeoutError:
        raise ExtractionFailure("DOCUMENT_LIMIT") from None
    except (ValueError, BrokenPipeError, ConnectionResetError):
        raise ExtractionFailure("DOCUMENT_UNREADABLE") from None
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        process.stdin.close()
        while await process.stdout.read(65536):
            pass
        await process.wait()
