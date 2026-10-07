"""Evidence validity is deterministic, including non-failing grader verdicts."""

import asyncio

import pytest

from pib.evaluation.graders.semantic import grade, resolve_reference, validate_grading
from pib.evaluation.models import Criterion, EvidenceRef, GraderResponse, SemanticJudgment
from pib.model.models import ModelResponse

SOURCES = {
    "SCENARIO": {"must_preserve": [], "must_not_infer": []},
    "AGENT_OUTPUT": {"decision": {"action": "PROPOSE_INTENT"}, "items": ["text"]},
}


@pytest.mark.parametrize(
    "path",
    [
        "/decision/clarification_count",
        "/items/-1",
        "/items/00",
        "/items/+0",
        "/items/1",
        "/items/-",
        "/items/0/0",
        "/decision/~2",
        "/decision/~",
    ],
)
def test_invalid_paths_rejected(path):
    with pytest.raises((ValueError, KeyError, IndexError)):
        resolve_reference(EvidenceRef(source="AGENT_OUTPUT", reference=path), SOURCES)


def test_valid_escaped_keys_array_and_root_convention():
    sources = {"AGENT_OUTPUT": {"a/b": {"~key": [None, "exact"]}}}
    assert (
        resolve_reference(
            EvidenceRef(source="AGENT_OUTPUT", reference="/a~1b/~0key/1", excerpt="exact"),
            sources,
        )
        == "exact"
    )
    assert resolve_reference(EvidenceRef(source="AGENT_OUTPUT", reference="/"), sources)


@pytest.mark.parametrize("verdict", ["PASS", "NOT_APPLICABLE", "UNCERTAIN"])
def test_nonexistent_reference_invalidates_all_verdicts(verdict):
    response = GraderResponse(
        judgment=SemanticJudgment(
            criterion=Criterion.CLARIFICATION_TARGET_QUALITY,
            judgment=verdict,
            material=False,
            reason="No question",
            evidence=(
                EvidenceRef(source="AGENT_OUTPUT", reference="/decision/clarification_count"),
            ),
        )
    )
    with pytest.raises(ValueError, match="invalid observable"):
        validate_grading(response, Criterion.CLARIFICATION_TARGET_QUALITY, SOURCES)


def test_invalid_citation_becomes_uncertain_without_retry():
    class Model:
        def __init__(self):
            self.calls = 0

        async def generate(self, request, output_type):
            import json

            self.calls += 1
            criterion = json.loads(request.input_json)["criterion"]
            return ModelResponse(
                provider="test",
                model="test",
                output={
                    "judgment": {
                        "criterion": criterion,
                        "judgment": "PASS",
                        "material": False,
                        "reason": "test",
                        "evidence": [
                            {"source": "AGENT_OUTPUT", "reference": "/decision/clarification_count"}
                        ],
                    },
                },
            )

    model = Model()
    results, calls, notes = asyncio.run(grade(model, SOURCES, "test", "test"))
    assert model.calls == len(Criterion) == len(calls)
    assert len(notes) == len(Criterion)
    assert all(r.judgment.judgment == "UNCERTAIN" for r in results)
