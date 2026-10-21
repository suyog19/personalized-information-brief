import asyncio
import hashlib
import json
import math
import re
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from uuid import UUID, uuid4

import httpx
from botocore.auth import SigV4Auth  # type: ignore[import-untyped]
from botocore.awsrequest import AWSRequest  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError  # type: ignore[import-untyped]
from botocore.session import Session  # type: ignore[import-untyped]

from pib.core.errors import AuthorizationFailureDiagnostics, ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.runtime.policy import fail


class _IAMUnavailable(Exception):
    """Bounded internal transport outcome; contains no service body or credentials."""


@dataclass
class _AuthorizationAttempt:
    action: str
    resource_fingerprint: str
    correlation_id: str
    stage: str = "signing"
    attempt: int = 0
    http_status: int | None = None
    server_request_id: str | None = None

    def diagnostics(self) -> AuthorizationFailureDiagnostics:
        return AuthorizationFailureDiagnostics.model_validate(vars(self))


_authorization_attempt: ContextVar[_AuthorizationAttempt | None] = ContextVar(
    "pii_authorization_attempt", default=None
)


class PlatformIAM:
    """No allow-all default. Session credentials never enter durable PII state."""

    def __init__(self, base_url: str, region: str, *, timeout_seconds: int = 10) -> None:
        if not base_url.startswith("https://"):
            raise ValueError("platform IAM requires HTTPS")
        self.base_url = base_url.rstrip("/")
        self.region = region
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _retry_delay(attempt: int, response: httpx.Response | None) -> float:
        delay = float(2**attempt)
        if response is not None and (value := response.headers.get("retry-after")):
            try:
                requested = float(value)
            except ValueError:
                try:
                    when = parsedate_to_datetime(value)
                    requested = (when - datetime.now(UTC)).total_seconds()
                except (ValueError, TypeError):
                    requested = 0
            if not math.isfinite(requested):
                requested = 0
            if requested > 30:
                # Do not send another request before the server's minimum wait.
                # A wait beyond our total deadline is an unavailable outcome.
                raise _IAMUnavailable
            delay = max(delay, requested)
        return delay

    async def _request(
        self, *, request: AuthorizationRequest | None = None, bearer_token: str | None = None
    ) -> httpx.Response:
        # Only these unpaid, read-only authority queries are retried. Never cache
        # an allow decision or reuse a signature across attempts.
        async with asyncio.timeout(30):
            for attempt in range(3):
                response = None
                diagnostic = _authorization_attempt.get()
                if diagnostic is not None:
                    diagnostic.attempt = attempt + 1
                    diagnostic.http_status = None
                    diagnostic.server_request_id = None
                try:
                    async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                        if request is not None:
                            if diagnostic is not None:
                                diagnostic.stage = "signing"
                            body, headers = await asyncio.to_thread(self._signed, request)
                            if diagnostic is not None:
                                diagnostic.stage = "transport"
                                headers["X-PII-Correlation-ID"] = diagnostic.correlation_id
                            response = await client.post(
                                self.base_url + "/internal/authorization/pii-v0.1",
                                content=body,
                                headers=headers,
                            )
                        else:
                            response = await client.get(
                                self.base_url + "/me",
                                headers={"Authorization": "Bearer " + str(bearer_token)},
                            )
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                    if attempt == 2:
                        raise _IAMUnavailable from None
                else:
                    if diagnostic is not None:
                        diagnostic.stage = "http"
                        diagnostic.http_status = response.status_code
                        try:
                            diagnostic.server_request_id = str(
                                UUID(response.headers.get("x-amzn-requestid", ""))
                            )
                        except ValueError:
                            pass  # Never persist arbitrary header values.
                    if response.status_code not in {429, 500, 502, 503, 504}:
                        return response
                    if request is not None:
                        try:
                            decision = AuthorizationDecision.model_validate(response.json())
                        except (ValueError, KeyError, TypeError):
                            pass
                        else:
                            # Explicit denials and unknown policy responses are
                            # terminal; retry cannot turn either into permission.
                            if (
                                not decision.allowed
                                or decision.policy_version != "pii-authorization-v0.1"
                            ):
                                return response
                    if attempt == 2:
                        raise _IAMUnavailable
                await asyncio.sleep(self._retry_delay(attempt, response))
        raise _IAMUnavailable

    async def authenticate(self, bearer_token: str) -> Principal:
        try:
            response = await self._request(bearer_token=bearer_token)
            if response.status_code in {401, 403}:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHENTICATION_DENIED")
            if response.status_code != 200:
                raise _IAMUnavailable
            user = response.json()["user"]
            if user["status"] != "ACTIVE" or "USER" not in user["roles"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHENTICATION_DENIED")
            roles = user["roles"]
            if not isinstance(roles, list) or any(not isinstance(r, str) for r in roles):
                raise ValueError("invalid authenticated role claims")
            return Principal(
                user_id=user["userId"],
                tenant_id=None,
                roles=tuple(r for r in roles if r in {"ADMIN", "OPERATOR"}),
            )
        except (
            _IAMUnavailable,
            TimeoutError,
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            BotoCoreError,
        ):
            raise fail(ErrorCategory.TIMEOUT, "PLATFORM_AUTHENTICATION_UNAVAILABLE") from None

    def _signed(self, request: AuthorizationRequest) -> tuple[bytes, dict[str, str]]:
        # Refreshable workload credentials; no permanent/session secret in run records.
        session: Any = Session()
        credentials = session.get_credentials()
        if credentials is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORKLOAD_CREDENTIALS_REQUIRED")
        body = json.dumps(
            {
                "schema_version": "pii-authorization-v0.1",
                "action": request.action,
                "principal": {
                    "subject_id": request.principal.user_id,
                    "tenant_id": request.principal.tenant_id,
                },
            },
            separators=(",", ":"),
        ).encode("utf-8")
        aws_request = AWSRequest(
            method="POST",
            url=self.base_url + "/internal/authorization/pii-v0.1",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        SigV4Auth(credentials.get_frozen_credentials(), "execute-api", self.region).add_auth(
            aws_request
        )
        return body, dict(aws_request.headers.items())

    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision:
        diagnostic = _AuthorizationAttempt(
            action=request.action
            if re.fullmatch(r"[a-z][a-z0-9_.]{0,95}", request.action)
            else "unsupported",
            resource_fingerprint=hashlib.sha256(request.resource_ref.encode()).hexdigest(),
            correlation_id=uuid4().hex,
        )
        token = _authorization_attempt.set(diagnostic)
        try:
            response = await self._request(request=request)
            diagnostic.stage = "response_validation"
            if response.status_code in {401, 403}:
                try:
                    denied = AuthorizationDecision.model_validate(response.json())
                    if denied.allowed or denied.policy_version != "pii-authorization-v0.1":
                        raise ValueError("invalid denial")
                except (ValueError, KeyError, TypeError):
                    raise fail(
                        ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_DENIED"
                    ) from None
                return denied
            decision = AuthorizationDecision.model_validate(response.json())
            if decision.policy_version != "pii-authorization-v0.1":
                raise ValueError("unknown platform policy")
            if response.status_code != 200 and decision.allowed:
                raise ValueError("invalid authorization response")
            return decision
        except PortError as denied_error:
            raise PortError(
                denied_error.error.model_copy(update={"authorization": diagnostic.diagnostics()})
            ) from None
        except (
            _IAMUnavailable,
            TimeoutError,
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            BotoCoreError,
        ) as cause:
            if isinstance(cause, TimeoutError):
                diagnostic.stage = "deadline"
            error = fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE")
            raise PortError(
                error.error.model_copy(update={"authorization": diagnostic.diagnostics()})
            ) from None
        finally:
            _authorization_attempt.reset(token)
