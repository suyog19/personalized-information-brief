"""Synthetic reference generation must satisfy the unchanged privacy boundary."""

import asyncio
import hashlib

from pib.core.research import ResearchPublication
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.tools.models import ToolRequest
from tests.runtime.integrated_research_support import ResearchModel, RightsTools


def test_generated_proposal_refs_do_not_look_like_payment_data():
    # Find a generic collision in the former truncated encoding; do not embed
    # a hosted scenario/run identifier or exempt a particular evaluator answer.
    operation = next(
        f"fixture-proposal:{index}"
        for index in range(10000)
        if contains_research_secret_or_payment_data(
            {
                "proposal_ref": "outcome:"
                + hashlib.sha256(f"fixture-proposal:{index}".encode()).hexdigest()[:20]
            }
        )
    )
    value = {
        "intent": {"canonical_ref": "canonical:fixture", "version": 1},
        "observations": [{"observation_ref": "observation:fixture"}],
        "run_ref": "run:fixture",
        "observed_at": "2026-01-01T00:00:00Z",
    }
    proposal = ResearchPublication.model_validate(
        ResearchModel(None, "veto").proposal(value, operation)
    )
    payload = proposal.model_dump(mode="json")
    assert not contains_research_secret_or_payment_data(payload)
    assert not contains_research_secret_or_payment_data(
        {"proposal_ref": proposal.outcome.outcome_ref}
    )

    # This is a fixture encoding fix, not permission to hide real content.
    payload["briefing"]["summary"] = "Card 4111 1111 1111 1111"
    assert contains_research_secret_or_payment_data(payload)


def test_generated_inspection_reference_preserves_typed_hash_context(monkeypatch):
    operation = next(
        f"fixture-inspection:{index}"
        for index in range(10000)
        if contains_research_secret_or_payment_data(
            {
                "observation_ref": "source:"
                + hashlib.sha256(f"fixture-inspection:{index}".encode()).hexdigest()[:20]
            }
        )
    )

    async def unpaid_count(*args):
        pass

    monkeypatch.setattr("tests.runtime.integrated_research_support.count_call", unpaid_count)
    response = asyncio.run(
        RightsTools(None, None, "supported").execute(
            ToolRequest(
                operation_ref=operation,
                tool_name="research.inspect",
                tool_version="v0.1",
                arguments={"url": "https://source.example/measurement"},
            )
        )
    )
    assert not contains_research_secret_or_payment_data(response.model_dump(mode="json"))
    assert response.content["observation"]["observation_ref"] == (
        "source:" + hashlib.sha256(operation.encode()).hexdigest()
    )
