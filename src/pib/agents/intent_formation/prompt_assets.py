from importlib.resources import files
from typing import Literal

from pib.core.semantic_contract import load_semantic_contract

PROMPT_VERSION = "v0.13"
SCHEMA_VERSION = "semantic-v0.1.2"
AGENT_VERSION = "semantic-v0.14"
# Compact prompts (about 60% shorter role text, same checks). Supported for evaluation;
# becomes the default only after the frozen Development corpus comparison.
COMPACT_PROMPT_VERSION = "v0.14"
COMPACT_AGENT_VERSION = "semantic-v0.15"


def supported_versions(agent: str, prompt: str, schema: str) -> bool:
    return (agent, prompt) in {
        (AGENT_VERSION, PROMPT_VERSION),
        (COMPACT_AGENT_VERSION, COMPACT_PROMPT_VERSION),
        ("semantic-v0.13", "v0.12"),
    } and schema == SCHEMA_VERSION


def load_prompt(operation: Literal["formation", "fidelity"], version: str = PROMPT_VERSION) -> str:
    if version not in ("v0.12", PROMPT_VERSION, COMPACT_PROMPT_VERSION):
        raise ValueError("unsupported prompt version")
    role_instructions = (
        files("pib.agents.intent_formation.prompts")
        .joinpath(f"{operation}-{version}.txt")
        .read_text(encoding="utf-8")
    )
    common = load_semantic_contract()
    if version in ("v0.13", COMPACT_PROMPT_VERSION):
        common = (
            files("pib.core.semantic_contract")
            .joinpath("clarification-attribution-v0.2.txt")
            .read_text(encoding="utf-8")
            .rstrip()
            + "\n\n"
            + common
        )
    return role_instructions.rstrip() + "\n\n" + common
