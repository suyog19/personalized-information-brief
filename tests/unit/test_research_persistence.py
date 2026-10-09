"""Fail-closed authorization before research retention touches persistence."""

import asyncio

import pytest

from pib.adapters.postgres.research import PostgresResearchRetention
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.policy import fail


class NoDatabase:
    def transaction(self):
        raise AssertionError("denied or unavailable authorization must not reach the database")


class Policy:
    def __init__(self, outage=False):
        self.outage = outage
        self.requests = []

    async def authorize(self, request):
        self.requests.append(request)
        if self.outage:
            raise fail(ErrorCategory.TIMEOUT, "IAM_UNAVAILABLE")
        return AuthorizationDecision(allowed=False, policy_version="test", reason_code="DENIED")


@pytest.mark.parametrize("outage", [False, True])
def test_retention_never_reaches_database_on_denial_or_iam_outage(outage):
    policy = Policy(outage)
    principal = Principal(user_id="owner", tenant_id="tenant")
    with pytest.raises(
        PortError, match="IAM_UNAVAILABLE" if outage else "RESEARCH_RETENTION_DENIED"
    ):
        asyncio.run(PostgresResearchRetention(NoDatabase(), policy).expire(principal, "operation"))
    assert len(policy.requests) == 1
    assert policy.requests[0].principal == principal
    assert policy.requests[0].action == "pii.evidence.expire"
    assert policy.requests[0].resource_ref == "evidence:owner"


@pytest.mark.parametrize("operation", ["", "   ", "x" * 257])
def test_retention_rejects_invalid_operation_before_authorization(operation):
    policy = Policy()
    with pytest.raises(ValueError, match="bounded operation reference"):
        asyncio.run(
            PostgresResearchRetention(NoDatabase(), policy).expire(
                Principal(user_id="owner"), operation
            )
        )
    assert not policy.requests
