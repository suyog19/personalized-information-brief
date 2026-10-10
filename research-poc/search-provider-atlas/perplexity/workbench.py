"""Independent, fixed-basket Perplexity Search verification. No production imports."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal

from controls import ROOT, credential, default_ledger, digest, encode, now, sanitize, save

QUERY = "Python itertools batched official documentation"
BASE = {"query": QUERY, "max_results": 3, "max_tokens": 900, "max_tokens_per_page": 300}
CASES = {
    "standard": {**BASE, "search_type": "web"},
    "fast": {**BASE, "search_type": "fast"},
    "multi-query": {
        **BASE,
        "query": [
            "Python itertools batched documentation",
            "Python itertools pairwise documentation",
        ],
        "search_type": "web",
    },
    "domain": {**BASE, "search_type": "web", "search_domain_filter": ["docs.python.org"]},
    "date": {
        **BASE,
        "query": "NASA Artemis mission technology updates",
        "search_type": "web",
        "search_after_date_filter": "01/01/2026",
        "search_before_date_filter": "10/10/2026",
    },
    "recency": {
        **BASE,
        "query": "NASA Artemis mission technology updates",
        "search_type": "web",
        "search_recency_filter": "month",
    },
    "language-location": {
        **BASE,
        "search_type": "web",
        "search_language_filter": ["en"],
        "country": "IN",
    },
    "limit": {**BASE, "search_type": "fast", "max_results": 20},
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def rest_request(case):
    return {
        "transport": "REST",
        "method": "POST",
        "url": "https://api.perplexity.ai/search",
        "body": CASES[case],
        "headers": {"Content-Type": "application/json", "Accept": "application/json"},
        "auth": "Bearer credential from HKCU user Environment; omitted",
    }


def tariffs(request):
    if request not in [rest_request(k) for k in CASES]:
        raise ValueError("request outside reviewed synthetic basket")
    estimate = Decimal(".001" if request["body"]["search_type"] == "fast" else ".005")
    return str(estimate * 2), str(estimate)


def price_gate():
    """No dispatch against missing, edited, stale or contradictory public pricing."""
    manifest = json.loads((ROOT / "schemas/pricing-manifest.json").read_bytes())
    rates = json.loads((ROOT / "schemas/pricing-admission.json").read_bytes())
    if (
        digest((ROOT / "schemas/pricing-admission.json").read_bytes())
        != manifest["admission_sha256"]
    ):
        raise ValueError("pricing integrity")
    if now()[:10] != manifest["retrieved_at"][:10]:
        raise ValueError("pricing requires same-day review")
    if rates != {
        "standard_usd": "0.005",
        "fast_usd": "0.001",
        "unit": "successful_request",
        "multi_query_same_unit": True,
        "token_charges": False,
    }:
        raise ValueError("unverified price bound")


def exchange(request, key):
    tariffs(request)
    req = urllib.request.Request(
        request["url"],
        method="POST",
        data=encode(request["body"]),
        headers={**request["headers"], "Authorization": "Bearer " + key},
    )
    started = time.monotonic()
    result = {"started_at": now(), "http_status": None, "headers": {}, "body": b""}
    try:
        try:
            # Disable ambient proxies as well as redirects. Exactly one dispatch.
            response = urllib.request.build_opener(
                NoRedirect, urllib.request.ProxyHandler({})
            ).open(req, timeout=45)
        except urllib.error.HTTPError as e:
            response = e
        with response:
            result.update(
                http_status=response.code,
                headers=dict(response.headers),
                body=response.read(2_000_001),
            )
            if len(result["body"]) > 2_000_000:
                result["transport_error"] = "BodyLimitExceeded"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        result["transport_error"] = type(e).__name__
    result.update(finished_at=now(), duration_ms=round((time.monotonic() - started) * 1000, 2))
    return result


def shape(value):
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return {"type": "array", "length": len(value), "items": [shape(v) for v in value]}
    if isinstance(value, str):
        return {"type": "string", "characters": len(value), "sha256": digest(value.encode())}
    return {"type": type(value).__name__, "value": value}


def safe_url(value):
    parts = urllib.parse.urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        return None
    # URLs are factual locators; discard tracking/query strings and fragments.
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def projection(value):
    output = {"shape": shape(value), "rows": [], "top_level_fields": sorted(value)}
    output["provider_id"] = value.get("id")
    output["server_time"] = value.get("server_time")
    output["usage_present"] = "usage" in value
    if isinstance(value.get("usage"), dict):
        # Only numerical usage facts; arbitrary strings cannot cross artifact boundary.
        output["usage"] = {
            k: v
            for k, v in value["usage"].items()
            if isinstance(v, int | float) and not isinstance(v, bool)
        }
    for rank, row in enumerate(value.get("results", []), 1):
        url = safe_url(row["url"])
        output["rows"].append(
            {
                "rank": rank,
                "url": url,
                "host": urllib.parse.urlsplit(url).hostname if url else None,
                "url_sha256": digest(row["url"].encode()),
                "fields": sorted(row),
                "title_present": bool(row["title"]),
                "title_characters": len(row["title"]),
                "snippet_characters": len(row["snippet"]),
                "snippet_sha256": digest(row["snippet"].encode()),
                "date": row.get("date"),
                "last_updated": row.get("last_updated"),
            }
        )
    output["result_count"] = len(output["rows"])
    return output


def validate_response(raw, request):
    import jsonschema

    spec = json.loads((ROOT / "schemas/search-openapi.json").read_bytes())
    schema = {"$ref": "#/components/schemas/ApiSearchResponse", "components": spec["components"]}
    jsonschema.Draft202012Validator(schema).validate(raw)
    if len(raw["results"]) > request["body"]["max_results"]:
        raise ValueError("result count bound breached")


@contextlib.contextmanager
def execution_lock(ledger):
    ledger.path.parent.mkdir(parents=True, exist_ok=True)
    lock = ledger.path.with_suffix(".execution.lock")
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.fsync(fd)
        yield
    finally:
        os.close(fd)
        lock.unlink()


def readable(op, output, result, status):
    lines = [
        f"# {op} — observed provider response",
        "",
        f"Status: {status}; HTTP {result['http_status']}; latency {result['duration_ms']} ms.",
        f"Started {result['started_at']}; finished {result['finished_at']}.",
        f"Provider ID: {output.get('provider_id')}; usage present: {output.get('usage_present')}.",
        "",
        "Source URLs below are factual locators with query strings/fragments removed.",
        "Titles and snippets were observed in memory but omitted because unrestricted",
        "third-party retention/republication rights are unconfirmed. No raw response is stored.",
        "No source page was independently fetched. Dates are provider assertions.",
        "",
        "| Rank | Source locator | Publication date | Last updated | Snippet characters |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for row in output.get("rows", []):
        lines.append(
            f"| {row['rank']} | {row['url']} | {row['date']} | "
            f"{row['last_updated']} | {row['snippet_characters']} |"
        )
    lines += [
        "",
        "## Investigator observations",
        "",
        f"Returned {output.get('result_count', 'unverified')} ranked results. "
        "The table identifies the actual sources and available date metadata.",
        "A successful filtered request establishes acceptance and observed output only;",
        "it does not prove geographic relevance, language correctness or index completeness.",
        "Single-request timings are observations, not latency benchmarks.",
        "The full reservation remains held; provider invoice/debit is unverified.",
        "request.json, response.json and manifest.json belong to this same evidence ID.",
        "",
    ]
    return "\n".join(lines)


def capture(op, request, amount, estimate, ledger, key, transport=exchange):
    expected, expected_estimate = tariffs(request)
    if (amount, estimate) != (expected, expected_estimate):
        raise ValueError("reservation does not match reviewed tariff")
    price_gate()
    with execution_lock(ledger):
        directory = ROOT / "evidence" / op
        fingerprint = digest(encode(request))
        if directory.exists():
            raise ValueError("existing evidence; no replay")
        admission = ledger.reserve(op, fingerprint, amount)
        if admission is None:
            return None
        ledger.export()
        req_hash = save(directory / "request.json", sanitize(request, key), key)
        result = transport(request, key)
        status = "SUCCEEDED"
        try:
            raw = json.loads(result["body"])
            if not isinstance(raw, dict):
                raise ValueError("response is not object")
            if result.get("transport_error"):
                raise ValueError("transport incomplete")
            if result["http_status"] == 200:
                validate_response(raw, request)
                output = projection(sanitize(raw, key))
            elif result["http_status"] in (400, 401, 403, 422, 429):
                status = "REJECTED"
                output = {"shape": shape(sanitize(raw, key)), "error_fields": sorted(raw)}
            else:
                raise ValueError("ambiguous HTTP status")
        except Exception as e:
            # Never persist exception messages, arbitrary provider error strings, or credentials.
            status = "AMBIGUOUS"
            output = {
                "unparsed_or_invalid_bytes": len(result["body"]),
                "failure_class": type(e).__name__,
            }
        output = sanitize(output, key)
        response_hash = save(directory / "response.json", output, key)
        text = sanitize(readable(op, output, result, status), key).encode()
        with (directory / "response-readable.md").open("xb") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        outcome = ledger.record(
            kind="outcome",
            operation=op,
            reserve_seq=admission["seq"],
            status=status,
            settlement="UNRECONCILED_FULL_HOLD",
        )
        metadata = {k: v for k, v in result.items() if k not in ("body", "headers")}
        metadata.update(
            provider="Perplexity",
            evidence_id=op,
            evidence_level="EXECUTED",
            interface="REST Search",
            execution_status=status,
            fingerprint=fingerprint,
            auth_mode="Windows HKCU user key; credential omitted",
            provider_id=output.get("provider_id"),
            request_sha256=req_hash,
            response_sha256=response_hash,
            readable_sha256=digest(text),
            raw_response_sha256=digest(result["body"]),
            raw_storage="memory only; discarded",
            headers={
                k: v
                for k, v in result["headers"].items()
                if k.lower() in ("x-request-id", "request-id", "content-type", "date")
                or k.lower().startswith("x-ratelimit")
            },
            ledger={
                "reserve_seq": admission["seq"],
                "outcome_seq": outcome["seq"],
                "reserve_usd": amount,
                "tariff_estimate_usd": estimate,
            },
            redactions=[
                "credentials/session/account identifiers omitted",
                "titles/snippets represented by shape, lengths and hashes",
                "source URL queries/fragments omitted",
            ],
            terms_source="https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search",
            evidence_protocol="v0.2 from PR #54; no historical evidence modified",
            execution_source_sha256=digest((ROOT / "execution-source/paid.json").read_bytes()),
            schema_sha256=digest((ROOT / "schemas/search-openapi.json").read_bytes()),
        )
        save(directory / "manifest.json", sanitize(metadata, key), key)
        ledger.export()
        print(f"{op}: {status}; HTTP {result['http_status']}; retained ${amount}")
        return metadata


def plan():
    cases = {
        k: {
            "request": rest_request(k),
            "reserve_usd": tariffs(rest_request(k))[0],
            "tariff_usd": tariffs(rest_request(k))[1],
        }
        for k in CASES
    }
    return {
        "provider": "Perplexity",
        "tranche_usd": "0.15",
        "overall_usd": "0.30",
        "cases": cases,
        "reservation_policy": "2x fixed per-request rate; full hold retained",
        "total_reserved_usd": str(sum(Decimal(v["reserve_usd"]) for v in cases.values())),
        "total_tariff_estimate_usd": str(sum(Decimal(v["tariff_usd"]) for v in cases.values())),
        "excluded": [
            "Agent API",
            "MCP tool execution",
            "people Search",
            "second tranche",
            "other paid providers",
            "automatic retries",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "budget", "seal"):
        sub.add_parser(command)
    run = sub.add_parser("run")
    run.add_argument("case", choices=CASES)
    run.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.command == "plan":
        print(json.dumps(plan(), indent=2))
    elif args.command == "run":
        request = rest_request(args.case)
        if not args.execute:
            print(json.dumps({"request": request, "dispatched": False}, indent=2))
            return
        amount, estimate = tariffs(request)
        result = capture(
            "PPL-REST-" + args.case, request, amount, estimate, default_ledger(), credential()
        )
        if result and result["execution_status"] != "SUCCEEDED":
            raise ValueError("rejection or ambiguous result; stop basket; no retry")
    else:
        ledger = default_ledger()
        if args.command == "seal":
            with execution_lock(ledger):
                ledger.record(
                    kind="seal", reason="First tranche stopped; remaining $0.15 untouched"
                )
        print(json.dumps(ledger.export(), indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(
            "Blocked; no retry. Inspect ledger/evidence. "
            "Error details suppressed for credential safety."
        )
        raise SystemExit(2) from None
