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


class Nested(Contract):
    count: int = Field(ge=2)


class NullableContainers(Contract):
    nested: Nested | None
    items: tuple[Nested, ...] | None
    label: str | None


@pytest.mark.parametrize("nested,items", [(None, None), ({"count": 3}, [{"count": 4}])])
def test_nullable_containers_reduce_grammar_and_preserve_full_domain_schema(nested, items):
    domain = structured_schema(NullableContainers)
    projection = AnthropicSchema(domain)
    fields = projection.wire["properties"]
    assert fields["nested"]["type"] == fields["items"]["type"] == "string"
    assert "anyOf" in fields["label"]
    assert "$defs" not in projection.wire
    assert "Nested" in fields["nested"]["description"]
    assert '"minimum":2' in fields["nested"]["description"]
    assert projection.wire["required"] == domain["required"]
    wire = {"nested": json.dumps(nested), "items": json.dumps(items), "label": None}
    projection.validate_wire(wire)
    decoded = projection.decode(wire)
    assert decoded == {"nested": nested, "items": items, "label": None}
    NullableContainers.model_validate_json(json.dumps(decoded), strict=True)


def test_nullable_container_wire_encoding_does_not_weaken_domain_validation():
    projection = AnthropicSchema(structured_schema(NullableContainers))
    wire = {"nested": '{"count":1}', "items": "null", "label": None}
    projection.validate_wire(wire)
    with pytest.raises(ValidationError):
        NullableContainers.model_validate_json(json.dumps(projection.decode(wire)), strict=True)
    with pytest.raises(ValueError):
        projection.validate_wire({**wire, "nested": {"count": 3}})


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "1e9999", '{"x":NaN}'])
def test_json_encoded_values_reject_non_json_or_non_finite_numbers(value):
    projection = AnthropicSchema(structured_schema(Output))
    wire = {
        "count": 3,
        "label": "valid",
        "entries": ["a", "b"],
        "arbitrary": "{}",
        "value": value,
    }
    projection.validate_wire(wire)
    with pytest.raises(ValueError):
        projection.decode(wire)
