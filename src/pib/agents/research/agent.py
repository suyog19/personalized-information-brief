"""Prompt-native research and separate evidence fidelity, through ModelPort only."""

import json
from typing import Any

from pib.agents.research.models import (
    PROMPT_VERSION,
    REVIEW_SCHEMA_VERSION,
    SCHEMA_VERSION,
    FidelityReview,
    ResearchDecision,
)
from pib.core.prompt_assets import load_instructions
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort

INSTRUCTIONS = load_instructions("pib.agents.research.prompts", "adaptive-research", "v0.5")

REVIEW_INSTRUCTIONS = load_instructions("pib.agents.research.prompts", "research-fidelity", "v0.5")


def research_revision(prompt_version: str) -> str:
    """Explicit immutable bundles; never substitute the current prompt for a run."""
    if prompt_version not in (
        "adaptive-research-v0.5",
        "adaptive-research-v0.6",
        "adaptive-research-v0.7",
    ):
        raise ValueError(f"Unsupported research prompt version: {prompt_version}")
    return prompt_version.removeprefix("adaptive-research-")


class ResearchAgent:
    def __init__(self, model: ModelPort, *, prompt_version: str = PROMPT_VERSION) -> None:
        self.model = model
        revision = research_revision(prompt_version)
        self.prompt_version = prompt_version
        self.review_version = "research-fidelity-" + revision
        self.instructions = load_instructions(
            "pib.agents.research.prompts", "adaptive-research", revision
        )
        self.review_instructions = load_instructions(
            "pib.agents.research.prompts", "research-fidelity", revision
        )
        self.skill = load_instructions(
            "pib.agents.research.skills",
            "research-methodology",
            "v0.1" if revision == "v0.5" else "v0.2",
        )

    async def decide(
        self, operation_ref: str, payload: dict[str, Any], max_output_tokens: int
    ) -> ResearchDecision:
        response = await self.model.generate(
            ModelRequest(
                operation_ref=operation_ref,
                instructions=self.instructions + "\nTrusted methodology skill:\n" + self.skill,
                input_json=json.dumps(payload, ensure_ascii=False),
                prompt_version=self.prompt_version,
                output_schema_version=SCHEMA_VERSION,
                max_output_tokens=max_output_tokens,
            ),
            ResearchDecision,
        )
        return ResearchDecision.model_validate(response.output)

    async def review(
        self, operation_ref: str, payload: dict[str, Any], max_output_tokens: int
    ) -> FidelityReview:
        response = await self.model.generate(
            ModelRequest(
                operation_ref=operation_ref,
                instructions=self.review_instructions,
                input_json=json.dumps(payload, ensure_ascii=False),
                prompt_version=self.review_version,
                output_schema_version=REVIEW_SCHEMA_VERSION,
                max_output_tokens=max_output_tokens,
            ),
            FidelityReview,
        )
        return FidelityReview.model_validate(response.output)
