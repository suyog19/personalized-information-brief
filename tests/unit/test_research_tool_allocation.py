"""Versioned quotas keep initial capacity distinct from review-bound acquisition."""

import pytest

from pib.bootstrap.research_execution import research_versions
from pib.persistence.research_execution import ResearchProgram, ResearchToolAllocation
from tests.integration.test_integrated_research_storage import program


def test_allocation_requires_exact_global_limit_and_is_pinned():
    original = program()
    before = original.model_dump_json()
    allocation = ResearchToolAllocation(initial_tool_calls=4, recovery_tool_calls=2)
    body = original.model_dump(mode="json")
    body["tool_allocation"] = allocation.model_dump(mode="json")
    body["limits"]["max_tool_calls"] = 5
    with pytest.raises(ValueError, match="global tool limit"):
        ResearchProgram.model_validate(body)
    body["limits"]["max_tool_calls"] = 6
    revised = ResearchProgram.model_validate(body)
    assert (
        research_versions(revised).capability_versions["research-tool-allocation"]
        == allocation.version
    )
    assert "research-tool-allocation" not in research_versions(original).capability_versions
    assert original.model_dump_json() == before and "tool_allocation" not in original.model_dump(
        mode="json"
    )


@pytest.mark.parametrize("initial,recovery", [(True, 2), (0, 2), (4, 0), (4, 4)])
def test_invalid_tool_phases_refuse(initial, recovery):
    with pytest.raises(ValueError):
        ResearchToolAllocation(initial_tool_calls=initial, recovery_tool_calls=recovery)
