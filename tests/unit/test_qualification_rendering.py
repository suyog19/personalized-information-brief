"""Explicit qualification identity plus independent semantic veto, not semantic-quality evidence."""

import asyncio
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.brief_qualifications import catalog
from pib.core.final_brief import (
    FinalBriefContent,
    QualificationRendering,
    QualifiedBriefContent,
    RenderingResponse,
    validate_composition,
    validate_content,
)
from pib.model.schema import schema_hash
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel, fixture


def case():
    input, content = fixture()
    old = "The original source supports this finding only for the sampled population."
    input = input.model_copy(update={"review_caveats": (old,)})
    content = content.model_copy(update={"limitations": (*content.limitations, old)})
    q = next(q for q in catalog(input) if q.text == old)
    new = "The result applies to the studied sample; wider applicability is unverified."
    rendered = QualifiedBriefContent(
        content=content.model_copy(
            update={
                "limitations": tuple(new if t == old else t for t in content.limitations),
            }
        ),
        qualification_renderings=(
            QualificationRendering(qualification_ref=q.qualification_ref, text=new),
        ),
    )
    return input, content, rendered, old


def test_explicit_paraphrase_still_requires_independent_fidelity_and_rights():
    input, _, rendered, old = case()
    model = ScriptedModel([rendered.model_dump(mode="json"), ACCEPT])
    result = asyncio.run(
        BriefComposer(model, qualification_rendering=True).compose(
            input,
            operation_ref="qualified",
            now=lambda: input.outcome.evaluated_at,
            restricted_source_passages=(old,),
        )
    )
    assert validate_composition(input, result) == rendered.content
    assert result.fidelity_version == "brief-fidelity-v0.14"
    assert json.loads(model.requests[1].input_json)["qualification_catalog"]
    assert "semantic equivalence" in model.requests[1].instructions
    assert len(model.requests) == 2


@pytest.mark.parametrize("mode", ["foreign", "duplicate", "missing_text", "unmapped"])
def test_no_silent_qualification_loss_or_foreign_mapping(mode):
    input, _, rendered, _ = case()
    mapping = rendered.qualification_renderings[0]
    if mode == "foreign":
        rendered = rendered.model_copy(
            update={
                "qualification_renderings": (
                    mapping.model_copy(update={"qualification_ref": "foreign"}),
                )
            }
        )
    elif mode == "duplicate":
        rendered = rendered.model_copy(update={"qualification_renderings": (mapping, mapping)})
    elif mode == "missing_text":
        rendered = rendered.model_copy(
            update={"content": rendered.content.model_copy(update={"limitations": ()})}
        )
    else:
        rendered = rendered.model_copy(update={"qualification_renderings": ()})
    with pytest.raises(ValueError):
        validate_content(
            input,
            rendered.content,
            qualification_rendering=True,
            renderings=rendered.qualification_renderings,
        )


def test_legacy_and_material_fidelity_veto_remain_binding():
    input, _, rendered, _ = case()
    with pytest.raises(ValueError, match="versioned"):
        validate_content(input, rendered.content, renderings=rendered.qualification_renderings)
    reject = {
        "verdict": "REJECT",
        "summary": "Qualification changed meaning",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "CERTAINTY",
                "message": "Negation was lost",
                "context_refs": [rendered.qualification_renderings[0].qualification_ref],
            }
        ],
    }
    model = ScriptedModel([rendered.model_dump(mode="json"), reject] * 2)
    result = asyncio.run(
        BriefComposer(model, qualification_rendering=True).compose(
            input,
            operation_ref="veto",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert result.disposition == "WITHHELD"
    assert len(result.attempts) == 2
    with pytest.raises(ValueError):
        validate_composition(input, result)


def test_existing_legacy_compose_receipt_replays_without_provider_dispatch():
    from tests.unit.test_guarded_model_accounting import build
    from pib.model.models import ModelResponse, ModelUsage

    async def exercise():
        gateway, request, provider, operations, _ = build()
        _, content = fixture()
        provider.generate.return_value = ModelResponse(
            output=content.model_dump(mode="json"),
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=5, cost_usd=0.03),
        )
        request = request.model_copy(update={"output_schema_version": "final-brief-content-v0.1"})
        first = await gateway.generate(request, FinalBriefContent)
        receipt = operations.record.model_dump_json()
        provider.generate.side_effect = AssertionError("Legacy replay must not redispatch")
        second = await gateway.generate(request, FinalBriefContent)
        assert first.output == second.output
        assert operations.record.model_dump_json() == receipt
        assert provider.generate.await_count == 1

    asyncio.run(exercise())


def test_legacy_provider_schemas_remain_exactly_pinned_to_round2_head():
    assert (
        schema_hash(FinalBriefContent)
        == "4b7c2f04145a65cdcb9b5b36769d1ec869c396fbe813ee83d2eedad42c35c7e2"
    )
    assert (
        schema_hash(RenderingResponse)
        == "9b79e032b67104e849bdebaa9c4a7fa3231956e14deaae6a601d13ca5c60dc24"
    )
