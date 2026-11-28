"""A model port pinned to one provider and model, independent of the active selection.

Used by the separately funded brief judge, which must be a different provider from
the brief writer. It never reserves or settles money: callers wrap it in their own
funded ledger (`LocalAcceptanceBudget`). The credential is read from the existing
provider credential store at every attempt and is never retained.
"""

from math import isfinite

from pydantic import BaseModel

from pib.adapters.model.scoped import ScopedModel
from pib.adapters.secrets.configuration import configured_secret_store
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, supported_model
from pib.application.provider_credentials import SecretStore
from pib.core.errors import ErrorCategory
from pib.model.binding import current_binding
from pib.model.execution import execution_failure
from pib.model.execution_trace import model_call_context, trace
from pib.model.models import ModelRequest, ModelResponse
from pib.runtime.policy import fail

FIXED_PROVIDERS = {"anthropic"}


class FixedProviderModel:
    standard_pricing = True
    disable_cache_writes = True

    def __init__(
        self,
        provider: str,
        model: str,
        *,
        timeout_seconds: int = 300,
        secret_store: SecretStore | None = None,
    ) -> None:
        if provider not in FIXED_PROVIDERS or not supported_model(provider, model):
            raise ValueError("Unsupported fixed provider model")
        from pib.adapters.model.anthropic_schema import WIRE_SCHEMA_VERSION, wire_schema
        from pib.model.wire_schema import register_wire_schema

        register_wire_schema("anthropic", WIRE_SCHEMA_VERSION, wire_schema)
        self.provider, self.model = provider, model
        self.timeout_seconds = timeout_seconds
        self.secret_store = secret_store if secret_store is not None else configured_secret_store()
        self.last_response_metadata: dict[str, object] = {}

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        with model_call_context(request):
            return await self._generate(request, output_type)

    async def _generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        try:
            binding = current_binding()
            if binding is None:
                raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "MODEL_TARIFF_BINDING_REQUIRED")
            prices = STANDARD_TOKEN_PRICES[self.provider][self.model]
            if (
                (binding.provider, binding.model) != (self.provider, self.model)
                or not isfinite(binding.input_price_usd)
                or not isfinite(binding.output_price_usd)
                or binding.input_price_usd < prices[0]
                or binding.output_price_usd < prices[1]
            ):
                raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "MODEL_TARIFF_INCOMPATIBLE")
            credential = await self.secret_store.get(self.provider)
            if credential is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_CREDENTIAL_UNAVAILABLE")
            provider = self.adapter(credential.get_secret_value())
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

    def adapter(self, credential: str) -> ScopedModel:
        # Lazy import: vendor implementation stays outside application contracts.
        from pib.adapters.model.scoped_anthropic import ScopedAnthropicModel

        return ScopedAnthropicModel(
            api_key=credential,
            model=self.model,
            timeout_seconds=self.timeout_seconds,
            standard_pricing=True,
            disable_cache_writes=True,
        )
