"""Registered provider wire schemas and conservative input accounting."""

import hashlib
import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from pib.model.schema import structured_schema

_wire_schemas: dict[str, tuple[str, Callable[[dict[str, Any]], dict[str, Any]]]] = {}


def register_wire_schema(
    provider: str, version: str, projector: Callable[[dict[str, Any]], dict[str, Any]]
) -> None:
    registration = (version, projector)
    if provider in _wire_schemas and _wire_schemas[provider] != registration:
        raise ValueError("Wire schema registration already bound")
    _wire_schemas[provider] = registration


def accounting_schema_bytes(output_type: type[BaseModel], provider: str | None = None) -> int:
    """Reserve for the larger of original and registered provider wire schemas."""
    from pib.model.binding import current_binding

    binding = current_binding()
    provider = provider or (binding.provider if binding else None)
    domain = structured_schema(output_type)
    original = len(json.dumps(domain).encode("utf-8"))
    registration = _wire_schemas.get(provider or "")
    return (
        max(original, len(json.dumps(registration[1](domain)).encode("utf-8")))
        if registration
        else original
    )


def wire_schema_evidence(output_type: type[BaseModel], provider: str) -> dict[str, str] | None:
    registration = _wire_schemas.get(provider)
    if registration is None:
        return None
    domain = structured_schema(output_type)
    wire = registration[1](domain)

    def digest(value: object) -> str:
        return hashlib.sha256(
            json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    return {
        "version": registration[0],
        "domain_sha256": digest(domain),
        "wire_sha256": digest(wire),
    }
