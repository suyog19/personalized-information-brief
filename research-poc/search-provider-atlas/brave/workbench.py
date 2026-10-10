"""Bounded Brave REST/MCP capability workbench. Dry run by default."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from controls import (
    OVERALL,
    ROOT,
    TRANCHE,
    credential,
    default_ledger,
    digest,
    encode,
    now,
    sanitize,
    save,
)

QUERY = "Python itertools batched official documentation"
BASE = {
    "q": QUERY,
    "count": 3,
    "country": "US",
    "search_lang": "en",
    "safesearch": "strict",
    "text_decorations": "false",
    "result_filter": "web",
    "summary": "false",
}
CONTEXT = {
    "q": QUERY,
    "count": 3,
    "maximum_number_of_urls": 2,
    "maximum_number_of_tokens": 1024,
    "maximum_number_of_tokens_per_url": 512,
    "maximum_number_of_snippets": 4,
    "maximum_number_of_snippets_per_url": 2,
    "context_threshold_mode": "strict",
    "enable_local": False,
    "enable_source_metadata": True,
}
GOGGLE = "$discard\n$site=docs.python.org"
CASES: dict[str, tuple[str, str, dict[str, Any], str, str]] = {
    "web": ("GET", "/res/v1/web/search", BASE, "0.005", "0.010"),
    "web-filtered": (
        "GET",
        "/res/v1/web/search",
        {**BASE, "q": "site:docs.python.org itertools batched"},
        "0.005",
        "0.010",
    ),
    "web-freshness": ("GET", "/res/v1/web/search", {**BASE, "freshness": "py"}, "0.005", "0.010"),
    "goggles": ("GET", "/res/v1/web/search", {**BASE, "goggles": GOGGLE}, "0.005", "0.010"),
    "llm-get": ("GET", "/res/v1/llm/context", CONTEXT, "0.005", "0.010"),
    "llm-post": ("POST", "/res/v1/llm/context", CONTEXT, "0.005", "0.010"),
    "news": (
        "GET",
        "/res/v1/news/search",
        {"q": "NASA Artemis", "count": 3, "freshness": "pw", "extra_snippets": "false"},
        "0.005",
        "0.010",
    ),
    "images": (
        "GET",
        "/res/v1/images/search",
        {"q": "Golden Gate Bridge daylight", "count": 2, "safesearch": "strict"},
        "0.005",
        "0.010",
    ),
    "videos": (
        "GET",
        "/res/v1/videos/search",
        {"q": "Python itertools tutorial", "count": 2, "safesearch": "strict"},
        "0.005",
        "0.010",
    ),
    "places": (
        "GET",
        "/res/v1/local/place_search",
        {"q": "museums", "location": "san francisco ca united states", "count": 2, "radius": 5000},
        "0.005",
        "0.010",
    ),
    "suggest": (
        "GET",
        "/res/v1/suggest/search",
        {"q": "python iter", "count": 3, "rich": "true"},
        "0.0005",
        "0.0010",
    ),
    "spellcheck": (
        "GET",
        "/res/v1/spellcheck/search",
        {"q": "pythn itertools", "lang": "en"},
        "0.0005",
        "0.0010",
    ),
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def rest_request(case):
    method, path, params, _, _ = CASES[case]
    query = {k: str(v).lower() if isinstance(v, bool) else v for k, v in params.items()}
    return {
        "transport": "REST",
        "method": method,
        "url": "https://api.search.brave.com"
        + path
        + ("?" + urllib.parse.urlencode(query) if method == "GET" else ""),
        "body": params if method == "POST" else None,
        "headers": {
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "User-Agent": "PII-Atlas-Brave-Verification/0.1",
            **({"Content-Type": "application/json"} if method == "POST" else {}),
        },
        "auth": "X-Subscription-Token from HKCU; value omitted",
    }


def exchange(request, key):
    parsed = urllib.parse.urlsplit(request["url"])
    allowed = {path for _, path, _, _, _ in CASES.values()}
    if (
        parsed.scheme != "https"
        or parsed.hostname != "api.search.brave.com"
        or parsed.port not in (None, 443)
        or parsed.path not in allowed
    ):
        raise ValueError("credential destination rejected")
    headers = {**request["headers"], "X-Subscription-Token": key}
    req = urllib.request.Request(
        request["url"],
        method=request["method"],
        headers=headers,
        data=encode(request["body"]) if request["body"] else None,
    )
    clock = time.monotonic()
    result = {"started_at": now(), "http_status": None, "headers": {}, "body": b""}
    try:
        try:
            response = urllib.request.build_opener(NoRedirect).open(req, timeout=45)
        except urllib.error.HTTPError as e:
            response = e
        with response:
            result.update(
                http_status=response.code,
                headers=dict(response.headers),
                body=response.read(8_000_001),
            )
            if len(result["body"]) > 8_000_000:
                result["transport_error"] = "BodyLimitExceeded"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        result["transport_error"] = type(e).__name__
    result.update(finished_at=now(), duration_ms=round((time.monotonic() - clock) * 1000, 2))
    return result


def shape(v):
    if isinstance(v, dict):
        return {
            (
                k
                if not k.startswith(("https://", "http://"))
                else "url_sha256:" + digest(k.encode())
            ): shape(x)
            for k, x in v.items()
        }
    if isinstance(v, list):
        return {"type": "array", "length": len(v), "items": [shape(x) for x in v]}
    if isinstance(v, str):
        return {"type": "string", "characters": len(v), "sha256": digest(v.encode())}
    return {"type": type(v).__name__, "value": v}


def projection(v):
    """Factual audit observations, not a stored search-result database."""
    out = {"shape": shape(v), "result_groups": {}, "content_retention": "NO_RESULT_CONTENT"}
    if not isinstance(v, dict):
        return out
    groups = {}
    for k in ("web", "news", "videos", "images"):
        if isinstance(v.get(k), dict) and isinstance(v[k].get("results"), list):
            groups[k] = v[k]["results"]
    if isinstance(v.get("results"), list):
        groups["results"] = v["results"]
    if isinstance(v.get("grounding"), dict):
        groups.update(
            {"grounding." + k: x for k, x in v["grounding"].items() if isinstance(x, list)}
        )
    for group, rows in groups.items():
        out["result_groups"][group] = {
            "count": len(rows),
            "rows": [
                {
                    "rank": i,
                    "fields": sorted(row),
                    "url_sha256": digest(row["url"].encode()) if row.get("url") else None,
                    "title_present": bool(row.get("title")),
                    "date_fields": [
                        k for k in ("age", "page_age", "fetched_content_timestamp") if row.get(k)
                    ],
                    "snippet_count": len(row.get("snippets", [])),
                    "source_metadata_fields": sorted(row.get("meta_url", {})),
                }
                for i, row in enumerate(rows, 1)
                if isinstance(row, dict)
            ],
        }
    out["source_count"] = len(v.get("sources", {}))
    if "usage" in v:
        out["provider_usage"] = v["usage"]
    if isinstance(v.get("error"), dict):
        out["error"] = {k: v["error"][k] for k in ("id", "status", "code") if k in v["error"]}
        out["error_detail_shape"] = shape(v["error"].get("detail"))
    if isinstance(v.get("query"), dict):
        out["query_changed"] = bool(v["query"].get("altered"))
    if isinstance(v.get("transcript"), list):
        transcript = v["transcript"]
        out["protocol"] = [pair for pair in transcript if pair["request"]["method"] != "tools/call"]
        out["network_policy"] = v.get("network_policy", [])
        calls = [
            pair["response"] for pair in transcript if pair["request"]["method"] == "tools/call"
        ]
        if calls:
            call = calls[-1]
            out["mcp_is_error"] = call.get("result", {}).get("isError", False) or "error" in call
            content = call.get("result", {}).get("content", [])
            out["mcp_content_count"] = len(content)
            nested = []
            for item in content:
                if item.get("type") == "text":
                    try:
                        nested.append(json.loads(item["text"]))
                    except ValueError:
                        pass
            out["mcp_results"] = projection({"results": nested})
    return out


@contextlib.contextmanager
def execution_lock(ledger):
    """Serialize network dispatch and sealing across all worktrees/clones."""
    ledger.path.parent.mkdir(parents=True, exist_ok=True)
    path = ledger.path.with_suffix(".execution.lock")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.fsync(fd)
        yield
    finally:
        os.close(fd)
        path.unlink()


def readable(op, request, output, result):
    lines = [
        f"# {op} — actual response observations",
        "",
        f"Started: {result['started_at']}; elapsed {result['duration_ms']} ms.",
        f"HTTP: {result['http_status']}; transport error: {result.get('transport_error')}.",
        "",
        "This record describes a real single invocation. Returned titles, URLs, dates and",
        "excerpts were not retained: account-specific storage permission is unconfirmed",
        "and standard Brave terms §3(b)(i) restrict durable search-result storage.",
        "Raw response content existed in memory only. Hashes cannot recover discarded text.",
        "",
    ]
    if output.get("error"):
        lines += [
            "Provider rejection: " + json.dumps(output["error"], sort_keys=True),
            "The detail text was omitted; no automatic retry followed.",
            "",
        ]
    for group, details in output.get("result_groups", {}).items():
        lines += [
            f"## Returned {group}",
            "",
            f"Observed {details['count']} entries.",
            "",
            "| Rank | Title present | Date fields present | Snippet chunks | Fields |",
            "| --- | --- | --- | ---: | --- |",
        ]
        for row in details["rows"]:
            lines.append(
                f"| {row['rank']} | {row['title_present']} | "
                f"{', '.join(row['date_fields']) or 'none'} | {row['snippet_count']} | "
                f"{', '.join(row['fields'])} |"
            )
        lines.append("")
    if output.get("source_count"):
        lines += [f"Source metadata map contained {output['source_count']} URL keys.", ""]
    if "mcp_content_count" in output:
        lines += [
            f"MCP returned {output['mcp_content_count']} content items; "
            f"isError={output['mcp_is_error']}.",
            "The pinned server formats Web results as individual JSON text content items.",
            "",
        ]
    if output.get("protocol"):
        for pair in output["protocol"]:
            response = pair.get("response") or {}
            tools = response.get("result", {}).get("tools", [])
            if tools:
                lines += ["Discovered tools: " + ", ".join(t["name"] for t in tools) + ".", ""]
    lines += [
        "## Interpretation and limits",
        "",
        "See REPORT.md for investigator-authored comparisons across these exact calls.",
        "Field presence and result counts establish response representation only.",
        "No original source page was fetched by this workbench. A returned age is provider",
        "metadata, not independent confirmation of publication or factual freshness.",
        "Provider invoice cost is unverified; the full reservation remains held.",
        "",
    ]
    return "\n".join(lines)


def capture(op, request, amount, estimate, ledger, key, transport=exchange):
    with execution_lock(ledger):
        fingerprint = digest(encode(request))
        directory = ROOT / "evidence" / op
        if directory.exists():
            raise ValueError("existing evidence; no dispatch")
        admission = ledger.reserve(op, fingerprint, amount)
        if admission is None:
            print(op + ": replay blocked; no dispatch")
            return None
        # Persist/export before dispatch. A crash retains exposure and identity.
        ledger.export()
        req_hash = save(directory / "request.json", sanitize(request, key), key)
        result = transport(request, key)
        try:
            raw = json.loads(result["body"])
        except (ValueError, UnicodeError):
            raw = {"unparsed_bytes": len(result["body"])}
            result["transport_error"] = result.get("transport_error") or "NonJSONResponse"
        output = sanitize(projection(sanitize(raw, key)), key)
        res_hash = save(directory / "response.json", output, key)
        text = sanitize(readable(op, request, output, result), key).encode("utf-8")
        with (directory / "response-readable.md").open("xb") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        status = (
            "AMBIGUOUS"
            if result.get("transport_error")
            else "REJECTED"
            if result.get("http_status", 200) not in (None, 200) or output.get("mcp_is_error")
            else "SUCCEEDED"
        )
        outcome = ledger.record(
            kind="outcome",
            operation=op,
            reserve_seq=admission["seq"],
            status=status,
            settlement="UNRECONCILED_FULL_RESERVATION_RETAINED",
        )
        metadata = {k: v for k, v in result.items() if k not in ("body", "headers")}
        metadata.update(
            {
                "provider": "Brave",
                "evidence_id": op,
                "evidence_level": "DISCOVERED" if amount == "0" else "EXECUTED",
                "execution_status": status,
                "fingerprint": fingerprint,
                "interface": request["transport"],
                "auth_mode": "HKCU user credential",
                "request_sha256": req_hash,
                "response_sha256": res_hash,
                "readable_sha256": digest(text),
                "raw_response_sha256": digest(result["body"]),
                "raw_storage": "memory only; discarded; no private response files",
                "headers": {
                    k: v
                    for k, v in result["headers"].items()
                    if k.lower().startswith("x-ratelimit-")
                    or k.lower() in ("request-id", "x-request-id", "cf-ray", "content-type")
                },
                "ledger": {
                    "reserve_seq": admission["seq"],
                    "outcome_seq": outcome["seq"],
                    "reserve_usd": amount,
                    "tariff_estimate_usd": estimate,
                },
                "redactions": [
                    "credentials, email, phone and session fields scrubbed",
                    "result content omitted for contractual retention restriction",
                    "strings/URL keys replaced by lengths and SHA-256",
                ],
                "terms_source": "https://api-dashboard.search.brave.com/terms-of-service",
            }
        )
        save(directory / "manifest.json", sanitize(metadata, key), key)
        ledger.export()
        print(f"{op}: {status}; HTTP {result['http_status']}; retained ${amount}")
        return metadata


def plan():
    return {
        "provider": "Brave",
        "tranche_usd": str(TRANCHE),
        "overall_usd": str(OVERALL),
        "pricing_source": "https://api-dashboard.search.brave.com/documentation/pricing",
        "reservation_policy": "2x fixed tariff; never release reservations",
        "cases": {
            k: {"request": rest_request(k), "tariff_usd": c[3], "reserve_usd": c[4]}
            for k, c in CASES.items()
        },
        "mcp_web": {"tariff_usd": "0.005", "reserve_usd": "0.010", "max_fetches": 1},
        "total_reserved_usd": "0.1120",
        "total_tariff_estimate_usd": "0.0560",
        "excluded": [
            "Answers",
            "summarizer",
            "MCP local fanout",
            "stablecoin payments",
            "other providers",
            "automatic retries",
            "second tranche",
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
    mcp = sub.add_parser("mcp")
    mcp.add_argument("mode", choices=("catalog", "web"))
    mcp.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    ledger = default_ledger()
    if args.command == "plan":
        print(json.dumps(plan(), indent=2))
    elif args.command == "run":
        request = rest_request(args.case)
        if not args.execute:
            print(json.dumps({"request": request, "dispatched": False}, indent=2))
            return
        case = CASES[args.case]
        result = capture("BRV-REST-" + args.case, request, case[4], case[3], ledger, credential())
        if result and result["execution_status"] == "AMBIGUOUS":
            raise ValueError("ambiguous transport; stop")
    elif args.command == "mcp":
        from mcp_session import ARGS
        from mcp_session import exchange as mcp_exchange

        request = {
            "transport": "MCP STDIO",
            "package": "@brave/brave-search-mcp-server@2.1.4",
            "mode": args.mode,
            "initialize": "2025-03-26",
            "tools/list": {},
            "tool_call": {"name": "brave_web_search", "arguments": ARGS}
            if args.mode == "web"
            else None,
            "policy": "no fetches for catalog; one fixed GET without redirects for web",
        }
        if not args.execute:
            print(json.dumps({"request": request, "dispatched": False}, indent=2))
            return
        amount, estimate = ("0.010", "0.005") if args.mode == "web" else ("0", "0")
        result = capture(
            "BRV-MCP-" + args.mode,
            request,
            amount,
            estimate,
            ledger,
            credential(),
            transport=lambda _, key: mcp_exchange(key, args.mode == "web"),
        )
        if result and result["execution_status"] == "AMBIGUOUS":
            raise ValueError("ambiguous MCP; stop")
    else:
        if args.command == "seal":
            with execution_lock(ledger):
                ledger.record(
                    kind="seal", reason="First tranche stopped; remaining $0.15 not dispatched"
                )
        print(json.dumps(ledger.export(), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, ArithmeticError):
        print(
            "Blocked. No retry; inspect ledger/evidence. Details suppressed for credential safety."
        )
        raise SystemExit(2) from None
