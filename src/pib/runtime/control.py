"""Small deterministic control helpers; no durability or semantic judgment."""

from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.types import Reference


def enforce_limit(used: int, limit: int, operation_ref: Reference, code: str) -> None:
    if used >= limit:
        raise PortError(
            ControlError(
                category=ErrorCategory.RESOURCE_LIMIT_REACHED,
                code=code,
                operation_ref=operation_ref,
            )
        )
