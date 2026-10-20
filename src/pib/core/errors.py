from enum import StrEnum
from typing import Literal

from pydantic import Field

from pib.core.types import Contract, Reference, Text


class ErrorCategory(StrEnum):
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    INVALID_STRUCTURED_OUTPUT = "INVALID_STRUCTURED_OUTPUT"
    AUTHORIZATION_DENIED = "AUTHORIZATION_DENIED"
    PERSISTENCE_UNAVAILABLE = "PERSISTENCE_UNAVAILABLE"
    TIMEOUT = "TIMEOUT"
    RESOURCE_LIMIT_REACHED = "RESOURCE_LIMIT_REACHED"
    RUN_CANCELLED = "RUN_CANCELLED"
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    VERSION_INCOMPATIBLE = "VERSION_INCOMPATIBLE"
    INVALID_OPERATION = "INVALID_OPERATION"


class ModelFailureDiagnostics(Contract):
    version: Literal["model-failure-v0.1"] = "model-failure-v0.1"
    operation_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    model_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    response_fingerprint: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    completion_status: Literal["completed", "incomplete", "failed", "cancelled", "unknown"]
    incomplete_reason: Literal["max_output_tokens", "content_filter", "other"] | None = None
    input_tokens: int | None = Field(default=None, ge=0, strict=True)
    output_tokens: int | None = Field(default=None, ge=0, strict=True)
    reasoning_tokens: int | None = Field(default=None, ge=0, strict=True)
    max_output_tokens: int = Field(gt=0)
    latency_ms: int = Field(ge=0)
    # Usage is diagnostic evidence, never automatic authority to release money.
    financial_exposure: Literal["UNCERTAIN", "UNCONFIRMED"] = "UNCERTAIN"


class ControlError(Contract):
    """Safe bounded diagnostics; never raw provider exceptions or user content."""

    category: ErrorCategory
    code: Text = Field(max_length=128)
    operation_ref: Reference | None = None
    diagnostics: ModelFailureDiagnostics | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class PortError(Exception):
    """Adapters translate vendor failures here; Runtime decides retry policy."""

    def __init__(self, error: ControlError) -> None:
        self.error = error
        super().__init__(f"{error.category}: {error.code}")
