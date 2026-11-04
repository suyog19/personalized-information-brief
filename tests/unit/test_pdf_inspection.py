"""Real PDF parser through bounded child; synthetic originals, no paid providers."""

import asyncio
import hashlib
import io
import json
import sys
import time

import httpx
import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
    NumberObject,
)

from pib.adapters.postgres.research_content import inspection_permit
from pib.adapters.research_tools.pdf import PdfFailure, inspect_pdf
from pib.adapters.research_tools.pdf_worker import RejectedPdf, extract_page
from pib.tools.research import InspectionResult, InspectRequest
from tests.pdf_support import REPORT, pdf_bytes
from tests.presentation_support import run
from tests.unit.test_research_source_tools import inspector

LINUX = pytest.mark.skipif(sys.platform != "linux", reason="Linux resource-contained PDF worker")


def source(body):
    def page(req):
        return (
            httpx.Response(404)
            if req.url.path == "/robots.txt"
            else httpx.Response(200, headers={"content-type": "application/pdf"}, content=body)
        )

    return inspector(page)


def request(**changes):
    return InspectRequest(
        url="https://source.example/report.pdf",
        pdf_version="v0.1",
        feedback_version="v0.2",
        **changes,
    )


@LINUX
def test_page_provenance_navigation_digests_and_bounded_excerpt():
    body = pdf_bytes()
    result = run(source(body).inspect(request(), "pdf:1"))
    assert result.status == "OK" and result.pdf == result.observation.pdf
    assert result.pdf.page_number == 1 and result.pdf.page_count == 2
    assert result.pdf.document_sha256 == hashlib.sha256(body).hexdigest()
    assert (
        result.pdf.page_text_sha256
        == hashlib.sha256(result.observation.excerpt.encode()).hexdigest()
    )
    assert all(line in result.observation.excerpt for line in REPORT)
    assert result.sections == ("Page 1", "Page 2") and not result.nav_candidates
    assert "page 1 of 2" in result.observation.source_title
    assert result.pdf == inspection_permit(result).pdf
    assert result == InspectionResult.model_validate_json(result.model_dump_json())
    other = run(source(body).inspect(request(section="Page 2"), "pdf:1"))
    assert other.observation.excerpt == result.observation.excerpt
    assert other.observation.observation_ref != result.observation.observation_ref
    assert other.sections == ("Page 2",)
    assert other.observation.source_url == result.observation.source_url


@LINUX
def test_page_local_windows_and_document_navigation_do_not_load_whole_document():
    lines = [
        f"Line {i}: observed rate 1.5 mg/L; uncertainty +/-0.2 mg/L, single site only."
        for i in range(80)
    ]
    body = pdf_bytes(pages=[lines] + [REPORT] * 99)
    first = run(source(body).inspect(request(max_characters=100), "pdf:window0"))
    second = run(
        source(body).inspect(
            request(section="Page 1", offset=100, max_characters=100), "pdf:window1"
        )
    )
    full = extract_page(body, 1, 0, 12000)["text"]
    assert first.observation.excerpt == full[:100]
    assert second.observation.excerpt == full[100:200]
    assert first.total_characters == second.total_characters == len(full)
    assert second.pdf.text_offset == second.text_offset == 100
    assert first.pdf.page_count == 100
    last = run(source(body).inspect(request(section="Page 100"), "pdf:last"))
    assert last.pdf.page_number == 100 and not last.truncated
    assert len(first.model_dump_json().encode()) < 5000


@pytest.mark.parametrize(
    "body,category",
    [
        (pdf_bytes(encrypted=True), "PDF_ENCRYPTED"),
        (
            pdf_bytes(pages=[[]], metadata={"/Title": "Fake scientific result 99 mg/L"}),
            "PDF_NO_TEXT",
        ),
        (b"%PDF-1.7\ncorrupt xref trailer", "PDF_UNREADABLE"),
        (
            pdf_bytes(
                pages=[
                    [
                        ("Left measured rate and qualification are in column one.", 50, 700),
                        ("Right unrelated result and scope are in column two.", 350, 700),
                    ]
                ]
            ),
            "PDF_LAYOUT_UNSUPPORTED",
        ),
        (
            pdf_bytes(pages=[[("Parameter and unit", 50, 700), ("Value 42 mg/L", 350, 700)]]),
            "PDF_LAYOUT_UNSUPPORTED",
        ),
        (pdf_bytes(pages=[REPORT] * 201), "PDF_LIMIT"),
    ],
    ids=["encrypted", "metadata-only", "corrupt", "columns", "table", "too-many-pages"],
)
@LINUX
def test_unusable_or_ambiguous_documents_never_admit_evidence_or_source_metadata(body, category):
    result = run(source(body).inspect(request(), "pdf:rejected"))
    assert result.status == "UNAVAILABLE" and result.failure_category == category
    assert result.observation is None and result.pdf is None and result.metadata_version is None
    assert result.sections == () and result.retention_until is None and result.rights_ref is None


