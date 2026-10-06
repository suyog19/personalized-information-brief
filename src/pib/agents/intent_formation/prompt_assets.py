from importlib.resources import files
from typing import Literal

PROMPT_VERSION = "v0.1"
SCHEMA_VERSION = "semantic-v0.1.2"
AGENT_VERSION = "semantic-v0.1"


def load_prompt(operation: Literal["formation", "fidelity"], version: str = PROMPT_VERSION) -> str:
    if version != PROMPT_VERSION:
        raise ValueError("unsupported prompt version")
    return (
        files("pib.agents.intent_formation.prompts")
        .joinpath(f"{operation}-{version}.txt")
        .read_text(encoding="utf-8")
    )
