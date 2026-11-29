"""The exact Pydantic schema submitted for a structured model operation."""

import hashlib
import json
from collections.abc import Awaitable
from contextvars import ContextVar
from typing import Any, TypeVar

from pydantic import BaseModel
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaMode, JsonSchemaValue
from pydantic_core import CoreSchema, core_schema


class ExplicitObjectSchema(GenerateJsonSchema):
    """Require explicit object keys on the wire, without changing local field types.

    Null/empty values still represent absent optional meaning. Local validators
    remain authoritative. This is a Pydantic schema generator, not adapter rewriting.
    """

    def url_schema(self, schema: core_schema.UrlSchema) -> JsonSchemaValue:
        """Use supported wire constraints; local Pydantic retains full URL checks.

        Structured-output providers support string patterns but not URI format.
        HTTP URL types keep their scheme constraint on the wire as well.
        """
        result = super().url_schema(schema)
        result.pop("format", None)
        if set(schema.get("allowed_schemes", ())) == {"http", "https"}:
            result["pattern"] = r"^https?://"
        return result

    def generate(self, schema: CoreSchema, mode: JsonSchemaMode = "validation") -> JsonSchemaValue:
        result = super().generate(schema, mode)

        def explicit(item: object) -> None:
            if isinstance(item, dict):
                item.pop("default", None)
                # Pydantic's tagged union branches have disjoint Literal tags.
                # anyOf preserves those accepted values while avoiding oneOf,
                # which the provider rejected. Local discrimination is unchanged.
                if "discriminator" in item and "oneOf" in item:
                    item["anyOf"] = item.pop("oneOf")
                    item.pop("discriminator")
                if item.get("type") == "object" and "properties" in item:
                    item["required"] = list(item["properties"])
                for child in item.values():
                    explicit(child)
            elif isinstance(item, list):
                for child in item:
                    explicit(child)

        explicit(result)
        return result


_WIRE_SCHEMA_TYPE: ContextVar[type[BaseModel] | None] = ContextVar(
    "pib_wire_schema_type", default=None
)
_T = TypeVar("_T")


async def with_wire_schema(schema_type: type[BaseModel] | None, call: Awaitable[_T]) -> _T:
    """Await a structured model call that shows the model a narrower schema.

    ``schema_type`` must be a subtype of the requested output type. Only the schema
    sent on the wire changes: every adapter and the runtime still receive and
    validate with the full output type, so a valid full-type answer is accepted.
    """
    token = _WIRE_SCHEMA_TYPE.set(schema_type)
    try:
        return await call
    finally:
        _WIRE_SCHEMA_TYPE.reset(token)


def structured_schema(output_type: type[BaseModel]) -> dict[str, Any]:
    narrowed = _WIRE_SCHEMA_TYPE.get()
    if narrowed is not None and narrowed is not output_type and issubclass(narrowed, output_type):
        output_type = narrowed
    return output_type.model_json_schema(schema_generator=ExplicitObjectSchema)


def schema_hash(output_type: type[BaseModel]) -> str:
    data = json.dumps(structured_schema(output_type), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()
