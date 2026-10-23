"""DB enablement/model selection at the existing OpenAI attempt boundary."""

from pydantic import BaseModel

from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.configuration import configured_secret_store
from pib.application.provider_administration import SUPPORTED_MODELS
from pib.application.provider_credentials import SecretStore
from pib.core.errors import ErrorCategory
from pib.model.execution import execution_failure
from pib.model.models import ModelRequest, ModelResponse
from pib.runtime.policy import fail


class DatabaseControlledOpenAI(ScopedOpenAIModel):
    """Preserve existing financial wrappers; never reserve or settle money here.

    A selected model is held in a local variable for the entire external attempt.
    Existing version envelopes, receipts and campaign tariff checks are unchanged.
    """

    def __init__(
        self,
        controls: PostgresOperatorProviderControls,
        *,
        expected_model: str | None = None,
        standard_pricing: bool = False,
        disable_cache_writes: bool = False,
        timeout_seconds: int = 120,
        secret_store: SecretStore | None = None,
    ) -> None:
        self.controls = controls
        self.secret_store = secret_store if secret_store is not None else configured_secret_store()
        self.expected_model = expected_model
        self.model = SUPPORTED_MODELS[0]
        self.standard_pricing = standard_pricing
        self.disable_cache_writes = disable_cache_writes
        self.timeout_seconds = timeout_seconds
        self.api_key = ""
        self.last_response_metadata: dict[str, object] = {}

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        try:
            row = await self.controls.current("openai")
            model = row["model_id"]
            if not row["enabled"] or model not in SUPPORTED_MODELS:
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED_OR_MODEL_UNSELECTED"
                )
            if self.expected_model is not None and model != self.expected_model:
                raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "PINNED_MODEL_CONFIGURATION_CHANGED")
            credential = await self.secret_store.get("openai")
            if credential is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_CREDENTIAL_UNAVAILABLE")
            provider = ScopedOpenAIModel(
                api_key=credential.get_secret_value(),
                model=model,
                standard_pricing=self.standard_pricing,
                disable_cache_writes=self.disable_cache_writes,
                timeout_seconds=self.timeout_seconds,
            )
            await self.controls.require_enabled("openai", model_id=model)
        except Exception as error:
            raise execution_failure(error, request, "BEFORE_DISPATCH") from None
        try:
            return await provider.generate(request, output_type)
        finally:
            self.last_response_metadata = dict(provider.last_response_metadata)
            provider.api_key = ""
