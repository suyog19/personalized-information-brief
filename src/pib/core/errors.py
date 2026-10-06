from enum import StrEnum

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


class ControlError(Contract):
    """Safe bounded diagnostics; never raw provider exceptions or user content."""

    category: ErrorCategory
    code: Text = Field(max_length=128)
    operation_ref: Reference | None = None


class PortError(Exception):
    """Adapters translate vendor failures here; Runtime decides retry policy."""

    def __init__(self, error: ControlError) -> None:
        self.error = error
        super().__init__(f"{error.category}: {error.code}")
