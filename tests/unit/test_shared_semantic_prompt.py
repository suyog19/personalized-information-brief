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
    assert manifest["fragment_sha256"] == (
        "d240486a7dd9b4c48fbc0d34d3948006642b52abb2a325c2fa765e7bcd9fb57f"
    )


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


def test_evaluator_and_pinned_pr13_producers_resolve_same_fragment(tmp_path):
    from pib.evaluation.graders.semantic import load_grader_prompt, prompt_identity

    # Execute the exact frozen PR #13 composer against this branch's shared package.
    # Main's production Agent is deliberately unchanged until PR #13 is resolved.
    loader = Path("tests/fixtures/pr13-prompt-loader.txt").read_text(encoding="utf-8")
    assert text_digest(loader) == "3cb0a11a700a28a61343269d49eb6ac280016b3f544bd7a780ebe303f0f607b3"
    namespace = {}
    exec(compile(loader, "pr13-prompt-loader", "exec"), namespace)
    namespace["files"] = lambda package: tmp_path
    shared = load_semantic_contract()
    for role in ("formation", "fidelity"):
        (tmp_path / f"{role}-v0.2.txt").write_text(f"{role} role only", encoding="utf-8")
        prompt = namespace["load_prompt"](role)
        assert prompt.endswith(shared) and prompt.count(shared) == 1
    prompt = load_grader_prompt()
    assert prompt.endswith(shared) and prompt.count(shared) == 1
    assert prompt_identity()["intent_semantics_version"] == INTENT_SEMANTICS_VERSION
    assert prompt_identity()["shared_semantic_instructions_sha256"] == text_digest(shared)


def test_evaluator_role_instructions_do_not_copy_definitions():
    from pib.evaluation.graders.semantic import PROMPT_VERSION, load_grader_prompt

    role = Path(f"src/pib/evaluation/graders/{PROMPT_VERSION}.txt").read_text()
    for copied in (
        "- ALLOWED:",
        "- PREFERRED:",
        "Strength applies to",
        "permitted eligibility is not obligatory inclusion",
    ):
        assert copied not in role
    for retained in (
        "Criterion ownership",
        "specification_issue",
        "value-of-information",
        "candidate",
        "allowed_findings",
        "excerpts",
    ):
        assert retained in role
    assert "IF-DEV-" not in load_grader_prompt()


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


def test_live_producers_and_evaluator_share_identical_packaged_contract():
    from pib.evaluation.graders.semantic import load_grader_prompt, prompt_identity

    shared = load_semantic_contract()
    for prompt in (load_prompt("formation"), load_prompt("fidelity"), load_grader_prompt()):
        assert prompt.endswith(shared)
        assert prompt.count(shared) == 1
    assert prompt_identity()["shared_semantic_instructions_sha256"] == text_digest(shared)


def test_v04_attribution_preserved_artifacts_and_model_schemas():
    import hashlib
    from importlib.resources import files

    from pib.agents.intent_formation.prompt_assets import AGENT_VERSION, SCHEMA_VERSION

    assert PROMPT_VERSION == "v0.12"
    assert AGENT_VERSION == "semantic-v0.13"
    assert SCHEMA_VERSION == "semantic-v0.1.2"
    manifest = json.loads(
        Path("evals/intent-formation/smoke/prompt-v0.4/preserved-assets.json").read_text()
    )
    for path, digest in manifest.items():
        # This historical prompt gate pinned Python source as well as schemas.
        # Semantic value types now live in core. The shared generator also handles
        # new HTTP URL wire types without changing Agent #1's accepted schemas.
        # Verify exact provider shapes below while preserving this historical
        # manifest instead of requiring current implementation bytes to freeze.
        if path in {
            "src/pib/agents/intent_formation/models.py",
            "src/pib/model/schema.py",
        }:
            continue
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
        if "/prompts/" in path:
            assert (
                files("pib.agents.intent_formation.prompts").joinpath(Path(path).name).read_text()
            )
    from pib.agents.intent_formation.models import FidelityReview
    from pib.agents.intent_formation.semantic_models import FormationResponse
    from pib.model.schema import structured_schema

    accepted = Path("evals/intent-formation/evidence/semantic-v0.1/accepted-schemas")
    for output_type in (FormationResponse, FidelityReview):
        assert structured_schema(output_type) == json.loads(
            (accepted / f"{output_type.__name__}.schema.json").read_text()
        )
    for role in ("formation", "fidelity"):
        approved = files("pib.agents.intent_formation.prompts").joinpath(
            f"{role}-{PROMPT_VERSION}.txt"
        )
        assert (
            load_prompt(role) == approved.read_text().rstrip() + "\n\n" + load_semantic_contract()
        )
    assert (
        "Decision-support Intent may legitimately retain consequential open criteria"
        in load_prompt("fidelity")
    )
