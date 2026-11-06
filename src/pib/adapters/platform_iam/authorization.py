import asyncio
import hashlib
import json
import math
import os
import re
import threading
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from uuid import uuid4

import httpx
from botocore.auth import SigV4Auth  # type: ignore[import-untyped]
from botocore.awsrequest import AWSRequest  # type: ignore[import-untyped]
from botocore.config import Config  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]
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
    retry_after_seconds: float | None = None
    response_kind: str = "UNKNOWN"
    service_error_type: str | None = None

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
        self._credential_lock = threading.Lock()
        self._credential_session: Any = None
        self._credentials: Any = None
        self._cloud_workload = os.environ.get("PIB_CLOUD_WORKLOAD") == "1"

    @staticmethod
    def _server_wait(response: httpx.Response | None) -> float:
        value = response.headers.get("retry-after", "") if response is not None else ""
        try:
            requested = float(value)
        except ValueError:
            try:
                requested = (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()
            except (ValueError, TypeError):
                return 0
        return max(0, requested) if math.isfinite(requested) else 0

    @staticmethod
    def _retry_delay(attempt: int, response: httpx.Response | None) -> float:
        requested = PlatformIAM._server_wait(response)
        if requested > 30:
            # Never query before the server minimum; defer to bounded Runtime.
            raise _IAMUnavailable
        return max(float(2**attempt), requested)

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
                    diagnostic.retry_after_seconds = None
                    diagnostic.response_kind = "UNKNOWN"
                    diagnostic.service_error_type = None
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
                    if diagnostic is not None:
                        diagnostic.response_kind = "TRANSIENT"
                    if attempt == 2:
                        raise _IAMUnavailable from None
                else:
                    if diagnostic is not None:
                        diagnostic.stage = "http"
                        diagnostic.http_status = response.status_code
                        request_id = response.headers.get(
                            "x-amzn-requestid", response.headers.get("apigw-requestid", "")
                        )
                        if re.fullmatch(
                            r"(?:[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}|[A-Za-z0-9+/]{10,64}={1,2})",
                            request_id,
                        ):
                            diagnostic.server_request_id = request_id
                        retry_after = self._server_wait(response)
                        if retry_after <= 86400:
                            diagnostic.retry_after_seconds = retry_after
                        # Only transport classification, never an authorization grant.
                        kind = response.headers.get("x-amzn-errortype", "").split(":")[0]
                        if kind in {
                            "TooManyRequestsException",
                            "ThrottlingException",
                            "LimitExceededException",
                            "QuotaExceededException",
                        }:
                            diagnostic.service_error_type = kind
                        if kind in {"LimitExceededException", "QuotaExceededException"}:
                            diagnostic.response_kind = "QUOTA"
                        elif response.status_code in {401, 403}:
                            diagnostic.response_kind = "ACCESS"
                        elif response.status_code in {500, 502, 503, 504} or (
                            response.status_code == 429
                            and kind in {"TooManyRequestsException", "ThrottlingException"}
                        ):
                            diagnostic.response_kind = "TRANSIENT"
                        if retry_after > 86400:
                            diagnostic.response_kind = "UNKNOWN"
                    if response.status_code not in {429, 500, 502, 503, 504}:
                        return response
                    if diagnostic is not None and diagnostic.response_kind == "QUOTA":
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
                                if diagnostic is not None:
                                    diagnostic.response_kind = "ACCESS"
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
            roles = user["roles"]
            if not isinstance(roles, list) or any(not isinstance(r, str) for r in roles):
                raise ValueError("invalid authenticated role claims")
            if user["status"] != "ACTIVE" or "USER" not in roles:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHENTICATION_DENIED")
            return Principal(
                user_id=user["userId"],
                tenant_id=None,
                roles=tuple(r for r in roles if r == "ADMIN"),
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
        with self._credential_lock:
            if self._credentials is None:
                if self._cloud_workload:
                    from pib.adapters.platform_iam.workload_credentials import (
                        validate_workload_configuration,
                    )

                    validate_workload_configuration()
                session: Any = Session()
                if self._cloud_workload:
                    session.set_default_client_config(
                        Config(
                            connect_timeout=3,
                            read_timeout=5,
                            retries={"total_max_attempts": 2, "mode": "standard"},
                        )
                    )
                credentials = session.get_credentials()
                if credentials is None or (
                    self._cloud_workload and credentials.method != "assume-role"
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORKLOAD_CREDENTIALS_REQUIRED")
                self._credential_session = session
                self._credentials = credentials
            credentials = self._credentials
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
            ClientError,
        ) as cause:
            if isinstance(cause, TimeoutError):
                diagnostic.stage = "deadline"
            error = fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE")
            raise PortError(
                error.error.model_copy(update={"authorization": diagnostic.diagnostics()})
            ) from None
        finally:
            _authorization_attempt.reset(token)
