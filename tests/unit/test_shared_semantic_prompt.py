import json
from pathlib import Path

import pytest

from pib.agents.intent_formation.prompt_assets import PROMPT_VERSION, load_prompt
from pib.core.intent_semantics import INTENT_SEMANTICS_VERSION
from pib.core.semantic_contract import (
    END_MARKER,
    START_MARKER,
    extract_fragment,
    load_semantic_contract,
    text_digest,
)

ASSETS = Path("src/pib/core/semantic_contract")


def test_packaged_projection_and_digests_match_normative_source():
    manifest = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    document = Path(manifest["source_path"]).read_text(encoding="utf-8")
    fragment = (ASSETS / "intent-semantics-v0.1.txt").read_text(encoding="utf-8")
    assert manifest["intent_semantics_version"] == INTENT_SEMANTICS_VERSION
    assert manifest["source_sha256"] == text_digest(document)
    assert manifest["fragment_sha256"] == text_digest(fragment)
    assert fragment == extract_fragment(document)


def test_both_roles_compose_exactly_one_identical_shared_contract():
    fragment = load_semantic_contract()
    for role in ("formation", "fidelity"):
        prompt = load_prompt(role)
        assert prompt.endswith(fragment)
        assert prompt.count(fragment) == 1
        role_text = Path(
            f"src/pib/agents/intent_formation/prompts/{role}-{PROMPT_VERSION}.txt"
        ).read_text(encoding="utf-8")
        # Definitions/examples belong to the single projection, not role copies.
        assert "- ALLOWED:" not in role_text
        assert "- PREFERRED:" not in role_text
        assert "Strength applies to" not in role_text
        assert "Refurbished devices are okay" not in role_text
        assert "IF-DEV-" not in prompt
        assert "negative research results" not in prompt


@pytest.mark.parametrize(
    "field,value", [("intent_semantics_version", "v999"), ("fragment_sha256", "0" * 64)]
)
def test_runtime_rejects_manifest_version_or_fragment_digest_mismatch(
    tmp_path, monkeypatch, field, value
):
    manifest = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    manifest[field] = value
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "intent-semantics-v0.1.txt").write_text(
        (ASSETS / "intent-semantics-v0.1.txt").read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setattr("pib.core.semantic_contract.files", lambda package: tmp_path)
    with pytest.raises(ValueError, match="mismatch"):
        load_semantic_contract()


def test_unknown_contract_version_is_rejected():
    with pytest.raises(ValueError, match="unsupported"):
        load_semantic_contract("v999")


@pytest.mark.parametrize(
    "document",
    [
        "",
        START_MARKER + END_MARKER,
        START_MARKER * 2 + "text" + END_MARKER,
        END_MARKER + "text" + START_MARKER,
    ],
)
def test_extraction_rejects_missing_empty_duplicate_or_reversed_markers(document):
    with pytest.raises(ValueError):
        extract_fragment(document)


def test_digest_is_portable_across_windows_checkout_line_endings():
    assert text_digest("a\r\nb\r\n") == text_digest("a\nb\n")
