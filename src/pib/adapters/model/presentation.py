import json

from pydantic import BaseModel

from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationContext,
    PresentationFidelityReview,
    PresentationKey,
    RenderResult,
    ReviewResult,
)
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.core.prompt_assets import load_instructions
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.ports import ModelPort
from pib.runtime.policy import fail, fingerprint

RENDERER_VERSION = "intent-presentation-renderer-v0.1"
FIDELITY_VERSION = "intent-presentation-fidelity-v0.1"

RULES = load_instructions(
    "pib.application.presentation.prompts", "intent-presentation-rules", "v0.1"
)

RENDER_INSTRUCTIONS = load_instructions(
    "pib.application.presentation.prompts", "intent-presentation-renderer", "v0.1"
)

FIDELITY_INSTRUCTIONS = load_instructions(
    "pib.application.presentation.prompts", "intent-presentation-fidelity", "v0.1"
)


class _ModelCapability:
    def __init__(
        self,
        model: ModelPort,
        *,
        configuration_version: str,
        input_token_price_usd: float = 0,
        output_token_price_usd: float = 0,
    ) -> None:
        self.model = model
        self.configuration_version = configuration_version
        self.input_price = input_token_price_usd
        self.output_price = output_token_price_usd

    async def call(
        self,
        version: str,
        instructions: str,
        value: dict[str, object],
        output_type: type[BaseModel],
    ) -> ModelResponse:
        serialized = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        if len(serialized.encode("utf-8")) > 65536:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "PRESENTATION_INPUT_LIMIT")
        result = await self.model.generate(
            ModelRequest(
                operation_ref="presentation:" + fingerprint([version, value]),
                instructions=instructions,
                input_json=serialized,
                prompt_version=version,
                output_schema_version="intent-presentation-v0.1",
                max_output_tokens=3072,
            ),
            output_type,
        )
        return result

    def usage(self, result: ModelResponse) -> ModelUsage:
        usage = result.usage
        cost = usage.cost_usd
        if cost is None and usage.input_tokens is not None and usage.output_tokens is not None:
            if self.input_price > 0 and self.output_price > 0:
                cost = (
                    usage.input_tokens * self.input_price + usage.output_tokens * self.output_price
                )
        return ModelUsage(**{**usage.model_dump(), "cost_usd": cost})


class ModelIntentPresentationRenderer(_ModelCapability):
    @property
    def version(self) -> str:
        return RENDERER_VERSION + ":" + self.configuration_version

    async def render(
        self,
        canonical_intent: CanonicalIntent,
        context: PresentationContext,
        attribution: PresentationKey,
        *,
        candidate: PresentationCandidate | None = None,
        review: PresentationFidelityReview | None = None,
    ) -> RenderResult:
        result = await self.call(
            self.version,
            RENDER_INSTRUCTIONS,
            {
                "canonical_intent": canonical_intent.model_dump(mode="json"),
                "presentation_context": context.model_dump(mode="json"),
                "version_attribution": attribution.model_dump(mode="json"),
                "candidate": candidate.model_dump(mode="json") if candidate else None,
                "revision_findings": review.model_dump(mode="json") if review else None,
            },
            PresentationCandidate,
        )
        return RenderResult(
            candidate=PresentationCandidate.model_validate(result.output),
            usage=self.usage(result),
        )


class ModelIntentPresentationFidelity(_ModelCapability):
    @property
    def version(self) -> str:
        return FIDELITY_VERSION + ":" + self.configuration_version

    async def review(
        self,
        canonical_intent: CanonicalIntent,
        context: PresentationContext,
        candidate: PresentationCandidate,
    ) -> ReviewResult:
        result = await self.call(
            self.version,
            FIDELITY_INSTRUCTIONS,
            {
                "canonical_intent": canonical_intent.model_dump(mode="json"),
                "presentation_context": context.model_dump(mode="json"),
                "candidate": candidate.model_dump(mode="json"),
            },
            PresentationFidelityReview,
        )
        return ReviewResult(
            review=PresentationFidelityReview.model_validate(result.output),
            usage=self.usage(result),
        )
