"""Reversible wire encoding; original typed validators remain mandatory."""

import json

import pytest
from pydantic import Field, JsonValue, ValidationError

from pib.adapters.model.anthropic_schema import AnthropicSchema, digest
from pib.core.types import Contract
from pib.model.schema import structured_schema


class Output(Contract):
    count: int = Field(ge=2, le=4)
    label: str = Field(min_length=2, max_length=8)
    entries: tuple[str, ...] = Field(min_length=2, max_length=4)
    arbitrary: dict[str, JsonValue]
    value: JsonValue


def test_recursive_and_open_values_round_trip_without_losing_json_types():
    schema = structured_schema(Output)
    before = digest(schema)
    projection = AnthropicSchema(schema)
    expected = {
        "count": 3,
        "label": "valid",
        "entries": ["a", "b"],
        "arbitrary": {"deep": [None, True, 3, {"text": 'quoted " string'}]},
        "value": {"nested": ["text", 5.5]},
    }
    wire = {
        **expected,
        "arbitrary": json.dumps(expected["arbitrary"]),
        "value": json.dumps(expected["value"]),
    }
    projection.validate_wire(wire)
    decoded = projection.decode(wire)
    assert decoded == expected
    assert Output.model_validate_json(json.dumps(decoded)).count == 3
    assert digest(schema) == before and digest(projection.wire) != before
    assert projection.wire["properties"]["count"]["description"]
    assert "minimum" not in projection.wire["properties"]["count"]


@pytest.mark.parametrize("field,value", [("count", 1), ("label", "x"), ("entries", ["one"])])
def test_original_constraints_reject_values_accepted_by_wire_shape(field, value):
    projection = AnthropicSchema(structured_schema(Output))
    wire = {
        "count": 3,
        "label": "valid",
        "entries": ["a", "b"],
        "arbitrary": "{}",
        "value": "null",
        field: value,
    }
    projection.validate_wire(wire)
    with pytest.raises(ValidationError):
        Output.model_validate_json(json.dumps(projection.decode(wire)))


@pytest.mark.parametrize("change", [{"extra": "x"}, {"count": True}, {"count": "3"}])
def test_wire_extra_fields_and_coercions_rejected(change):
    projection = AnthropicSchema(structured_schema(Output))
    wire = {
        "count": 3,
        "label": "valid",
        "entries": ["a", "b"],
        "arbitrary": "{}",
        "value": "null",
        **change,
    }
    with pytest.raises(ValueError):
        projection.validate_wire(wire)
