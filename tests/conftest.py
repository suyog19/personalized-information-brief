"""Stable capability-test metadata for pytest/JUnit reporting.

Only explicitly tagged tests receive PII quality IDs. The existing test suite,
evaluation machinery, and fixtures otherwise remain unchanged.
"""

from __future__ import annotations

import re

import pytest

_CASE = re.compile(r"^([A-Z]{3}-[0-9]{2})-TC-[0-9]{3}$")
_BEHAVIOR = re.compile(r"^[A-Z]{3}-[0-9]{2}-B[0-9]{2}$")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    owners: dict[str, str] = {}
    for item in items:
        marker = item.get_closest_marker("pii_case")
        if marker is None:
            continue
        if len(marker.args) != 1 or set(marker.kwargs) != {"behavior"}:
            raise pytest.UsageError("pii_case requires one ID and behavior=<behavior ID>")
        case_id, behavior_id = marker.args[0], marker.kwargs["behavior"]
        if not isinstance(case_id, str) or not (match := _CASE.fullmatch(case_id)):
            raise pytest.UsageError("Invalid pii_case ID")
        if not isinstance(behavior_id, str) or not _BEHAVIOR.fullmatch(behavior_id):
            raise pytest.UsageError("Invalid pii_case behavior ID")
        if match.group(1) != behavior_id.rsplit("-B", 1)[0]:
            raise pytest.UsageError("pii_case and behavior must belong to same capability")
        # A logical test case may have many parametrized invocations, but may not
        # quietly label two unrelated test functions as one test case.
        function = item.nodeid.split("[", 1)[0]
        previous = owners.setdefault(case_id, function)
        if previous != function:
            raise pytest.UsageError("pii_case ID duplicated across functions: " + case_id)
        for key, value in (
            ("pii_case_id", case_id),
            ("pii_behavior_id", behavior_id),
            ("pii_capability_id", match.group(1)),
            ("pii_nodeid", item.nodeid),
        ):
            item.user_properties.append((key, value))
