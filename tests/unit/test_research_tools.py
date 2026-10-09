"""Bounded tool contracts and authorization gates, without any provider calls."""

import asyncio

import pytest
from pydantic import ValidationError

from pib.application.research import ResearchOperationGate
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.policy import fail
from pib.runtime.tool import tool_operation_ref
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse


@pytest.mark.parametrize(
    "changes",
    [
        {"operation_ref": " "},
        {"tool_name": ""},
        {"tool_version": "x" * 65},
        {"information_boundary": "USER_PRIVATE"},
        {"owner": "foreign"},
        {"arguments": {"query": "x" * 65536}},
    ],
)
def test_invalid_tool_envelope_is_rejected(changes):
    with pytest.raises(ValidationError):
        ToolRequest.model_validate(
            {
                "operation_ref": "tool:1",
                "tool_name": "search",
                "tool_version": "v1",
                "arguments": {},
                **changes,
            }
        )


@pytest.mark.parametrize("cost", [-1, float("inf"), float("nan")])
def test_unbounded_response_cost_is_rejected(cost):
    with pytest.raises(ValidationError):
        ToolResponse(content={}, cost_usd=cost)


def test_oversized_tool_response_is_rejected():
    with pytest.raises(ValidationError, match="bounded tool response"):
        ToolResponse(content={"raw": "x" * 65536}, cost_usd=0)


@pytest.mark.parametrize("timeout", [0, -1, 121, float("inf")])
def test_tool_timeout_must_be_positive_and_bounded(timeout):
    with pytest.raises(ValidationError):
        ToolPolicy(max_cost_usd=0, timeout_seconds=timeout)


def test_operation_identity_uses_logical_action_and_rejects_empty_refs():
    assert tool_operation_ref("step:1", "action:1") == tool_operation_ref("step:1", "action:1")
    assert tool_operation_ref("step:1", "action:1") != tool_operation_ref("step:1", "action:2")
    with pytest.raises(ValueError):
        tool_operation_ref("step:1", " ")


@pytest.mark.parametrize("outage", [False, True])
def test_research_gate_never_loads_resource_on_denial_or_outage(outage):
    class Repository:
        async def require_live(self, *args):
            raise AssertionError("must not load resource")

    class Policy:
        async def authorize(self, request):
            assert request.principal == Principal(user_id="owner")
            assert request.action == "pii.research.execute" and request.resource_ref == "research:1"
            if outage:
                raise fail(ErrorCategory.TIMEOUT, "IAM_OUTAGE")
            return AuthorizationDecision(allowed=False, policy_version="test", reason_code="DENIED")

    with pytest.raises(PortError):
        asyncio.run(
            ResearchOperationGate(
                Repository(), Policy(), Principal(user_id="owner"), "research:1", "runtime:1"
            ).check()
        )
