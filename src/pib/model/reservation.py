"""The existing durable gateway quote, without provider I/O or a new ledger."""

from dataclasses import dataclass

from pydantic import BaseModel

from pib.model.models import ModelRequest
from pib.model.wire_schema import accounting_schema_bytes


@dataclass(frozen=True)
class ModelReservation:
    input_tokens: int
    output_tokens: int
    cost_usd: float

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens


def quote_model_request(
    request: ModelRequest,
    output_type: type[BaseModel],
    provider: str,
    input_price: float,
    output_price: float,
) -> ModelReservation:
    """Call after output-policy preparation; bytes conservatively stand for tokens.

    Keep operation-level arithmetic and rounding exactly as before extraction.
    """
    incoming = (
        len(request.instructions.encode("utf-8"))
        + len(request.input_json.encode("utf-8"))
        + accounting_schema_bytes(output_type, provider)
        + 1024
    )
    return ModelReservation(
        incoming,
        request.max_output_tokens,
        incoming * input_price + request.max_output_tokens * output_price,
    )