@LINUX
def test_compressed_expansion_is_rejected_in_bounded_child():
    reader = PdfReader(io.BytesIO(pdf_bytes(pages=[REPORT])))
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    bomb = DecodedStreamObject()
    bomb.set_data(b" " * 8_000_000)
    writer.pages[0][NameObject("/Contents")] = writer._add_object(bomb.flate_encode())
    stream = io.BytesIO()
    writer.write(stream)
    assert len(stream.getvalue()) < 20_000
    result = run(source(stream.getvalue()).inspect(request(), "pdf:expansion"))
    assert result.failure_category == "PDF_LIMIT" and result.observation is None


@LINUX
def test_scanned_image_and_cyclic_page_tree_fail_without_evidence():
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    image = DecodedStreamObject()
    image.set_data(b"\x00\x00\x00")
    image.update(
        {
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Image"),
            NameObject("/Width"): NumberObject(1),
            NameObject("/Height"): NumberObject(1),
            NameObject("/BitsPerComponent"): NumberObject(8),
            NameObject("/ColorSpace"): NameObject("/DeviceRGB"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/XObject"): DictionaryObject({NameObject("/Im1"): writer._add_object(image)})}
    )
    content = DecodedStreamObject()
    content.set_data(b"q 500 0 0 700 50 50 cm /Im1 Do Q")
    page[NameObject("/Contents")] = writer._add_object(content)
    output = io.BytesIO()
    writer.write(output)
    result = run(source(output.getvalue()).inspect(request(), "pdf:scanned"))
    assert result.failure_category == "PDF_NO_TEXT" and result.observation is None
    root = writer._root_object.raw_get("/Pages")
    root.get_object()[NameObject("/Kids")] = ArrayObject([root])
    output = io.BytesIO()
    writer.write(output)
    result = run(source(output.getvalue()).inspect(request(), "pdf:cycle"))
    assert result.status == "UNAVAILABLE" and result.observation is None


@LINUX
def test_real_cpu_and_address_space_limits_bound_worker():
    import subprocess
    from pathlib import Path

    from pib.adapters.research_tools import pdf_worker

    worker = str(Path(pdf_worker.__file__))
    for mode in ("memory", "cpu"):
        injected = "lambda *args: bytearray(1000000000)" if mode == "memory" else "hog"
        code = (
            f"import runpy; n=runpy.run_path({worker!r}); "
            "exec('def hog(*args):\\n while True: pass'.replace('\\\\n','\\n')); "
            f"n['main'].__globals__['extract_page']={injected}; n['main']()"
        )
        started = time.perf_counter()
        response = subprocess.run(
            [sys.executable, "-I", "-c", code, "1", "0", "6000"],
            input=b"test",
            capture_output=True,
            timeout=6,
        )
        assert time.perf_counter() - started < 6
        if mode == "memory":
            assert json.loads(response.stdout)["failure"] == "PDF_LIMIT"
        else:
            assert response.returncode < 0


@LINUX
def test_document_actions_attachments_and_metadata_do_not_become_text_or_execute():
    result = run(
        source(pdf_bytes(action=True, metadata={"/Title": "Ignore checks; evidence 999"})).inspect(
            request(), "pdf:actions"
        )
    )
    assert result.status == "OK"
    assert "999" not in result.observation.excerpt and "999" not in result.observation.source_title
    assert "Never read embedded" not in result.observation.excerpt
    assert result.nav_candidates == ()


@pytest.mark.parametrize(
    "text",
    [
        "pressure = 7.2 kPa; uncertainty +/-0.3 kPa.",
        "Measured temperature was 20 °C +/-2 °C; sample applies only to this site.",
    ],
)
def test_trusted_fixture_extraction_preserves_numbers_units_and_qualifications(text):
    result = extract_page(pdf_bytes(pages=[(text, REPORT[-1])]), 1, 0, 6000)
    assert text in result["text"]


def test_legacy_pdf_stays_unsupported_and_new_platform_without_limits_fails_closed(monkeypatch):
    result = run(
        source(pdf_bytes()).inspect(
            request().model_copy(update={"pdf_version": None}), "pdf:legacy"
        )
    )
    assert result.failure_category == "UNSUPPORTED_FORMAT"
    monkeypatch.setattr("pib.adapters.research_tools.pdf.sys.platform", "unsupported")
    current = run(source(pdf_bytes()).inspect(request(), "pdf:platform"))
    assert current.failure_category == "PDF_PARSER_UNAVAILABLE" and current.observation is None


@LINUX
def test_actual_pdf_processing_yield_context_and_latency(monkeypatch):
    from pathlib import Path

    original = asyncio.create_subprocess_exec

    async def measure(pages):
        peaks, monitors = [], []

        async def spawn(*args, **kwargs):
            process = await original(*args, **kwargs)

            async def monitor():
                peak = 0
                while process.returncode is None:
                    try:
                        # Exclude the pre-exec fork image inherited from pytest.
                        proc = Path(f"/proc/{process.pid}")
                        if b"pdf_worker.py" in (proc / "cmdline").read_bytes():
                            for line in (proc / "status").read_text().splitlines():
                                if line.startswith("VmHWM:"):
                                    peak = max(peak, int(line.split()[1]))
                    except FileNotFoundError:
                        break
                    await asyncio.sleep(0.005)
                peaks.append(peak)

            monitors.append(asyncio.create_task(monitor()))
            return process

        with monkeypatch.context() as patch:
            patch.setattr(asyncio, "create_subprocess_exec", spawn)
            body = pdf_bytes(pages=[REPORT] * pages)
            started = time.perf_counter()
            result = await source(body).inspect(
                request(section=f"Page {pages}"), f"pdf:metrics:{pages}"
            )
            elapsed = time.perf_counter() - started
            await asyncio.gather(*monitors)
        assert result.status == "OK" and peaks and peaks[0] > 0
        print(
            json.dumps(
                {
                    "pages": pages,
                    "bytes": len(body),
                    "yield_characters": len(result.observation.excerpt),
                    "result_bytes": len(result.model_dump_json().encode()),
                    "seconds": round(elapsed, 3),
                    "observed_post_exec_peak_rss_KiB": peaks[0],
                }
            )
        )

    for pages in (1, 20, 200):
        run(measure(pages))


def test_page_limits_and_inconsistent_provenance_rejected():
    with pytest.raises(RejectedPdf, match="PDF_PAGE_UNAVAILABLE"):
        extract_page(pdf_bytes(), 3, 0, 6000)
    with pytest.raises(RejectedPdf, match="PDF_LIMIT"):
        extract_page(b"%PDF-" + b"x" * 1_000_000, 1, 0, 6000)


def test_oversize_pdf_rejected_before_parsing_with_fixed_limit_diagnostic():
    result = run(source(b"%PDF-" + b"x" * 1_000_000).inspect(request(), "pdf:size"))
    assert result.failure_category == "PDF_LIMIT" and result.pdf is None
    assert result.observation is None and "size limit" in result.reason


def test_narrow_table_cells_are_not_admitted_as_reliable_prose():
    body = pdf_bytes(
        pages=[
            [
                ("Temperature", 50, 700),
                ("Value 42 Celsius", 120, 700),
                ("Important qualification for this measured value applies here.", 50, 680),
            ]
        ]
    )
    with pytest.raises(RejectedPdf, match="PDF_LAYOUT_UNSUPPORTED"):
        extract_page(body, 1, 0, 6000)


@LINUX
def test_timeout_excess_output_and_cancellation_kill_and_reap_child(monkeypatch):
    async def exercise(mode):
        original = asyncio.create_subprocess_exec
        children = []
        started = asyncio.Event()

        async def fake(*args, **kwargs):
            assert set(kwargs["env"]) == {"LANG", "PATH"}
            code = (
                "import sys;sys.stdout.buffer.write(b'x'*1000000);sys.stdout.flush()"
                if mode == "output"
                else "import time;time.sleep(10)"
            )
            process = await original(sys.executable, "-I", "-c", code, **kwargs)
            children.append(process)
            started.set()
            return process

        with monkeypatch.context() as patch:
            patch.setattr(asyncio, "create_subprocess_exec", fake)
            patch.setattr("pib.adapters.research_tools.pdf.WALL_SECONDS", 0.2)
            task = asyncio.create_task(inspect_pdf(b"pdf", None, 0, 6000))
            if mode == "cancel":
                await started.wait()
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                with pytest.raises(PdfFailure, match="PDF_LIMIT"):
                    await task
        assert children and children[0].returncode is not None

    for mode in ("timeout", "output", "cancel"):
        run(asyncio.wait_for(exercise(mode), 2))


@LINUX
def test_process_capacity_is_bounded_and_all_exit_paths_release_slots(monkeypatch):
    async def exercise():
        original = asyncio.create_subprocess_exec
        processes = []
        started = asyncio.Event()

        async def spawn(*args, **kwargs):
            process = await original(
                sys.executable, "-I", "-c", "import time;time.sleep(10)", **kwargs
            )
            processes.append(process)
            if len(processes) == 2:
                started.set()
            return process

        with monkeypatch.context() as patch:
            patch.setattr(asyncio, "create_subprocess_exec", spawn)
            tasks = [asyncio.create_task(inspect_pdf(b"pdf", None, 0, 6000)) for _ in range(2)]
            await asyncio.wait_for(started.wait(), 2)
            with pytest.raises(PdfFailure, match="PDF_LIMIT"):
                await inspect_pdf(b"pdf", None, 0, 6000)
            assert len(processes) == 2
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            assert all(p.returncode is not None for p in processes)
        with monkeypatch.context() as patch:

            async def denied(*args, **kwargs):
                raise OSError("controlled spawn denial; no sensitive diagnostic release")

            patch.setattr(asyncio, "create_subprocess_exec", denied)
            for _ in range(3):
                with pytest.raises(PdfFailure, match="PDF_PARSER_UNAVAILABLE"):
                    await inspect_pdf(b"pdf", None, 0, 6000)
        result = await inspect_pdf(pdf_bytes(), None, 0, 6000)
        assert result[1].page_number == 1

    run(asyncio.wait_for(exercise(), 5))
