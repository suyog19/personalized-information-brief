"""Versioned wire projection. Domain schemas/validators remain authoritative.

Unrepresentable open objects and recursive values travel as JSON-encoded strings.
This is a reversible representation change, not deletion of domain fields.
"""

import hashlib
import json
import math
from typing import Any, cast

WIRE_SCHEMA_VERSION = "anthropic-wire-schema-v2"
_CONSTRAINTS = {
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "minLength",
    "maxLength",
    "pattern",
    "minItems",
    "maxItems",
    "uniqueItems",
    "minProperties",
    "maxProperties",
    "format",
}


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _finite_json_number(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON number")
    return number


def _reject_json_constant(value: str) -> None:
    raise ValueError("Non-JSON numeric constant")


class AnthropicSchema:
    def __init__(self, domain: dict[str, Any]) -> None:
        self.domain = domain
        self.definitions = domain.get("$defs", {})

        def refs(node: object) -> set[str]:
            if isinstance(node, dict):
                return ({node["$ref"]} if "$ref" in node else set()).union(
                    *(refs(child) for child in node.values())
                )
            if isinstance(node, list):
                return set().union(*(refs(child) for child in node))
            return set()

        graph = {"#/$defs/" + key: refs(value) for key, value in self.definitions.items()}

        def recursive(start: str, current: str, seen: set[str]) -> bool:
            for child in graph.get(current, ()):
                if child == start or child not in seen and recursive(start, child, seen | {child}):
                    return True
            return False

        self.recursive = {ref for ref in graph if recursive(ref, ref, {ref})}
        self.references = refs
        self.wire = self.project(domain)
        if "$defs" in self.wire:
            reachable = self.reachable_definitions(self.wire, self.wire["$defs"])
            if reachable:
                self.wire["$defs"] = reachable
            else:
                self.wire.pop("$defs")

    def reachable_definitions(
        self, schema: dict[str, Any], definitions: dict[str, Any]
    ) -> dict[str, Any]:
        pending = self.references({k: v for k, v in schema.items() if k != "$defs"})
        used: set[str] = set()
        while pending:
            ref = pending.pop()
            if not ref.startswith("#/$defs/"):
                raise ValueError("External schema references unsupported")
            name = ref.removeprefix("#/$defs/")
            if name in used:
                continue
            used.add(name)
            pending.update(self.references(definitions[name]))
        return {name: value for name, value in definitions.items() if name in used}

    def nullable_container(self, schema: dict[str, Any]) -> bool:
        children = [self.resolve(child) for child in schema.get("anyOf", ())]
        return any(child.get("type") == "null" for child in children) and any(
            child.get("type") in {"object", "array"} for child in children
        )

    def validate_wire(self, value: Any, schema: dict[str, Any] | None = None) -> None:
        """Validate the closed projected subset independently of provider claims."""
        schema = self.wire if schema is None else schema
        if "$ref" in schema:
            ref = schema["$ref"]
            if not ref.startswith("#/$defs/"):
                raise ValueError("External wire reference")
            self.validate_wire(value, self.wire["$defs"][ref.removeprefix("#/$defs/")])
            return
        if "anyOf" in schema:
            for child in schema["anyOf"]:
                try:
                    self.validate_wire(value, child)
                    return
                except ValueError:
                    pass
            raise ValueError("Wire union rejected")
        if "const" in schema and value != schema["const"]:
            raise ValueError("Wire literal rejected")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError("Wire enumeration rejected")
        kind = schema.get("type")
        if kind and not {
            "object": isinstance(value, dict),
            "array": isinstance(value, list),
            "string": isinstance(value, str),
            "null": value is None,
            "integer": type(value) is int,
            "number": type(value) in {int, float},
            "boolean": type(value) is bool,
        }.get(kind, False):
            raise ValueError("Wire type rejected")
        if isinstance(value, dict):
            fields = schema.get("properties", {})
            if set(value) - set(fields) or set(schema.get("required", ())) - set(value):
                raise ValueError("Wire object fields rejected")
            for key, child in value.items():
                self.validate_wire(child, fields[key])
        if isinstance(value, list):
            for child in value:
                self.validate_wire(child, schema.get("items", {}))

    def encoded(self, schema: dict[str, Any]) -> bool:
        ref = schema.get("$ref")
        if ref is not None and ref not in self.recursive:
            return self.encoded(self.resolve(schema))
        return (
            not any(key in schema for key in ("type", "$ref", "anyOf", "allOf", "enum", "const"))
            or schema.get("$ref") in self.recursive
            or (
                schema.get("type") == "object"
                and schema.get("additionalProperties", True) is not False
            )
            or any(self.encoded(child) for child in schema.get("anyOf", ()))
            or self.nullable_container(schema)
            or "allOf" in schema
        )

    def project(self, schema: dict[str, Any]) -> dict[str, Any]:
        if self.encoded(schema):
            description = schema.get("description", "")
            if self.nullable_container(schema):
                # Keep the model-facing field/type/constraint instructions even
                # when this subtree no longer participates in grammar expansion.
                body = {k: v for k, v in schema.items() if k != "$defs"}
                definitions = self.reachable_definitions(body, self.definitions)
                if definitions:
                    body["$defs"] = definitions
                description += " Original domain schema: " + json.dumps(
                    body, separators=(",", ":"), sort_keys=True
                )
            return {
                "type": "string",
                "description": "Return this entire value as a JSON-encoded string. "
                "Decode it once to recover the original JSON value. " + description,
            }
        result = {
            key: value
            for key, value in schema.items()
            if key not in _CONSTRAINTS
            and key not in {"$defs", "properties", "items", "anyOf", "allOf"}
        }
        constraints = {key: schema[key] for key in _CONSTRAINTS if key in schema}
        if constraints:
            result["description"] = (
                schema.get("description", "")
                + " Domain constraints enforced after decoding: "
                + json.dumps(constraints, sort_keys=True)
            )
        if "properties" in schema:
            result["properties"] = {
                key: self.project(child) for key, child in schema["properties"].items()
            }
            result["additionalProperties"] = False
        if "items" in schema:
            result["items"] = self.project(schema["items"])
        for key in ("anyOf", "allOf"):
            if key in schema:
                result[key] = [self.project(child) for child in schema[key]]
        if "$defs" in schema:
            result["$defs"] = {
                key: self.project(child)
                if "#/$defs/" + key not in self.recursive
                else {"type": "string", "description": "JSON-encoded value; decoded once locally."}
                for key, child in schema["$defs"].items()
            }
        return result

    def resolve(self, schema: dict[str, Any]) -> dict[str, Any]:
        ref = schema.get("$ref")
        if ref is None:
            return schema
        if not ref.startswith("#/$defs/"):
            raise ValueError("External schema references unsupported")
        return cast(dict[str, Any], self.definitions[ref.removeprefix("#/$defs/")])

    def matches(self, value: Any, schema: dict[str, Any]) -> bool:
        if self.encoded(schema):
            return isinstance(value, str)
        resolved = self.resolve(schema)
        if resolved is not schema:
            return self.matches(value, resolved)
        if "const" in schema:
            return bool(value == schema["const"])
        if "anyOf" in schema:
            return any(self.matches(value, child) for child in schema["anyOf"])
        kind = schema.get("type")
        if kind == "object":
            return isinstance(value, dict) and all(
                key not in value or self.matches(value[key], child)
                for key, child in schema.get("properties", {}).items()
                if "const" in child
            )
        return {
            "string": isinstance(value, str),
            "array": isinstance(value, list),
            "null": value is None,
            "boolean": type(value) is bool,
            "integer": type(value) is int,
            "number": type(value) in {int, float},
        }.get(str(kind), True)

    def decode(self, value: Any, schema: dict[str, Any] | None = None) -> Any:
        schema = self.domain if schema is None else schema
        if self.encoded(schema):
            if not isinstance(value, str):
                raise ValueError("Expected JSON-encoded string")
            return json.loads(
                value, parse_float=_finite_json_number, parse_constant=_reject_json_constant
            )
        resolved = self.resolve(schema)
        if resolved is not schema:
            return self.decode(value, resolved)
        if "anyOf" in schema:
            candidates = [child for child in schema["anyOf"] if self.matches(value, child)]
            decoded = [self.decode(value, child) for child in candidates]
            if not decoded or any(child != decoded[0] for child in decoded):
                raise ValueError("Ambiguous wire union")
            return decoded[0]
        if isinstance(value, dict) and "properties" in schema:
            return {
                key: self.decode(child, schema["properties"][key])
                if key in schema["properties"]
                else child
                for key, child in value.items()
            }
        if isinstance(value, list) and "items" in schema:
            return [self.decode(child, schema["items"]) for child in value]
        return value


def wire_schema(domain: dict[str, Any]) -> dict[str, Any]:
    return AnthropicSchema(domain).wire
