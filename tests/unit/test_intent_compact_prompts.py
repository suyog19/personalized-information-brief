"""Intent Formation v0.14 compact prompts: same checks in much shorter role text."""

from importlib.resources import files

import pytest

from pib.agents.intent_formation.prompt_assets import (
    AGENT_VERSION,
    COMPACT_AGENT_VERSION,
    COMPACT_PROMPT_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    load_prompt,
    supported_versions,
)
from pib.core.semantic_contract import load_semantic_contract


def role(operation: str, version: str) -> str:
    return (
        files("pib.agents.intent_formation.prompts")
        .joinpath(f"{operation}-{version}.txt")
        .read_text(encoding="utf-8")
    )


@pytest.mark.parametrize("operation", ["formation", "fidelity"])
def test_v014_role_text_is_far_shorter_and_shares_the_same_contract(operation):
    assert len(role(operation, "v0.14")) < 0.5 * len(role(operation, "v0.13"))
    prompt = load_prompt(operation, COMPACT_PROMPT_VERSION)
    assert load_semantic_contract() in prompt
    assert "clarification" in prompt.lower()


def test_defaults_are_unchanged_until_evaluated():
    assert (AGENT_VERSION, PROMPT_VERSION) == ("semantic-v0.14", "v0.13")
    assert supported_versions(AGENT_VERSION, PROMPT_VERSION, SCHEMA_VERSION)
    assert supported_versions(COMPACT_AGENT_VERSION, COMPACT_PROMPT_VERSION, SCHEMA_VERSION)
    assert not supported_versions(AGENT_VERSION, COMPACT_PROMPT_VERSION, SCHEMA_VERSION)


FORMATION_RULES = (
    "allowed_intent_evidence_refs",
    "lifecycle_basis",
    "BLOCKING",
    "MATERIAL_BUT_OPTIONAL",
    "SAFE_TO_PRESERVE",
    "allow_skip=true",
    "SEMANTIC_VALUE_NARRATION",
    "response_mode=OPEN",
    "candidate_refs=[]",
    "allow_other=true",
    "REPEATED_LOOKUP_SUPPRESSED",
    "NO_RELEVANT_EVIDENCE",
    "CANNOT_FAITHFULLY_RESOLVE",
    "next_revision",
    "IntentProposal",
    "ONE_SHOT",
    "RECURRING",
    "BOUNDED",
    "UNRESOLVED",
)
FIDELITY_CODES = (
    "SEMANTIC_VALUE_NARRATION",
    "SEMANTIC_STRENGTH_DRIFT",
    "POLARITY_DRIFT",
    "LIFECYCLE_DRIFT",
    "UNCERTAINTY_CLASSIFICATION_DRIFT",
    "MATERIAL_UNCERTAINTY_LOSS",
    "CONTEXT_FEEDBACK_IGNORED",
    "previous_working_intent",
    "reviewed_revision",
    "feedback_ref",
    "PASS",
    "REVISE",
    "CLARIFY",
)


def test_formation_v014_keeps_every_rule_name_and_control():
    text = role("formation", "v0.14")
    missing = [rule for rule in FORMATION_RULES if rule not in text]
    assert not missing


def test_fidelity_v014_keeps_every_finding_code_and_status():
    text = role("fidelity", "v0.14")
    missing = [code for code in FIDELITY_CODES if code not in text]
    assert not missing
    # Every finding code that v0.13 names is still named.
    v013 = role("fidelity", "v0.13")
    codes = {w.strip(".,;:()") for w in v013.split() if w.isupper() and "_" in w}
    assert {c for c in codes if c not in text} == set()
