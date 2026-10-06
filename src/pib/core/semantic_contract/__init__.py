"""Versioned shared instructions usable by producers, reviewers and consumers."""

import hashlib
import json
from importlib.resources import files

from pib.core.intent_semantics import INTENT_SEMANTICS_VERSION

START_MARKER = "<!-- intent-semantics-prompt:v0.1:start -->"
END_MARKER = "<!-- intent-semantics-prompt:v0.1:end -->"


def text_digest(text: str) -> str:
    """Digest UTF-8 text with portable LF line endings."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def extract_fragment(document: str) -> str:
    """Build-time extraction; repository documents are not needed at runtime."""
    if document.count(START_MARKER) != 1 or document.count(END_MARKER) != 1:
        raise ValueError("semantic fragment requires exactly one marker pair")
    before, content = document.split(START_MARKER)
    fragment, after = content.split(END_MARKER)
    if END_MARKER in before or START_MARKER in after or not fragment.strip():
        raise ValueError("invalid semantic fragment markers")
    return fragment.strip() + "\n"


def load_semantic_contract(version: str = INTENT_SEMANTICS_VERSION) -> str:
    if version != INTENT_SEMANTICS_VERSION:
        raise ValueError("unsupported semantic contract version")
    assets = files(__package__)
    manifest = json.loads(assets.joinpath("manifest.json").read_text(encoding="utf-8"))
    fragment = assets.joinpath(f"intent-semantics-{version}.txt").read_text(encoding="utf-8")
    if manifest["intent_semantics_version"] != version:
        raise ValueError("semantic contract manifest version mismatch")
    if manifest["fragment_sha256"] != text_digest(fragment):
        raise ValueError("semantic contract fragment digest mismatch")
    return (
        f"Shared Intent Semantic Contract {version}\n"
        f"Contract source SHA256: {manifest['source_sha256']}\n"
        f"Fragment SHA256: {manifest['fragment_sha256']}\n" + fragment
    )
