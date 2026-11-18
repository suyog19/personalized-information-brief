"""The retained Research privacy pin confers no Attention-correction capacity."""

import json

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.core.attention import AttentionReview
from pib.model.models import ModelResponse, ModelUsage
from tests.integration.test_personalized_correction_sequence import (
    PrivacyScript,
    drive,
    fixture,
)
from tests.integration.test_research_storage import run


class RejectedAttention(PrivacyScript):
    def __init__(self, database, mode):
        super().__init__(database, mode)
        self.brief_mode = "supported"
        self.attention_reviews = 0

    async def generate(self, request, output_type):
        if not issubclass(output_type, AttentionReview):
            return await super().generate(request, output_type)
        self.attention_reviews += 1
        context = json.loads(request.input_json)["full_context"]
        output = output_type(
            **(
                {"checked_qualification_refs": context["expected_qualification_refs"]}
                if "expected_qualification_refs" in context
                else {}
            ),
            verdict="REJECT",
            summary="A material communication obligation is missing.",
            checked_refs=context["expected_review_refs"],
            objections=[
                {
                    "severity": "MATERIAL",
                    "category": "OMISSION",
                    "message": "The selected communication omits a required qualification.",
                    "context_refs": [context["expected_review_refs"][0]],
                }
            ],
        )
        return ModelResponse(
            output=output.model_dump(mode="json"),
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=100, output_tokens=100),
        )


def test_privacy_pin_does_not_enable_personalized_attention_correction():
    async def exercise():
        app, research, service, owner, launch, _ = await fixture(
            model_factory=RejectedAttention,
            attention=True,
        )
        final = await drive(service, owner, launch)
        assert final.snapshot.status == "FAILED", final.snapshot.error
        events = await research.sessions.events(owner, launch.admission.run_ref)
        declined = next(e for e in events if e["kind"] == "attention.correction.declined")
        assert declined["data"]["reason"] == "ATTENTION_CORRECTION_PRIVACY_WRAPPER_CAPACITY_UNKNOWN"
        assert service.execution.model.attention_reviews == 1
        assert not any(
            r.operation_ref.endswith(":post-response:1")
            for r in service.execution.model.privacy_calls
        )
        assert not await PostgresFinalBriefs(app.database).list(
            owner, launch.admission.tracking_ref
        )

    run(exercise())
