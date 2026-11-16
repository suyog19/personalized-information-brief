"""Reproduce the staged author-text extract offline; no library activation or grants."""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from scripts.snapshot_t0_content import ArticleText  # noqa: E402

STAGE = Path(__file__).resolve().parent
TITLE = "SWE-rebench V2: Language-Agnostic SWE Task Collection at Scale"
AUTHORS = "Ibragim Badertdinov, Maksim Nekrashevich, Anton Shevtsov, Alexander Golubev"
URL = "https://arxiv.org/abs/2602.23866v2"


class RowText(ArticleText):
    """Keep paragraph whitespace inside cells, and explicit cell/row boundaries."""

    def __init__(self) -> None:
        super().__init__()
        self.cell_depth = 0
        self.table_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.table_depth += 1
        if tag in {"td", "th"}:
            self.cell_depth += 1
        if self.cell_depth and tag in {"p", "div", "br"}:
            if not self.skip:
                self.parts.append(" ")
            return
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.cell_depth and tag in {"p", "div"}:
            if not self.skip:
                self.parts.append(" ")
            return
        super().handle_endtag(tag)
        if tag in {"td", "th"}:
            self.cell_depth -= 1
        if tag == "table":
            self.table_depth -= 1

    def handle_data(self, data: str) -> None:
        super().handle_data(re.sub(r"\s+", " ", data) if self.table_depth else data)


def main() -> None:
    capture = json.loads((STAGE / "provenance/capture.json").read_text("utf-8"))
    component = (STAGE / capture["retained_original_component"]["path"]).read_bytes()
    assert hashlib.sha256(component).hexdigest() == capture["retained_original_component"]["sha256"]
    parser = RowText()
    parser.feed(component.decode("utf-8"))
    lines = [re.sub(r"\s+", " ", line).strip() for line in "".join(parser.parts).splitlines()]
    author_text = "\n".join(line for line in lines if line) + "\n"
    captured = capture["responses"]["article"]["captured_at"]
    notice = (
        f"{AUTHORS}. {TITLE}. {URL} . "
        "CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . "
        "PIB text extraction of complete sections 3-5; formatting and omissions indicated; "
        "no endorsement."
    )
    preface = (
        f"{TITLE}\n{AUTHORS}\nOriginal version: {URL}\n"
        "Version submitted: 2026-06-01T13:27:28Z (arXiv v2); "
        "first version submitted 2026-02-27T10:06:10Z.\n"
        f"Actual source capture UTC: {captured}.\n"
        "Extraction: t0-text-v1 ArticleText with table whitespace preservation, "
        "c3-sections-3-5-v0.3. "
        "Complete author sections 3 Pipeline, 4 Experiments and Details, "
        "and 5 Discussion and Limitations. Abstract, sections 1-2 and 6, references "
        "and appendices omitted. Images/SVG, scripts/styles and alternative math annotations "
        "omitted; tables flattened to rows, visible MathML text retained once. "
        "No linked dataset, repository, Docker image, task patch or third-party material acquired. "
        "This text is an attributed extract, not a PDF/figure reproduction.\n\n"
    )
    body = (preface + author_text + "\n" + notice + "\n").encode("utf-8")
    assert 0 < len(body) <= 100000
    digest = hashlib.sha256(body).hexdigest()
    metadata = dict(
        document_id="ai-rebench-v2",
        version_id="ai-rebench-v2-candidate-v3",
        title=TITLE,
        publisher=AUTHORS,
        kind="authorized_excerpt",
        original_url=URL,
        captured_at=captured,
        published_at="2026-06-01T13:27:28Z",
        effective_at=None,
        date_note=(
            "arXiv v2 submission 2026-06-01T13:27:28Z; v1 2026-02-27T10:06:10Z. "
            "Diagnostic execution dates not established. Actual November capture is separate. "
            "HTTP Last-Modified is rendering/serving metadata, not a claimed scientific revision."
        ),
        asset_sha256=digest,
        size_bytes=len(body),
        content_type="text/plain",
        attribution=notice,
        rights_basis=(
            "The exact arXiv v2 page and article explicitly identify CC BY 4.0. "
            "Covered author text may be copied, retained, transformed, processed for inference "
            "and replayed/displayed with attribution, licence and changes retained, "
            "no endorsement. "
            "Third-party assets excluded. Candidate local retention ceiling 2027-12-31 is "
            "a proposed curation bound, not licence expiry, installed permission "
            "or programme authority."
        ),
        allow_model_processing=True,
        allow_display=True,
        expires_at="2027-12-31T23:59:59Z",
        supersedes="ai-rebench-v2-candidate-v2",
        tags=[],
        status="eligible",
    )
    outputs = {
        "candidate-v3.txt": body,
        "candidate-v3-metadata.json": (
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n"
        ).encode(),
    }
    for name, value in outputs.items():
        target = STAGE / name
        if target.exists():
            assert target.read_bytes() == value, f"Changed candidate output: {name}"
        else:
            target.write_bytes(value)
    print(
        json.dumps(
            {"asset_sha256": digest, "size_bytes": len(body), "lines": len(body.splitlines())}
        )
    )


if __name__ == "__main__":
    main()
