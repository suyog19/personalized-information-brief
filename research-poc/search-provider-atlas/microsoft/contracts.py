"""Selected static contract checks and synthetic interface projections, never transport."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from controls import digest
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parent


def check_references(value: Any, definitions: dict[str, Any]) -> None:
    if isinstance(value, dict):
        if "$ref" in value:
            ref = value["$ref"]
            if not isinstance(ref, str) or not ref.startswith("#/definitions/"):
                raise ValueError("remote references prohibited")
            if ref.removeprefix("#/definitions/") not in definitions:
                raise ValueError("missing contract definition")
        for item in value.values():
            check_references(item, definitions)
    elif isinstance(value, list):
        for item in value:
            check_references(item, definitions)


def verify_integrity() -> int:
    rows = json.loads((ROOT / "integrity.json").read_text(encoding="utf-8"))
    seen: set[Path] = set()
    for row in rows:
        path = (ROOT / row["path"]).resolve()
        if not path.is_relative_to(ROOT) or path in seen:
            raise ValueError("unsafe or duplicate artifact")
        if digest(path.read_bytes()) != row["sha256"]:
            raise ValueError("artifact integrity")
        seen.add(path)
        if row["path"].startswith("contracts/"):
            document = json.loads(path.read_text(encoding="utf-8"))
            check_references(document["definitions"], document["definitions"])
    return len(rows)


def fixtures() -> dict[str, Any]:
    verify_integrity()
    value: dict[str, Any] = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
    if value["evidence"] != "SYNTHETIC_OFFLINE_FIXTURES; never sent or observed":
        raise ValueError("fixture provenance")
    return value


def allowed_fields(definition: dict[str, Any], definitions: dict[str, Any]) -> set[str]:
    fields = set(definition.get("properties", {}))
    for parent in definition.get("allOf", []):
        if "$ref" in parent:
            parent = definitions[parent["$ref"].removeprefix("#/definitions/")]
        fields |= allowed_fields(parent, definitions)
    return fields


def validate_case(case: dict[str, Any]) -> None:
    """Validate captured schema structure plus the narrower offline policy.

    Swagger discriminator extensions are not full JSON Schema validation. Derived
    vector/intent validation is explicit; no claim of service acceptance is made.
    """
    verify_integrity()
    product, version, body = case["product"], case["version"], case["body"]
    if product in {"search", "retrieve"}:
        if version not in {"2026-04-01", "2026-08-01-preview"}:
            raise ValueError("version outside captured contract")
        document = json.loads(
            (ROOT / f"contracts/search-{version}.json").read_text(encoding="utf-8")
        )
        definitions = document["definitions"]
        name = "SearchRequest" if product == "search" else "KnowledgeBaseRetrievalRequest"
        definition = definitions[name]
        if set(body) - allowed_fields(definition, definitions):
            raise ValueError("uncaptured request fields")
        Draft7Validator({"definitions": definitions, "$ref": f"#/definitions/{name}"}).validate(
            body
        )
        if product == "search":
            for vector in body.get("vectorQueries", []):
                if vector.get("kind") != "vector" or set(vector) - {
                    "kind",
                    "vector",
                    "fields",
                    "k",
                }:
                    raise ValueError("offline basket uses supplied vectors only")
                if len(vector.get("vector", [])) != 3 or not 1 <= vector.get("k", 0) <= 5:
                    raise ValueError("synthetic vector dimensions/bounds")
            if body.get("queryType") == "semantic" and not body.get("semanticConfiguration"):
                raise ValueError("semantic configuration required by offline policy")
        else:
            if bool(body.get("intents")) == bool(body.get("messages")):
                raise ValueError("exactly one intents/messages input required")
            if body.get("includeActivity") is not True:
                raise ValueError("activity required for provenance")
            if "messages" in body and version == "2026-04-01":
                raise ValueError("stable has no model-planned messages")
            for intent in body.get("intents", []):
                if intent.get("type") != "semantic" or not intent.get("search"):
                    raise ValueError("explicit semantic intent required")
        return
    if version != "v1.0":
        raise ValueError("organizational fixture version")
    if product == "graph":
        if set(body) != {"requests"} or len(body["requests"]) != 1:
            raise ValueError("single bounded delegated search only")
        request = body["requests"][0]
        if set(request) - {"entityTypes", "query", "from", "size"}:
            raise ValueError("application/private-content search excluded")
        if request["entityTypes"] != ["driveItem"] or not 1 <= request["size"] <= 5:
            raise ValueError("graph fixture scope")
    elif product == "copilot":
        if body["dataSource"] not in {"sharePoint", "externalItem", "oneDriveBusiness"}:
            raise ValueError("invalid dataSource")
        if not 1 <= len(body["queryString"]) <= 1500:
            raise ValueError("query length")
        if type(body["maximumNumberOfResults"]) is not int or not (
            1 <= body["maximumNumberOfResults"] <= 25
        ):
            raise ValueError("result bound")
        # Deliberately restrict synthetic KQL to one reviewed path grammar. This
        # is not a general KQL parser and cannot prove server-side filtering.
        if not re.fullmatch(
            r'Path:"https://atlasfixture\.sharepoint\.com/sites/atlas/"',
            body.get("filterExpression", ""),
        ):
            raise ValueError("unreviewed KQL; provider may otherwise run unscoped")
    else:
        raise ValueError("unknown product")


def azure_mcp_projection(response: dict[str, Any]) -> dict[str, Any]:
    """Synthetic reproduction of the inspected wrapper's field projection."""
    return {key: value for key, value in response.items() if key in {"response", "references"}}


def decode_hosted_mcp(response: dict[str, Any]) -> list[Any]:
    output: list[Any] = []
    for item in response["content"]:
        if item["type"] == "text":
            data = json.loads(item["text"])
            if not isinstance(data, list):
                raise ValueError("expected JSON grounding array")
            output.extend(data)
    return output


if __name__ == "__main__":
    value = fixtures()
    for case in value["fixtures"].values():
        validate_case(case)
    print(json.dumps({"evidence": "OFFLINE_ONLY", "cases": len(value["fixtures"]), "spend": 0}))
