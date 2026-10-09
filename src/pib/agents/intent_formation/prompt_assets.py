from typing import Literal

from pib.core.prompt_assets import load_instructions
from pib.core.semantic_contract import load_semantic_contract

PROMPT_VERSION = "v0.12"
SCHEMA_VERSION = "semantic-v0.1.2"
AGENT_VERSION = "semantic-v0.13"


def load_prompt(operation: Literal["formation", "fidelity"], version: str = PROMPT_VERSION) -> str:
    if version != PROMPT_VERSION:
        raise ValueError("unsupported prompt version")
    role_instructions = load_instructions("pib.agents.intent_formation.prompts", operation, version)
    return role_instructions.rstrip() + "\n\n" + load_semantic_contract()
