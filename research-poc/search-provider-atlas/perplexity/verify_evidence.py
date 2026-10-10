"""Offline evidence, reservation, source, and redaction verification; no network."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from controls import OVERALL, ROOT, TRANCHE, Ledger, digest, encode, sanitize
from workbench import CASES, rest_request, tariffs


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root: Path = ROOT):
    ledger = Ledger(root / "evidence/budget-ledger.jsonl")
    events = ledger.events()
    require(any(e["kind"] == "seal" for e in events), "unsealed evidence tranche")
    require(ledger.exposure(events) <= min(TRANCHE, OVERALL), "authorization ceilings")
    reserves = {e["seq"]: e for e in events if e["kind"] == "reserve"}
    outcomes = {e["reserve_seq"]: e for e in events if e["kind"] == "outcome"}
    require(set(reserves) == set(outcomes), "missing/unknown outcomes")
    bundles = {}
    amendments = json.loads((root / "evidence/integrity-amendments.json").read_bytes())
    for directory in (root / "evidence").iterdir():
        if not directory.is_dir():
            continue
        m = json.loads((directory / "manifest.json").read_bytes())
        require(m["evidence_id"] == directory.name, "evidence identity")
        for filename, field in [
            ("request.json", "request_sha256"),
            ("response.json", "response_sha256"),
            ("response-readable.md", "readable_sha256"),
        ]:
            expected = m[field]
            if field == "readable_sha256" and directory.name in amendments:
                amendment = amendments[directory.name]
                require(
                    amendment["original_manifest_sha256"]
                    == digest((directory / "manifest.json").read_bytes()),
                    "amendment manifest identity",
                )
                require(
                    amendment["declared_logical_lf_sha256"] == expected, "amended field identity"
                )
                expected = amendment["actual_file_sha256"]
            require(digest((directory / filename).read_bytes()) == expected, "artifact hash")
        request = json.loads((directory / "request.json").read_bytes())
        response = json.loads((directory / "response.json").read_bytes())
        fingerprint_request = request
        if directory.name.startswith("PPL-REST-"):
            # Original non-secret auth descriptor was scrubbed by the Bearer filter.
            fingerprint_request = rest_request(directory.name.removeprefix("PPL-REST-"))
        require(digest(encode(fingerprint_request)) == m["fingerprint"], "request fingerprint")
        reserve = reserves[m["ledger"]["reserve_seq"]]
        outcome = outcomes[m["ledger"]["reserve_seq"]]
        require(reserve["operation"] == directory.name, "reservation identity")
        require(reserve["fingerprint"] == m["fingerprint"], "ledger fingerprint")
        require(reserve["reserve_usd"] == m["ledger"]["reserve_usd"], "retained exposure link")
        require(outcome["seq"] == m["ledger"]["outcome_seq"], "outcome identity")
        require(outcome["status"] == m["execution_status"], "execution status link")
        if directory.name.startswith("PPL-REST-"):
            case = directory.name.removeprefix("PPL-REST-")
            require(
                case in CASES and request == sanitize(rest_request(case)), "fixed reviewed request"
            )
            amount, estimate = tariffs(rest_request(case))
            require(
                (amount, estimate)
                == (m["ledger"]["reserve_usd"], m["ledger"]["tariff_estimate_usd"]),
                "cost admission",
            )
            require(
                m["execution_source_sha256"]
                == digest((root / "execution-source/paid.json").read_bytes()),
                "execution source",
            )
            require(
                m["schema_sha256"] == digest((root / "schemas/search-openapi.json").read_bytes()),
                "schema identity",
            )
            if m["execution_status"] == "SUCCEEDED":
                require(
                    response["result_count"] == len(response["rows"]), "result count projection"
                )
                require(response["result_count"] <= request["body"]["max_results"], "result bound")
                require(response["provider_id"] == m["provider_id"], "provider ID linkage")
                for row in response["rows"]:
                    require("snippet" not in row and "title" not in row, "source prose retained")
                    require(
                        str(row["rank"])
                        in (directory / "response-readable.md").read_text(encoding="utf-8"),
                        "readable rank",
                    )
                    if row["url"]:
                        require(
                            row["url"]
                            in (directory / "response-readable.md").read_text(encoding="utf-8"),
                            "readable locator",
                        )
        bundles[directory.name] = m
    require({e["operation"] for e in reserves.values()} == set(bundles), "bundle/ledger coverage")
    spec = json.loads((root / "schemas/search-openapi.json").read_bytes())
    require(
        spec["paths"]["/search"]["post"]["operationId"] == "search_search_post", "REST operation"
    )
    catalog = json.loads((root / "schemas/mcp-local-tools.json").read_bytes())
    require(
        {t["name"] for t in catalog["tools"]}
        == {"perplexity_search", "perplexity_ask", "perplexity_reason", "perplexity_research"},
        "local catalog",
    )
    require(
        any(m["evidence_level"] == "DISCOVERED" for m in bundles.values()), "discovery evidence"
    )
    index = json.loads((root / "artifact-index.json").read_bytes())
    actual = {
        p.relative_to(root).as_posix()
        for group in ("evidence", "schemas", "execution-source")
        for p in (root / group).rglob("*")
        if p.is_file()
    }
    require(actual == set(index["sha256"]), "complete artifact inventory")
    for path, checksum in index["sha256"].items():
        require(digest((root / path).read_bytes()) == checksum, "index integrity")
    # Look for credential forms without ever reading a real credential during offline validation.
    for path in actual:
        data = (root / path).read_bytes()
        require(
            b"pplx-" not in data
            or path.startswith("schemas/")
            or path.startswith("execution-source/"),
            "possible provider key",
        )
        if path.startswith("evidence/"):
            require(
                b'"Authorization":' not in data and b'"authorization":' not in data,
                "auth header retained",
            )
    estimate = sum(
        (Decimal(m["ledger"]["tariff_estimate_usd"]) for m in bundles.values()), Decimal(0)
    )
    return {
        "bundles": len(bundles),
        "retained_usd": str(ledger.exposure(events)),
        "tariff_estimate_usd": str(estimate),
        "sealed": True,
        "artifacts": len(actual),
        "status": "VERIFIED_OFFLINE",
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
