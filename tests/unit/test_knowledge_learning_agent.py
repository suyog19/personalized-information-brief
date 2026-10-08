"""Wire/authority tests with fixed output; these do not measure semantic quality."""

import asyncio
from dataclasses import replace

import pytest
from jsonschema import Draft202012Validator

from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.application.user_knowledge_learning import LearningCoordinator, LearningSignal
from pib.application.user_understanding import UserUnderstandingService
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.user_knowledge import InMemoryUserKnowledgeRepository, Narrative
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import structured_schema


def output(operation="CREATE", review="PASS"):
    affected = [] if operation == "CREATE" else [{"id": "a", "version": 1}]
    if operation == "MERGE":
        affected.append({"id": "b", "version": 2})
    narrative = {
        "prose": "Qualified synthetic context",
        "basis": "EXPLICIT",
        "applicability": "Within the stated scope",
        "evidence_refs": ["e"],
    }
    return {
        "assessment": "USEFUL_CHANGE",
        "changes": [
            {
                "operation": operation,
                "affected_refs": affected,
                "proposed_narratives": []
                if operation == "RETIRE"
                else [narrative, dict(narrative)]
                if operation == "SPLIT"
                else [narrative],
                "supporting_evidence_refs": ["e"],
                "rationale": "NEW_EVIDENCE",
            }
        ],
        "semantic_review": {
            "outcome": review,
            "evidence_grounded": True,
            "meaning_preserved": True,
            "scope_preserved": True,
            "uncertainty_preserved": True,
            "privacy_permitted": True,
            "findings": ["NO_DEFECT"],
        },
    }


class FixedModel:
    def __init__(self, value):
        self.value, self.calls = value, 0

    async def generate(self, request, output_type):
        self.calls += 1
        self.request = request
        assert output_type is LearningResponse
        return ModelResponse(output=self.value, provider="fixed", model="fixed", usage=ModelUsage())


def signal():
    return LearningSignal(
        "event",
        ("e",),
        "IMMEDIATE",
        1,
        ("Synthetic evidence",),
        (
            Narrative("a", 1, "A", evidence_refs=("old-a",)),
            Narrative("b", 2, "B", evidence_refs=("old-b",)),
        ),
    )


@pytest.mark.parametrize("operation", ["CREATE", "REFINE", "MERGE", "SPLIT", "RETIRE"])
def test_single_call_maps_all_operations_with_platform_identities(operation):
    model = FixedModel(output(operation))
    agent = KnowledgeLearningAgent(model)
    p = Principal(user_id="owner", tenant_id="tenant")
    first = asyncio.run(agent.evaluate(p, signal()))
    assert model.calls == 1 and first[0].operation == operation
    second = asyncio.run(agent.evaluate(p, signal()))
    assert first == second  # Replay-stable allocated identities.
    assert "owner" not in model.request.input_json
    if operation == "REFINE":
        assert first[0].narrative_id == "a"
    if operation == "SPLIT":
        assert first[0].narrative_id != first[0].additional_narratives[0].id


@pytest.mark.parametrize(
    "defect",
    [
        "evidence",
        "version",
        "reference",
        "identity",
        "operation",
        "shape",
        "overlap",
        "extra",
        "other-narrative-evidence",
    ],
)
def test_rejects_untrusted_wire_references_and_invalid_batch(defect):
    value = output("REFINE")
    change = value["changes"][0]
    if defect == "evidence":
        change["supporting_evidence_refs"] = ["invented"]
    elif defect == "version":
        change["affected_refs"][0]["version"] = 999
    elif defect == "reference":
        change["affected_refs"][0]["id"] = "foreign"
    elif defect == "identity":
        change["proposed_narratives"][0]["id"] = "invented"
    elif defect == "operation":
        change["operation"] = "DELETE"
    elif defect == "shape":
        change["proposed_narratives"] = []
    elif defect == "overlap":
        value["changes"].append(change)
    elif defect == "extra":
        value["owner"] = "foreign"
    else:
        change["proposed_narratives"][0]["evidence_refs"] = ["old-b"]
    with pytest.raises(PortError):
        asyncio.run(
            KnowledgeLearningAgent(FixedModel(value)).evaluate(Principal(user_id="owner"), signal())
        )


