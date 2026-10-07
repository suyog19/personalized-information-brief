import asyncio
import json
from typing import Any

import httpx
from botocore.auth import SigV4Auth  # type: ignore[import-untyped]
from botocore.awsrequest import AWSRequest  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError  # type: ignore[import-untyped]
from botocore.session import Session  # type: ignore[import-untyped]

from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.runtime.policy import fail


class PlatformIAM:
    """No allow-all default. Session credentials never enter durable PII state."""

    def __init__(self, base_url: str, region: str, *, timeout_seconds: int = 10) -> None:
        if not base_url.startswith("https://"):
            raise ValueError("platform IAM requires HTTPS")
        self.base_url = base_url.rstrip("/")
        self.region = region
        self.timeout_seconds = timeout_seconds

    async def authenticate(self, bearer_token: str) -> Principal:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.get(
                    self.base_url + "/me",
                    headers={
                        "Authorization": "Bearer " + bearer_token,
                    },
                )
            response.raise_for_status()
            user = response.json()["user"]
            if user["status"] != "ACTIVE" or "USER" not in user["roles"]:
                raise ValueError("ineligible")
            return Principal(user_id=user["userId"], tenant_id=None)
        except (httpx.HTTPError, ValueError, KeyError, TypeError, BotoCoreError):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHENTICATION_DENIED"
            ) from None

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
        try:
            body, headers = await asyncio.to_thread(self._signed, request)
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    self.base_url + "/internal/authorization/pii-v0.1",
                    content=body,
                    headers=headers,
                )
            decision = AuthorizationDecision.model_validate(response.json())
            if decision.policy_version != "pii-authorization-v0.1":
                raise ValueError("unknown platform policy")
            if response.status_code != 200 and decision.allowed:
                raise ValueError("invalid authorization response")
            return decision
        except (httpx.HTTPError, ValueError, KeyError, TypeError, BotoCoreError):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE"
            ) from None
