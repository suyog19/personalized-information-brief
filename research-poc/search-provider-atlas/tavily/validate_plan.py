"""Offline request/schema/tariff checks; no authenticated metadata calls."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import jsonschema
from controls import amount

ROOT = Path(__file__).resolve().parent


def published_max(case: dict[str, Any]) -> Decimal:
    body, route = case["body"], case["path"]
    if route == "/search":
        return Decimal(
            2
            if body.get("search_depth") == "advanced"
            or (body.get("auto_parameters") and "search_depth" not in body)
            else 1
        )
    if route == "/extract":
        urls = body["urls"]
        n = len(urls) if isinstance(urls, list) else 1
        return Decimal((n + 4) // 5 * (2 if body.get("extract_depth") == "advanced" else 1))
    if route in {"/map", "/crawl"}:
        n = body["limit"]
        credits = (n + 9) // 10 * (2 if body.get("instructions") else 1)
        if route == "/crawl":
            credits += (n + 4) // 5 * (2 if body.get("extract_depth") == "advanced" else 1)
        return Decimal(credits)
    if route == "/research":
        return Decimal(110 if body.get("model") == "mini" else 250)
    if route in {"/usage", "/logs"}:
        return Decimal(0)
    raise ValueError("unreviewed tariff")


def validate() -> dict[str, object]:
    plan = json.loads((ROOT / "plan.json").read_bytes())
    spec = json.loads((ROOT / "schemas/rest-contracts.json").read_bytes())["specification"]
    tools = json.loads((ROOT / "schemas/mcp-local-fixture-key.json").read_bytes())["transcript"][
        -1
    ]["response"]["result"]["tools"]
    assert plan["authority"] == {"credits": "0", "usd": "0", "dispatch": False}
    ids: set[str] = set()
    total = Decimal(0)
    for case in plan["cases"]:
        assert case["id"] not in ids
        ids.add(case["id"])
        if case["status"] == "BLOCKED":
            assert case["blockers"]
            continue
        if case["interface"] == "REST":
            op = spec["paths"][case["path"]][case["method"].lower()]
            schema = (
                op.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema", {"type": "object"})
            )
        else:
            schema = next(t["inputSchema"] for t in tools if t["name"] == case["tool"])
        jsonschema.Draft7Validator(schema).validate(case["body"])
        assert amount(case["reserve_credits"]) >= published_max(case)
        assert amount(case["reserve_usd"]) == 0
        if case["path"] in {"/map", "/crawl"}:
            assert case["body"]["allow_external"] is False
            assert case["body"]["limit"] <= 5 and case["body"]["max_depth"] <= 2
        total += amount(case["reserve_credits"])
    assert total == amount(plan["proposed_max_credits"])
    return {"cases": len(ids), "credits": str(total), "usd": "0", "dispatch": False}


if __name__ == "__main__":
    print(json.dumps(validate()))
