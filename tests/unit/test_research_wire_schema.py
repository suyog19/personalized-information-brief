"""Provider-supported research wire formats retain authoritative local URL checks."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.agents.research.models import ResearchDecision
from pib.core.final_brief import FidelityResponse, FinalBriefContent
from pib.core.research_review import (
    ResearchReviewResponse,
    SufficiencyResearchReviewResponse,
    SufficiencyWorldReviewResponse,
    SufficiencyWorldReviewResponseV06,
)
from pib.model.schema import structured_schema
from pib.persistence.research import ResearchPublication

SUPPORTED_FORMATS = {
    "date-time",
    "time",
    "date",
    "duration",
    "email",
    "hostname",
    "ipv4",
    "ipv6",
    "uuid",
}


@pytest.mark.parametrize(
    "output_type",
    [
        ResearchDecision,
        ResearchPublication,
        ResearchReviewResponse,
        SufficiencyResearchReviewResponse,
        SufficiencyWorldReviewResponse,
        SufficiencyWorldReviewResponseV06,
        FinalBriefContent,
        FidelityResponse,
    ],
)
def test_research_output_schema_uses_supported_formats_and_explicit_objects(output_type):
    # Official supported subset: https://developers.openai.com/api/docs/guides/structured-outputs
    schema = structured_schema(output_type)
    Draft202012Validator.check_schema(schema)
    assert schema["type"] == "object"

    def check(value):
        if isinstance(value, dict):
            assert (
                not {"oneOf", "discriminator", "allOf", "not", "if", "then", "else", "default"}
                & value.keys()
            )
            if "format" in value:
                assert value["format"] in SUPPORTED_FORMATS
            if value.get("type") == "object":
                assert value["additionalProperties"] is False
                assert set(value["required"]) == set(value["properties"])
            for child in value.values():
                check(child)
        elif isinstance(value, list):
            for child in value:
                check(child)

    check(schema)


def test_http_url_wire_pattern_and_local_validation_remain_distinct():
    schema = structured_schema(ResearchDecision)
    wire_url = schema["properties"]["url"]["anyOf"][0]
    assert wire_url["pattern"] == r"^https?://"
    assert "format" not in wire_url
    decision = ResearchDecision(
        action="inspect",
        skill="inspection",
        summary="Read original",
        url="https://source.example/doc",
    )
    Draft202012Validator(schema).validate(decision.model_dump(mode="json"))
    assert str(decision.url) == "https://source.example/doc"
    for url in ("not a URL", "https://", "javascript://source.example", "ftp://source.example"):
        with pytest.raises(ValidationError):
            ResearchDecision(action="inspect", skill="inspection", summary="Read original", url=url)


@pytest.mark.parametrize("output_type", [FormationResponse, FidelityReview])
def test_agent1_accepted_wire_schemas_are_unchanged(output_type):
    path = (
        Path("evals/intent-formation/evidence/semantic-v0.1/accepted-schemas")
        / f"{output_type.__name__}.schema.json"
    )
    assert structured_schema(output_type) == json.loads(path.read_text())
