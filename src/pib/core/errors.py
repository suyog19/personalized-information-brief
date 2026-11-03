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


class ProviderHTTPFailure(Contract):
    """Bounded transport evidence, never a financial disposition or retry grant."""

    version: Literal["provider-http-failure-v0.1"] = "provider-http-failure-v0.1"
    status: int = Field(ge=400, le=599)
    error_code: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]{0,95}$")
    error_type: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]{0,95}$")
    request_id: str | None = Field(default=None, pattern=r"^req_[A-Za-z0-9_-]{1,128}$")
    project_id: str | None = Field(default=None, pattern=r"^proj_[A-Za-z0-9_-]{1,128}$")
    retry_after_seconds: float | None = Field(default=None, ge=0, le=86400, allow_inf_nan=False)
    limit_requests: int | None = Field(default=None, ge=0, le=10**15)
    remaining_requests: int | None = Field(default=None, ge=0, le=10**15)
    limit_tokens: int | None = Field(default=None, ge=0, le=10**15)
    remaining_tokens: int | None = Field(default=None, ge=0, le=10**15)
    reset_requests_seconds: float | None = Field(default=None, ge=0, le=86400, allow_inf_nan=False)
    reset_tokens_seconds: float | None = Field(default=None, ge=0, le=86400, allow_inf_nan=False)
    recovery_condition: Literal[
        "WAIT_FOR_PROVIDER", "RESTORE_PROVIDER_CAPACITY", "RESTORE_ACCESS", "INVESTIGATE_PROVIDER"
    ] = "INVESTIGATE_PROVIDER"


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
    http_failure: ProviderHTTPFailure | None = Field(default=None, exclude_if=lambda v: v is None)


class ModelExecutionEvidence(Contract):
    """Content-free outcome of a guarded attempt; never authority to publish output."""

    version: Literal["model-execution-v0.1"] = "model-execution-v0.1"
    operation_ref: Reference
    phase: Literal["BEFORE_DISPATCH", "DISPATCH", "AFTER_RESPONSE"]
    provider: Text | None = None
    model: Text | None = None
    provider_response_ref: Reference | None = None
    input_tokens: int | None = Field(default=None, ge=0, strict=True)
    output_tokens: int | None = Field(default=None, ge=0, strict=True)
    cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    cache_read_input_tokens: int | None = Field(
        default=None, ge=0, strict=True, exclude_if=lambda value: value is None
    )
    cache_write_input_tokens: int | None = Field(
        default=None, ge=0, strict=True, exclude_if=lambda value: value is None
    )
    provider_effort: Text | None = Field(
        default=None, max_length=64, exclude_if=lambda value: value is None
    )


class AuthorizationFailureDiagnostics(Contract):
    version: Literal["authorization-failure-v0.1"] = "authorization-failure-v0.1"
    action: str = Field(pattern=r"^[a-z][a-z0-9_.]{0,95}$")
    stage: Literal["signing", "transport", "http", "response_validation", "deadline"]
    correlation_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    resource_fingerprint: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    attempt: int = Field(ge=0, le=3)
    http_status: int | None = Field(default=None, ge=100, le=599)
    server_request_id: str | None = Field(
        default=None,
        pattern=r"^(?:[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}|[A-Za-z0-9+/]{10,64}={1,2})$",
    )
    retry_after_seconds: float | None = Field(default=None, ge=0, le=86400, allow_inf_nan=False)
    response_kind: Literal["TRANSIENT", "QUOTA", "ACCESS", "UNKNOWN"] = "UNKNOWN"
    service_error_type: (
        Literal[
            "TooManyRequestsException",
            "ThrottlingException",
            "LimitExceededException",
            "QuotaExceededException",
        ]
        | None
    ) = None


class ControlError(Contract):
    """Safe bounded diagnostics; never raw provider exceptions or user content."""

    category: ErrorCategory
    code: Text = Field(max_length=128)
    operation_ref: Reference | None = None
    diagnostics: ModelFailureDiagnostics | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    model_execution: ModelExecutionEvidence | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    authorization: AuthorizationFailureDiagnostics | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class PortError(Exception):
    """Adapters translate vendor failures here; Runtime decides retry policy."""

    def __init__(self, error: ControlError) -> None:
        self.error = error
        super().__init__(f"{error.category}: {error.code}")
