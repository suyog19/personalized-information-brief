"""Offline discovery-schema checks; not proof of provider acceptance or semantics."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent


def validate(value: Any, schema: dict[str, Any], schemas: dict[str, Any]) -> None:
    if "$ref" in schema:
        validate(value, schemas[schema["$ref"]], schemas)
        return
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            raise ValueError("object required")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                validate(item, properties[key], schemas)
            elif "additionalProperties" in schema:
                validate(item, schema["additionalProperties"], schemas)
            else:
                raise ValueError(f"unknown field: {key}")
    elif kind == "array":
        if not isinstance(value, list):
            raise ValueError("array required")
        for item in value:
            validate(item, schema["items"], schemas)
    elif kind == "string" and not isinstance(value, str):
        raise ValueError("string required")
    elif kind == "integer" and type(value) is not int:
        raise ValueError("integer required")
    elif kind == "number" and (type(value) not in {int, float}):
        raise ValueError("number required")
    elif kind == "boolean" and type(value) is not bool:
        raise ValueError("boolean required")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError("unknown enum")


def verify() -> None:
    manifest = json.loads((ROOT / "integrity.json").read_bytes())
    for name, checksum in manifest.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f"integrity: {name}")
    fixtures = json.loads((ROOT / "proposed-cases.json").read_bytes())
    for case in fixtures:
        if case["level"] != "PROPOSED" or case["admission"] != "BLOCKED":
            raise ValueError("no execution authority/evidence")
        if "contract" in case:
            spec = json.loads((ROOT / case["contract"]).read_bytes())
            validate(case["body"], spec["schemas"][case["schema"]], spec["schemas"])
    plan = json.loads((ROOT / "first-plan.json").read_bytes())
    if (
        plan["authorized_micro_usd"] != 0
        or plan["proposed_micro_usd"] != 5_000_000
        or sum(plan["holds_micro_usd"].values()) != 5_000_000
    ):
        raise ValueError("financial/authorization drift")
    print(f"{len(fixtures)} proposed cases checked; authorization $0; never dispatch")


if __name__ == "__main__":
    verify()
