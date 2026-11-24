"""Provider-neutral database selection at every external model attempt."""

from math import isfinite

from pydantic import BaseModel

from pib.adapters.model.scoped import ScopedModel
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.configuration import configured_secret_store
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, supported_model
from pib.application.provider_credentials import SecretStore
from pib.core.errors import ErrorCategory
from pib.model.binding import current_binding
from pib.model.execution import execution_failure
from pib.model.execution_trace import model_call_context, trace
from pib.model.guarded import revalidate_model_dispatch_scope
from pib.model.models import ModelRequest, ModelResponse
from pib.runtime.policy import fail


class DatabaseControlledModel:
    """Preserve existing financial wrappers; never reserve or settle money here.

    A selected model is held in a local variable for the entire external attempt.
    Existing version envelopes, receipts and campaign tariff checks are unchanged.
    """

    def __init__(
        self,
        controls: PostgresOperatorProviderControls,
        *,
        expected_model: str | None = None,
        expected_provider: str | None = None,
        standard_pricing: bool = False,
        disable_cache_writes: bool = False,
        timeout_seconds: int = 120,
        secret_store: SecretStore | None = None,
    ) -> None:
        self.controls = controls
        from pib.adapters.model.anthropic_schema import WIRE_SCHEMA_VERSION, wire_schema
        from pib.model.wire_schema import register_wire_schema

        register_wire_schema("anthropic", WIRE_SCHEMA_VERSION, wire_schema)
        self.secret_store = secret_store if secret_store is not None else configured_secret_store()
        self.expected_model = expected_model
        self.expected_provider = expected_provider
        self.model = expected_model or ""
        self.standard_pricing = standard_pricing
        self.disable_cache_writes = disable_cache_writes
        self.timeout_seconds = timeout_seconds
        self.api_key = ""
        self.last_response_metadata: dict[str, object] = {}

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        with model_call_context(request):
            return await self._generate(request, output_type)

    async def _generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        try:
            row = await self.controls.active()
            name = row["provider"]
            model = row["model_id"]
            if not row["enabled"] or not supported_model(name, model):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED_OR_MODEL_UNSELECTED"
                )
            binding = current_binding()
            if name in {"anthropic"} and binding is None:
                raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "MODEL_TARIFF_BINDING_REQUIRED")
            if binding is not None:
                if (name, model) != (binding.provider, binding.model):
                    raise fail(
                        ErrorCategory.VERSION_INCOMPATIBLE, "PINNED_MODEL_CONFIGURATION_CHANGED"
                    )
                prices = STANDARD_TOKEN_PRICES[name][model]
                if (
                    not isfinite(binding.input_price_usd)
                    or not isfinite(binding.output_price_usd)
                    or binding.input_price_usd < prices[0]
                    or binding.output_price_usd < prices[1]
                ):
                    raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "MODEL_TARIFF_INCOMPATIBLE")
            if self.expected_model is not None and model != self.expected_model:
                raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "PINNED_MODEL_CONFIGURATION_CHANGED")
            if self.expected_provider is not None and name != self.expected_provider:
                raise fail(
                    ErrorCategory.VERSION_INCOMPATIBLE, "PINNED_PROVIDER_CONFIGURATION_CHANGED"
                )
            credential = await self.secret_store.get(name)
            if credential is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_CREDENTIAL_UNAVAILABLE")
            provider = self.adapter(name, model, credential.get_secret_value())
            await self.controls.require_active(row)
            # Credential/configuration waits must not outlive caller-owned authority.
            await revalidate_model_dispatch_scope(provider=True)
        except Exception as error:
            await trace("BEFORE_DISPATCH_REFUSED", financial_exposure="NOT_DISPATCHED")
            raise execution_failure(error, request, "BEFORE_DISPATCH") from None
        try:
            result = await provider.generate(request, output_type)
            await trace("PROVIDER_RETURNED", usage=result.usage.model_dump(mode="json"))
            return result
        finally:
            self.last_response_metadata = dict(provider.last_response_metadata)
            provider.api_key = ""

    def adapter(self, name: str, model: str, credential: str) -> ScopedModel:
        if name == "anthropic":
            # Lazy import: vendor implementation stays outside application contracts.
            from pib.adapters.model.scoped_anthropic import ScopedAnthropicModel

            return ScopedAnthropicModel(
                api_key=credential,
                model=model,
                timeout_seconds=self.timeout_seconds,
                standard_pricing=self.standard_pricing,
                disable_cache_writes=self.disable_cache_writes,
            )
        if name == "gemini":
            from pib.adapters.model.scoped_gemini import ScopedGeminiModel

            return ScopedGeminiModel(
                api_key=credential,
                model=model,
                timeout_seconds=self.timeout_seconds,
                standard_pricing=self.standard_pricing,
                disable_cache_writes=self.disable_cache_writes,
            )
        if name in {"groq", "cerebras", "openrouter"}:
            from typing import Literal, cast

            from pib.adapters.model.scoped_compatible import ScopedOpenAICompatibleModel

            return ScopedOpenAICompatibleModel(
                provider=cast(Literal["groq", "cerebras", "openrouter"], name),
                api_key=credential,
                model=model,
                timeout_seconds=self.timeout_seconds,
                standard_pricing=self.standard_pricing,
                disable_cache_writes=self.disable_cache_writes,
            )
        if name != "openai":
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_UNAVAILABLE")
        from pib.adapters.openai.scoped_model import ScopedOpenAIModel

        return ScopedOpenAIModel(
            api_key=credential,
            model=model,
            standard_pricing=self.standard_pricing,
            disable_cache_writes=self.disable_cache_writes,
            timeout_seconds=self.timeout_seconds,
        )


# Historical import compatibility. Production composition uses DatabaseControlledModel.
DatabaseControlledOpenAI = DatabaseControlledModel
