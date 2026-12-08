"""Versioned retry credit for failed page reads inside the existing tool limit.

A page read that ends DENIED or UNAVAILABLE (robots refusal, unreachable page,
oversized file) still consumes a Runtime tool call: the Runtime counts calls
before their outcome is known. Under this optional version such a failure
stops counting against the ordinary investigation quota and instead draws on
the recovery quota, never beyond it. The global Runtime ``max_tool_calls``,
financial reservations and source policy are unchanged.

The version is admitted only where ordinary evidence-gap recovery cannot use
the recovery quota (the Academic Demo correction profile, whose
``research-sequence-feasibility`` declines it, without review acquisition).
"""

import os
from collections.abc import Mapping
from typing import Any

from pib.tools.research import SourceToolStatus

INSPECTION_RETRY = "research-inspection-retry-allowance"
INSPECTION_RETRY_VERSION = "v0.1"
INSPECTION_RETRY_ENV = "PIB_RESEARCH_INSPECTION_RETRY_ALLOWANCE"
FAILED_INSPECTIONS = "failed_inspection_calls"
RETRYABLE_STATUSES = frozenset({SourceToolStatus.DENIED, SourceToolStatus.UNAVAILABLE})


def inspection_retry_requested() -> bool:
    return os.environ.get(INSPECTION_RETRY_ENV) == "1"


def retry_credit(state: Mapping[str, Any], recovery_tool_calls: int) -> int:
    """Failed page reads moved from the ordinary quota to the recovery quota."""
    failed = state.get(FAILED_INSPECTIONS, 0)
    if type(failed) is not int or failed < 0:
        raise ValueError("failed inspection count must be a non-negative integer")
    return min(failed, recovery_tool_calls)


# A section or find phrase the agent chose was absent: the source answered, so no credit.
AGENT_LOCATOR_MISSES = frozenset({"SECTION_UNAVAILABLE"})


def record_inspection_outcome(
    state: dict[str, Any], status: SourceToolStatus, failure_category: str | None = None
) -> None:
    """Count one dispatched page read that the source failed to serve."""
    if status in RETRYABLE_STATUSES and failure_category not in AGENT_LOCATOR_MISSES:
        state[FAILED_INSPECTIONS] = int(state.get(FAILED_INSPECTIONS, 0)) + 1
