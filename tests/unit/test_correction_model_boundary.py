import asyncio
import json

from pib.agents.knowledge_learning.agent import (
    CORRECTION_PROMPT_VERSION,
    KnowledgeLearningAgent,
    prepare_request,
)
from pib.application.user_knowledge_learning import LearningSignal
from pib.identity.models import Principal
from pib.memory.user_knowledge import Narrative
from pib.model.models import ModelResponse, ModelUsage


def test_correction_uses_one_grounded_call_without_creating_learning_evidence():
    signal = LearningSignal(
        "owner-command",
        (),
        "CORRECTION",
        3,
        ("I prefer detailed explanations now.",),
        (Narrative("n", 1, "May prefer concise explanations.", "INFERRED"),),
    )
    request = prepare_request(signal)
    assert request.prompt_version == CORRECTION_PROMPT_VERSION
    value = json.loads(request.input_json)
    assert value["evidence"] == [
        {"ref": "owner-correction", "excerpt": signal.sanitized_excerpts[0]}
    ]

    class Model:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            output = output_type.model_validate(
                {
                    "assessment": "USEFUL_CHANGE",
                    "changes": [
                        {
                            "operation": "REFINE",
                            "affected_refs": [{"id": "n", "version": 1}],
                            "proposed_narratives": [
                                {
                                    "prose": "Prefers detailed explanations.",
                                    "basis": "EXPLICIT",
                                    "applicability": "",
                                    "evidence_refs": ["owner-correction"],
                                }
                            ],
                            "supporting_evidence_refs": ["owner-correction"],
                            "rationale": "EXPLICIT_CONTEXT",
                        }
                    ],
                    "semantic_review": {
                        "outcome": "PASS",
                        "evidence_grounded": True,
                        "meaning_preserved": True,
                        "scope_preserved": True,
                        "uncertainty_preserved": True,
                        "privacy_permitted": True,
                        "findings": ["NO_DEFECT"],
                    },
                }
            )
            return ModelResponse(
                output=output.model_dump(mode="json"),
                provider="test",
                model="test",
                usage=ModelUsage(),
            )

    model = Model()
    proposals = asyncio.run(
        KnowledgeLearningAgent(model).evaluate(Principal(user_id="owner"), signal)
    )
    assert model.calls == 1
    assert proposals[0].evidence_refs == ()
    assert proposals[0].affected[0].id == "n"