@pytest.mark.parametrize("review", ["REJECT", "REVISE", "PASS"])
def test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged(review):
    async def exercise():
        p = Principal(user_id="owner")
        repo = InMemoryUserKnowledgeRepository()
        await repo.set_controls(p, learning=True, personalization=True)
        value = output(review=review)
        value["semantic_review"]["uncertainty_preserved"] = False
        model = FixedModel(value)
        agent = KnowledgeLearningAgent(model)
        proposals = await agent.evaluate(p, signal())
        assert proposals[0].prose == "" and not proposals[0].additional_narratives
        result = await LearningCoordinator(UserUnderstandingService(repo), agent).execute(
            p, signal()
        )
        assert result == (
            "FIDELITY_REVISION_REQUIRED" if review == "REVISE" else "FIDELITY_REJECTED"
        )
        assert await repo.list_active(p) == ()

    asyncio.run(exercise())


def test_no_change_and_empty_input_are_distinct_from_failed_review():
    value = output()
    value.update(assessment="NO_CHANGE", changes=[])
    model = FixedModel(value)
    agent = KnowledgeLearningAgent(model)
    assert asyncio.run(agent.evaluate(Principal(user_id="owner"), signal())) == ()
    assert model.calls == 1
    assert (
        asyncio.run(
            agent.evaluate(
                Principal(user_id="owner"),
                replace(signal(), evidence_refs=(), sanitized_excerpts=()),
            )
        )
        == ()
    )
    assert model.calls == 1


def test_schema_and_bounded_complete_inputs():
    Draft202012Validator.check_schema(structured_schema(LearningResponse))
    Draft202012Validator(structured_schema(LearningResponse)).validate(output())
    assert "id" not in structured_schema(LearningResponse)["$defs"]["DraftNarrative"]["properties"]
    assert "A" in prepare_request(signal()).input_json
    with pytest.raises(PortError):
        prepare_request(replace(signal(), sanitized_excerpts=()))
    with pytest.raises(PortError):
        prepare_request(replace(signal(), sanitized_excerpts=("x" * 64001,)))
    with pytest.raises(PortError):
        prepare_request(replace(signal(), mode="REFLECTIVE"))


def test_mixed_batch_preserves_refine_identity_and_distinct_stable_new_ids():
    value = output("REFINE")
    value["changes"].extend(output("CREATE")["changes"])
    principal = Principal(user_id="owner", tenant_id="tenant")
    first = asyncio.run(KnowledgeLearningAgent(FixedModel(value)).evaluate(principal, signal()))
    replay = asyncio.run(KnowledgeLearningAgent(FixedModel(value)).evaluate(principal, signal()))
    assert first == replay
    assert first[0].narrative_id == "a"
    assert first[1].narrative_id not in {"a", "b"}
    other = asyncio.run(
        KnowledgeLearningAgent(FixedModel(value)).evaluate(
            Principal(user_id="other", tenant_id="tenant"), signal()
        )
    )
    assert other[1].narrative_id != first[1].narrative_id


def test_retire_and_no_change_never_allocate_identity(monkeypatch):
    def forbidden(*args):
        pytest.fail("These operations must not allocate output identities")

    monkeypatch.setattr("pib.agents.knowledge_learning.agent.uuid5", forbidden)
    principal = Principal(user_id="owner")
    retired = asyncio.run(
        KnowledgeLearningAgent(FixedModel(output("RETIRE"))).evaluate(principal, signal())
    )
    assert retired[0].narrative_id == "a"
    value = output()
    value.update(assessment="NO_CHANGE", changes=[])
    assert (
        asyncio.run(KnowledgeLearningAgent(FixedModel(value)).evaluate(principal, signal())) == ()
    )
