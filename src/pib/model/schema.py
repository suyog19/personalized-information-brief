"""The exact Pydantic schema submitted for a structured model operation."""

import hashlib
import json
from typing import Any

from pydantic import BaseModel
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaMode, JsonSchemaValue
from pydantic_core import CoreSchema


class ExplicitObjectSchema(GenerateJsonSchema):
    """Require explicit object keys on the wire, without changing local field types.

    Null/empty values still represent absent optional meaning. Local validators
    remain authoritative. This is a Pydantic schema generator, not adapter rewriting.
    """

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


def structured_schema(output_type: type[BaseModel]) -> dict[str, Any]:
    return output_type.model_json_schema(schema_generator=ExplicitObjectSchema)


def schema_hash(output_type: type[BaseModel]) -> str:
    data = json.dumps(structured_schema(output_type), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()
