from importlib.resources import files
from typing import Literal

from pib.core.semantic_contract import load_semantic_contract

PROMPT_VERSION = "v0.12"
SCHEMA_VERSION = "semantic-v0.1.2"
AGENT_VERSION = "semantic-v0.13"


def load_prompt(operation: Literal["formation", "fidelity"], version: str = PROMPT_VERSION) -> str:
    if version != PROMPT_VERSION:
        raise ValueError("unsupported prompt version")
    role_instructions = (
        files("pib.agents.intent_formation.prompts")
        .joinpath(f"{operation}-{version}.txt")
        .read_text(encoding="utf-8")
    )
    return role_instructions.rstrip() + "\n\n" + load_semantic_contract()
