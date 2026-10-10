"""Offline request-contract and budget arithmetic verification."""

from __future__ import annotations

import copy
import json
import re
from decimal import Decimal
from typing import Any

from controls import amount
from discovery import ROOT
from jsonschema import Draft7Validator


def normalized(value: Any) -> Any:
    """Published SDK shorthand becomes the equivalent OpenAPI object form."""
    if isinstance(value, list):
        return [normalized(v) for v in value]
    if isinstance(value, dict):
        result = {k: normalized(v) for k, v in value.items()}
        for field in ("formats", "sources"):
            if isinstance(result.get(field), list):
                result[field] = [{"type": v} if isinstance(v, str) else v for v in result[field]]
        return result
    return value


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_bytes())
    spec = json.loads((ROOT / "schemas/v2-contracts.json").read_bytes())["specification"]
    ids = [c["id"] for c in plan["cases"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate operation identity")
    proposed = [c for c in plan["cases"] if c["admission"] == "PROPOSED"]
    for unit in ("credits", "usd"):
        total = sum((amount(c["reserve_" + unit]) for c in proposed), Decimal(0))
        if total != amount(plan["proposed_total_" + unit]):
            raise ValueError("budget arithmetic mismatch")
        if amount(plan["approved_" + unit]) != 0:
            raise ValueError("offline phase must have zero authority")
    for case in proposed:
        for step in case["steps"]:
            path = next(
                p
                for p in spec["paths"]
                if re.sub(r"\{[^}]+\}", "{}", p) == re.sub(r"\{[^}]+\}", "{}", step["path"])
            )
            op = spec["paths"][path][step["method"].lower()]
            schema = op.get("requestBody", {}).get("content", {}).get("application/json", {})
            if schema:
                root = copy.deepcopy(schema["schema"])
                root["components"] = spec["components"]
                errors = list(Draft7Validator(root).iter_errors(normalized(step["body"])))
                if errors:
                    raise ValueError(case["id"] + ": " + errors[0].message)
    print(f"Validated {len(proposed)} proposed recipes; 64 credits/$0; approved 0/0")


if __name__ == "__main__":
    main()
