"""A fixed bounded Runtime tool batch, not a research orchestrator or new ledger."""

import asyncio

from pib.core.errors import ErrorCategory
from pib.runtime.policy import fail
from pib.runtime.tool import PreparedTool, RuntimeTool
from pib.tools.models import ToolRequest, ToolResponse


async def execute_tool_batch(
    entries: tuple[tuple[RuntimeTool, ToolRequest], ...],
) -> tuple[ToolResponse | BaseException, ...]:
    if not 2 <= len(entries) <= 3:
        raise ValueError("tool batch requires two or three explicit operations")
    authority = entries[0][0]
    if any(
        tool.agent_run_id != authority.agent_run_id
        or tool.principal != authority.principal
        or tool.versions != authority.versions
        or tool.repository is not authority.repository
        for tool, _ in entries
    ):
        raise ValueError("tool batch cannot split run authority or aggregate reservation")
    requests = tuple(request for _, request in entries)
    refs = tuple(request.operation_ref for request in requests)
    batch_ref = requests[0].batch_ref
    if (
        not batch_ref
        or len(set(refs)) != len(refs)
        or any(
            request.batch_ref != batch_ref or request.batch_operation_refs != refs
            for request in requests
        )
    ):
        raise ValueError("tool batch requires the same fixed ordered operation set")
    prepared: list[tuple[RuntimeTool, PreparedTool]] = []
    try:
        for tool, request in entries:
            prepared.append((tool, await tool.prepare(request)))
    except BaseException:
        # None of these members has dispatched. Preserve failed/cancelled preparation
        # evidence; never touch an unrelated existing STARTED/ambiguous operation.
        for tool, item in prepared:
            await tool.abort_prepared(item)
        raise
    # All independent rights/IAM/limits and aggregate reservations now precede I/O.
    # Always await every admitted member so a failing sibling cannot erase a receipt.
    results = await asyncio.gather(
        *(tool.dispatch(item) for tool, item in prepared), return_exceptions=True
    )
    if len(results) != len(entries):
        raise fail(ErrorCategory.INVALID_OPERATION, "TOOL_BATCH_RECEIPT_INCOMPLETE")
    return tuple(results)
