"""The retrieval evaluation corpus is well formed and every case is answerable.

Runs offline: renders each synthetic document, extracts it with PIB's real extractor
and checks that each case's evidence occurs in the extracted text. No database,
embedding model or provider is involved.
"""

import asyncio
import json
import sys
from pathlib import Path

import pytest

EVAL = Path(__file__).resolve().parents[2] / "evals" / "library-retrieval"
sys.path.insert(0, str(EVAL))

from render import corpus, render  # noqa: E402

from pib.library.extract_worker import DOCX, MARKDOWN, PDF, PPTX, TEXT  # noqa: E402
from pib.library.extraction import extract_document  # noqa: E402

MEDIA = {".pdf": PDF, ".docx": DOCX, ".pptx": PPTX, ".md": MARKDOWN, ".txt": TEXT}


def normal(text: str) -> str:
    return " ".join(text.replace("’", "'").split()).lower()


def cases(partition: str) -> list[dict]:
    path = EVAL / "cases" / f"{partition}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


@pytest.fixture(scope="module")
def extracted() -> dict[str, str]:
    entries, _ = corpus()

    async def run() -> dict[str, str]:
        texts = {}
        for entry in entries:
            filename, body = render(entry)
            document = await extract_document(body, MEDIA[Path(filename).suffix])
            texts[entry["name"]] = normal(" ".join(block.text for block in document.blocks))
        return texts

    return asyncio.run(run())


def test_rendering_is_deterministic():
    assert corpus()[1] == corpus()[1]


@pytest.mark.parametrize("partition", ["development", "holdout"])
def test_every_case_evidence_is_in_its_extracted_document(partition, extracted):
    rows = cases(partition)
    assert len({r["id"] for r in rows}) == len(rows)
    for row in rows:
        if row["kind"] == "absent":
            assert row["document"] is None and row["evidence"] == []
            continue
        assert row["document"] in extracted, row["id"]
        assert any(normal(e) in extracted[row["document"]] for e in row["evidence"]), row["id"]


def test_partitions_do_not_share_questions():
    development = {normal(r["question"]) for r in cases("development")}
    assert not development & {normal(r["question"]) for r in cases("holdout")}
