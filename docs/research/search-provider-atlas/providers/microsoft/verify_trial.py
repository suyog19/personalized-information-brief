"""Offline tariff/proposal integrity for the separate trial-funded candidate."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent / "trial-funded-20261011"


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def verify() -> dict[str, int]:
    meta = json.loads((ROOT / "retail-capture.json").read_text("utf-8"))
    raw = (ROOT / "japaneast-usd-retail.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise ValueError("tariff capture changed")
    retail = json.loads(raw)
    if retail["NextPageLink"] is not None or len(retail["Items"]) != meta["items"]:
        raise ValueError("catalog incomplete")
    basic = [
        r for r in retail["Items"] if r["skuName"] == "Basic" and r["meterName"] == "Basic Unit"
    ]
    if len(basic) != 1 or basic[0]["retailPrice"] != 0.133 or basic[0]["currencyCode"] != "USD":
        raise ValueError("reviewed Basic tariff")
    plan = json.loads((ROOT / "execution-plan.json").read_text("utf-8"))
    if (
        hashlib.sha256(canonical(plan)).hexdigest()
        != (ROOT / "execution-plan.sha256").read_text("utf-8").strip()
    ):
        raise ValueError("proposal digest")
    if plan["subscriptionId"] is not None or plan["tenantId"] is not None:
        raise ValueError("private identifiers in public proposal")
    for operation in plan["operations"]:
        if hashlib.sha256(canonical(operation["body"])).hexdigest() != operation["bodySha256"]:
            raise ValueError("operation body digest")
    return {
        "tariff_items": len(retail["Items"]),
        "operations": len(plan["operations"]),
        "max_http_requests": sum(o["maxAttempts"] for o in plan["operations"]),
    }


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
