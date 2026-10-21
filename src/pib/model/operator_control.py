"""DB-governed paid model boundary; no config cache or hidden enable switch."""
from decimal import Decimal

from pydantic import BaseModel

from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort


class OperatorControlledModel:
    """Reserve the configured maximum before each chargeable model attempt.

    An ambiguous failure never releases reserved funds or initiates a retry.
    """

    def __init__(
        self,
        provider: ModelPort,
        controls: PostgresOperatorProviderControls,
        *,
        input_token_price_usd: float,
        output_token_price_usd: float,
    ) -> None:
        self.provider = provider
        self.controls = controls
        self.input_price = Decimal(str(input_token_price_usd))
        self.output_price = Decimal(str(output_token_price_usd))

    async def generate(
        self,
        request: ModelRequest,
        output_type: type[BaseModel],
    ) -> ModelResponse:
        await self.controls.reserve("openai", "responses", request.operation_ref)
        try:
            response = await self.provider.generate(request, output_type)
        except BaseException:
            # It is unsafe to assume that a thrown error means the provider was not charged.
            await self.controls.settle(request.operation_ref, None)
            raise
        usage = response.usage
        cost: Decimal | None = (
            Decimal(str(usage.cost_usd)) if usage.cost_usd is not None else None
        )
        if cost is None and usage.input_tokens is not None and usage.output_tokens is not None:
            cost = (
                self.input_price * usage.input_tokens + self.output_price * usage.output_tokens
            )
        await self.controls.settle(request.operation_ref, cost)
        return response
