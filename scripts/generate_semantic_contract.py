"""Regenerate the packaged fragment from the normative Markdown source."""

import json
from pathlib import Path

from pib.core.intent_semantics import INTENT_SEMANTICS_VERSION
from pib.core.semantic_contract import extract_fragment, text_digest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/contracts/canonical-intent-semantics-v0.1.md"


def main() -> None:
    document = (ROOT / SOURCE).read_text(encoding="utf-8")
    fragment = extract_fragment(document)
    destination = ROOT / "src/pib/core/semantic_contract"
    (destination / f"intent-semantics-{INTENT_SEMANTICS_VERSION}.txt").write_text(
        fragment, encoding="utf-8", newline="\n"
    )
    (destination / "manifest.json").write_text(
        json.dumps(
            {
                "intent_semantics_version": INTENT_SEMANTICS_VERSION,
                "source_path": SOURCE,
                "source_sha256": text_digest(document),
                "fragment_sha256": text_digest(fragment),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
