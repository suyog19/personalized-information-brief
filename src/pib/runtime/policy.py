"""Deterministic control policy. No semantic interpretation."""

import hashlib
import json

from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.types import VersionEnvelope


def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def fail(category: ErrorCategory, code: str, operation_ref: str | None = None) -> PortError:
    return PortError(ControlError(category=category, code=code, operation_ref=operation_ref))


def compatible(recorded: VersionEnvelope, deployed: VersionEnvelope) -> None:
    # v0.1: exact equality of the complete envelope. No implicit migrations.
    if recorded != deployed:
        raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "VERSION_INCOMPATIBLE")


def retryable(error: ControlError) -> bool:
    # Connection/timeouts are ambiguous: never blindly repeat a paid call.
    return error.category == ErrorCategory.MODEL_UNAVAILABLE and (
        error.code == "provider_http_429"
        or error.code
        in {"provider_http_500", "provider_http_502", "provider_http_503", "provider_http_504"}
    )
