"""Keep only typed HTTP diagnostics; never retain provider messages or arbitrary headers."""

import math
import re

import httpx

from pib.application.provider_credentials import contains_credential
from pib.core.errors import ProviderHTTPFailure


def http_failure(
    status: int, body: object, headers: httpx.Headers, credential: str
) -> ProviderHTTPFailure:
    values: dict[str, object] = {"status": status}
    error = body.get("error", body) if isinstance(body, dict) else {}
    if isinstance(error, dict):
        for source, target in (("code", "error_code"), ("type", "error_type")):
            value = error.get(source)
            if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,95}", value):
                values[target] = value
    for source, target, prefix in (
        ("x-request-id", "request_id", "req_"),
        ("openai-project", "project_id", "proj_"),
    ):
        value = headers.get(source, "")
        if re.fullmatch(prefix + r"[A-Za-z0-9_-]{1,128}", value):
            values[target] = value
    for name in ("limit_requests", "remaining_requests", "limit_tokens", "remaining_tokens"):
        raw = headers.get("x-ratelimit-" + name.replace("_", "-"), "")
        if re.fullmatch(r"[0-9]{1,16}", raw) and int(raw) <= 10**15:
            values[name] = int(raw)
    raw = headers.get("retry-after", "")
    if re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,6})?", raw):
        seconds = float(raw)
        if math.isfinite(seconds) and seconds <= 86400:
            values["retry_after_seconds"] = seconds
    for dimension in ("requests", "tokens"):
        raw = headers.get("x-ratelimit-reset-" + dimension, "")
        if re.fullmatch(r"(?:[0-9]{1,6}(?:\.[0-9]{1,6})?(?:ms|s|m|h)){1,4}", raw):
            seconds = sum(
                float(value) * {"ms": 0.001, "s": 1, "m": 60, "h": 3600}[unit]
                for value, unit in re.findall(r"([0-9]+(?:\.[0-9]+)?)(ms|s|m|h)", raw)
            )
            if seconds <= 86400:
                values["reset_" + dimension + "_seconds"] = seconds
    # Even syntactically valid identifiers can echo the configured secret.
    if contains_credential(values, credential):
        values = {"status": status}
    code, kind = values.get("error_code"), values.get("error_type")
    if status in {401, 403}:
        values["recovery_condition"] = "RESTORE_ACCESS"
    elif status == 429 and (
        kind == "insufficient_quota"
        or code
        in {"insufficient_quota", "credit_balance_exhausted", "organization_usage_limit_exceeded"}
    ):
        values["recovery_condition"] = "RESTORE_PROVIDER_CAPACITY"
    elif (status == 429 and code in {"rate_limit_exceeded", "slow_down"}) or status in {
        500,
        502,
        503,
        504,
    }:
        values["recovery_condition"] = "WAIT_FOR_PROVIDER"
    return ProviderHTTPFailure.model_validate(values)
