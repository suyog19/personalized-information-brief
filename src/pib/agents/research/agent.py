"""Prompt-native research and separate evidence fidelity, through ModelPort only."""

import json
from typing import Any

from pib.agents.research.models import (
    PROMPT_VERSION,
    REVIEW_VERSION,
    SCHEMA_VERSION,
    FidelityReview,
    ResearchDecision,
)
from pib.core.prompt_assets import load_instructions
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort

INSTRUCTIONS = load_instructions("pib.agents.research.prompts", "adaptive-research", "v0.5")

REVIEW_INSTRUCTIONS = load_instructions("pib.agents.research.prompts", "research-fidelity", "v0.5")


class ResearchAgent:
    def __init__(self, model: ModelPort) -> None:
        self.model = model

    async def decide(
        self, operation_ref: str, payload: dict[str, Any], max_output_tokens: int
    ) -> ResearchDecision:
        skill = load_instructions("pib.agents.research.skills", "research-methodology", "v0.1")
        response = await self.model.generate(
            ModelRequest(
                operation_ref=operation_ref,
                instructions=INSTRUCTIONS + "\nTrusted methodology skill:\n" + skill,
                input_json=json.dumps(payload, ensure_ascii=False),
                prompt_version=PROMPT_VERSION,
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
                instructions=REVIEW_INSTRUCTIONS,
                input_json=json.dumps(payload, ensure_ascii=False),
                prompt_version=REVIEW_VERSION,
                output_schema_version=REVIEW_VERSION,
                max_output_tokens=max_output_tokens,
            ),
            FidelityReview,
        )
        return FidelityReview.model_validate(response.output)
