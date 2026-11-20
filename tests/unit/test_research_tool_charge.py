"""Known over-tariff charges reach durable accounting without admitting content."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision
from pib.runtime.policy import fail
from pib.runtime.tool import RuntimeTool
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from tests.presentation_support import OWNER, run
from tests.unit.test_research_dialogue_execution import fixture


def test_known_changed_tariff_is_charged_failed_with_no_content_or_retry(monkeypatch):
    async def exercise():
        _, launch, *_ = fixture(monkeypatch)
        repository = SimpleNamespace(
            begin_operation=AsyncMock(side_effect=lambda _, operation: operation),
            finish_operation=AsyncMock(),
        )
        sessions = SimpleNamespace(
            reserve=AsyncMock(),
            settle=AsyncMock(
                side_effect=fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_TARIFF_EXCEEDED")
            ),
            event=AsyncMock(),
        )
        gate = SimpleNamespace(check=AsyncMock())
        provider = SimpleNamespace(
            execute=AsyncMock(
                return_value=ToolResponse(
                    content={"unapproved": "must not persist"},
                    cost_usd=1,
                )
            )
        )
        tool = RuntimeTool(
            provider=provider,
            repository=ResearchBudgetOperations(repository, sessions, launch, gate),
            authorization=SimpleNamespace(
                authorize=AsyncMock(
                    return_value=AuthorizationDecision(
                        allowed=True,
                        policy_version="fixture",
                        reason_code="fixture",
                    )
                )
            ),
            gate=gate,
            principal=OWNER,
            agent_run_id=launch.start.agent_run_id,
            versions=launch.start.versions,
            policy=ToolPolicy(max_cost_usd=0.007, timeout_seconds=1),
            telemetry=SimpleNamespace(emit=lambda _: None),
        )
        with pytest.raises(PortError, match="RESEARCH_TARIFF_EXCEEDED"):
            await tool.execute(
                ToolRequest(
                    operation_ref="tool:known-charge",
                    tool_name="research.search",
                    tool_version="v0.1",
                    arguments={"query": "public need"},
                )
            )
        provider.execute.assert_awaited_once()
        saved = repository.finish_operation.call_args.args[1]
        usage = repository.finish_operation.call_args.args[2]
        assert saved.status == "FAILED" and saved.result is None
        assert saved.error_code == "TOOL_TARIFF_EXCEEDED"
        assert usage["cost_usd"] == 1
        sessions.settle.assert_awaited_once_with(OWNER, launch, "tool:known-charge", 1)

    run(exercise())


@pytest.mark.parametrize(
    "cause,category,code",
    [
        (
            fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_RIGHTS_REVOKED"),
            ErrorCategory.AUTHORIZATION_DENIED,
            "TOOL_RESPONSE_REVOKED",
        ),
        (fail(ErrorCategory.TIMEOUT, "IAM_DEADLINE"), ErrorCategory.TIMEOUT, "IAM_DEADLINE"),
        (
            TimeoutError("private network detail"),
            ErrorCategory.TIMEOUT,
            "TOOL_RESPONSE_REVALIDATION_TIMEOUT",
        ),
        (
            ValueError("private response detail"),
            ErrorCategory.INVALID_OPERATION,
            "TOOL_RESPONSE_REVALIDATION_UNCONFIRMED",
        ),
    ],
)
def test_revalidation_failures_keep_cause_and_cost_without_releasing_content(
    monkeypatch, cause, category, code
):
    async def exercise():
        _, launch, *_ = fixture(monkeypatch)
        repository = SimpleNamespace(
            begin_operation=AsyncMock(side_effect=lambda _, operation: operation),
            finish_operation=AsyncMock(),
        )
        provider = SimpleNamespace(
            execute=AsyncMock(
                return_value=ToolResponse(content={"private": "not validated"}, cost_usd=0.004)
            )
        )
        tool = RuntimeTool(
            provider=provider,
            repository=repository,
            authorization=SimpleNamespace(
                authorize=AsyncMock(
                    return_value=AuthorizationDecision(
                        allowed=True, policy_version="fixture", reason_code="fixture"
                    )
                )
            ),
            gate=SimpleNamespace(check=AsyncMock()),
            principal=OWNER,
            agent_run_id=launch.start.agent_run_id,
            versions=launch.start.versions,
            policy=ToolPolicy(max_cost_usd=0.007, timeout_seconds=1),
            telemetry=SimpleNamespace(emit=lambda _: None),
            revalidate=AsyncMock(side_effect=cause),
        )
        with pytest.raises(PortError) as caught:
            await tool.execute(
                ToolRequest(
                    operation_ref="tool:revalidation",
                    tool_name="research.inspect",
                    tool_version="v0.1",
                    arguments={"url": "https://example.com/"},
                )
            )
        assert caught.value.error.category == category
        assert caught.value.error.code == code
        assert caught.value.error.operation_ref == "tool:revalidation"
        provider.execute.assert_awaited_once()
        repository.finish_operation.assert_awaited_once()
        saved = repository.finish_operation.call_args.args[1]
        assert saved.status == "FAILED" and saved.result is None
        assert saved.error == caught.value.error
        if isinstance(cause, PortError):
            assert saved.attribution["revalidation_error_code"] == cause.error.code
        assert "private" not in saved.model_dump_json()
        assert repository.finish_operation.call_args.args[2]["cost_usd"] == 0.004

    run(exercise())
