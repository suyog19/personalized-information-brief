"""Isolated Exa capability workbench. Python stdlib only; never imports pib.

Paid dispatch is restricted to a reviewed synthetic matrix. No retries, redirects,
arbitrary endpoints, caller-supplied budgets, or ledger-reset command.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANCHE = Decimal("0.30")
OVERALL = Decimal("2.00")
PROTOCOL = "2025-03-26"
TARIFF = "https://exa.ai/docs/admin/pricing"
QUERY = "Python itertools batched official documentation"
BASE = {"query": QUERY, "numResults": 3}
CASES = {
    "instant": ("/search", {**BASE, "type": "instant"}),
    "fast": ("/search", {**BASE, "type": "fast"}),
    "auto": ("/search", {**BASE, "type": "auto"}),
    "domain-date": (
        "/search",
        {
            "query": "Exa search API highlights release",
            "type": "auto",
            "numResults": 3,
            "includeDomains": ["exa.ai/blog"],
            "startPublishedDate": "2025-01-01T00:00:00.000Z",
            "endPublishedDate": "2026-10-10T23:59:59.000Z",
        },
    ),
    "exclude-domain": (
        "/search",
        {**BASE, "type": "auto", "excludeDomains": ["reddit.com", "stackoverflow.com"]},
    ),
    "objective": (
        "/search",
        {
            **BASE,
            "type": "auto",
            "objective": (
                "Find official Python documentation explaining itertools.batched, "
                "its signature and version availability; prefer docs.python.org."
            ),
        },
    ),
    "highlights": (
        "/search",
        {
            **BASE,
            "type": "auto",
            "contents": {
                "highlights": {"query": "itertools.batched signature and version availability"}
            },
        },
    ),
    "known-url": (
        "/contents",
        {
            "ids": ["https://docs.python.org/3/library/itertools.html"],
            "text": {"maxCharacters": 1500},
            "maxAgeHours": -1,
        },
    ),
    "deep-lite": ("/search", {**BASE, "type": "deep-lite"}),
    "deep": ("/search", {**BASE, "type": "deep"}),
    "deep-reasoning": ("/search", {**BASE, "type": "deep-reasoning"}),
}
RATES = {
    "instant": "0.004",
    "fast": "0.007",
    "auto": "0.007",
    "deep-lite": "0.012",
    "deep": "0.012",
    "deep-reasoning": "0.015",
}
PUBLIC_SOURCES = {
    "rest-openapi": "https://exa.ai/docs/exa-spec.json",
    "team-openapi": "https://exa.ai/docs/team-management-spec.yaml",
    "docs-index": "https://exa.ai/docs/llms.txt",
    "pricing": "https://exa.ai/docs/admin/pricing.md",
    "mcp-guide": "https://exa.ai/docs/get-started/exa-mcp.md",
    "sdk-python-version": "https://pypi.org/pypi/exa-py/json",
    "sdk-js-version": "https://registry.npmjs.org/exa-js/latest",
    "mcp-package-version": "https://registry.npmjs.org/exa-mcp-server/latest",
}


def now():
    return datetime.now(UTC).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    # Credentials are stripped before any file write, even in the ignored directory.
    key = os.environ.get("EXA_API_KEY", "")
    if key and key.encode() in data:
        raise ValueError("credential rejected at artifact boundary")
    path.write_bytes(data)
    return digest(data)


def sanitize(value, secret=""):
    """Remove credentials/account/session data recursively, including echoed strings."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if re.search(
                r"api.?key|authorization|cookie|token|secret|session|useridentifier|email|phone",
                k,
                re.I,
            ):
                out[k] = "[REDACTED]"
            else:
                out[sanitize(k, secret)] = sanitize(v, secret)
        return out
    if isinstance(value, list):
        return [sanitize(v, secret) for v in value]
    if isinstance(value, str):
        if secret:
            for form in {
                secret,
                urllib.parse.quote(secret, safe=""),
                urllib.parse.quote_plus(secret),
            }:
                value = value.replace(form, "[REDACTED]")
        value = re.sub(r"(?i)(bearer\s+)[^\s\"']+", r"\1[REDACTED]", value)
        value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REDACTED]", value)
        return value
    return value


def shape(value):
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return {"type": "array", "length": len(value), "items": [shape(v) for v in value[:3]]}
    if isinstance(value, str):
        return {"type": "string", "characters": len(value), "sha256": digest(value.encode())}
    return {"type": type(value).__name__}


def projection(body):
    """Legally conservative factual representation; no page text/title/author persisted."""
    if not isinstance(body, dict):
        return {"shape": shape(body)}
    out = {"shape": shape(body)}
    for k in (
        "requestId",
        "costDollars",
        "searchTime",
        "resolvedSearchType",
        "statuses",
        "error",
        "code",
    ):
        if k in body:
            # Error messages and status strings can echo arbitrary source material.
            out[k] = body[k] if k not in ("error", "statuses") else shape(body[k])
    out["results"] = []
    for item in body.get("results", []):
        if not isinstance(item, dict):
            continue
        url = urllib.parse.urlsplit(item.get("url", ""))
        out["results"].append(
            {
                "host": url.hostname,
                "url_sha256": digest(item.get("url", "").encode()),
                "fields": sorted(item),
                "publishedDate": item.get("publishedDate"),
                "content": {
                    k: shape(item[k]) for k in ("text", "highlights", "summary") if k in item
                },
            }
        )
    return out


def reserve_cost(endpoint, request):
    """Only reviewed shapes: <=3 results, no summaries/subpages/synthesis/extras.

    2x (published base + one content-type per possible page) conservatively covers
    the search-content tariff ambiguity and a 100% contingency. No free-credit offset.
    This is a tariff-based ceiling, not a contractual provider-side spending cap.
    """
    if (endpoint, request) not in CASES.values():
        raise ValueError("operation is outside reviewed synthetic matrix")
    if endpoint == "/contents":
        return Decimal("0.002")
    return (Decimal(RATES[request["type"]]) + Decimal("0.003")) * 2


class Ledger:
    """Fsync append-only hash chain, with cross-process admission lock.

    A reservation permanently consumes its maximum. Crashes, errors, estimates,
    and missing receipts never release exposure. Exported prefix seeds new clones.
    """

    def __init__(self, path, snapshot=None):
        self.path = Path(path)
        self.snapshot = snapshot

    @contextlib.contextmanager
    def locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(".lock")
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise ValueError(
                "ledger locked; inspect interrupted run before removing stale lock"
            ) from None
        try:
            os.write(fd, str(os.getpid()).encode())
            os.fsync(fd)
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def events(self):
        raw = self.path.read_bytes() if self.path.exists() else b""
        seed = self.snapshot.read_bytes() if self.snapshot and self.snapshot.exists() else b""
        if seed and not raw:
            # Must be called under locked() for mutation.
            with self.path.open("xb") as f:
                f.write(seed)
                f.flush()
                os.fsync(f.fileno())
            raw = seed
        if seed and not raw.startswith(seed):
            raise ValueError(
                "ledger does not extend committed snapshot; refusing reset or divergence"
            )
        if raw and not raw.endswith(b"\n"):
            raise ValueError("partial ledger write; all paid operations blocked")
        result, prev = [], "0" * 64
        for line in raw.splitlines():
            event = json.loads(line)
            checksum = event.pop("sha256")
            if (
                event["seq"] != len(result) + 1
                or event["previous"] != prev
                or digest(encode(event)) != checksum
            ):
                raise ValueError("invalid ledger chain; paid operations blocked")
            event["sha256"] = checksum
            result.append(event)
            prev = checksum
        return result

    def append(self, events, **fields):
        event = {
            "seq": len(events) + 1,
            "previous": events[-1]["sha256"] if events else "0" * 64,
            "timestamp": now(),
            **fields,
        }
        event["sha256"] = digest(encode(event))
        with self.path.open("ab") as f:
            f.write(encode(event) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        return event

    @staticmethod
    def exposure(events):
        return sum(
            (Decimal(e["reserve_usd"]) for e in events if e["kind"] == "reserve"), Decimal(0)
        )

    def reserve(self, operation, fingerprint, amount):
        amount = Decimal(amount)
        if not amount.is_finite() or amount < 0:
            raise ValueError("invalid reservation")
        with self.locked():
            events = self.events()
            if any(
                e["kind"] == "reserve"
                and (e["operation"] == operation or e["fingerprint"] == fingerprint)
                for e in events
            ):
                return None  # Includes dispatch-without-response and crash-before-dispatch.
            if amount and any(e["kind"] == "seal" for e in events):
                raise ValueError(
                    "initial tranche sealed; new authorization and reviewed change required"
                )
            total = self.exposure(events) + amount
            if total > TRANCHE or total > OVERALL:
                raise ValueError("cumulative worst-case exposure exceeds authorized ceiling")
            if any(e["kind"] == "outcome" and e.get("cost_bound_breached") for e in events):
                raise ValueError(
                    "provider estimate breached reservation; all further calls blocked"
                )
            return self.append(
                events,
                kind="reserve",
                operation=operation,
                fingerprint=fingerprint,
                reserve_usd=str(amount),
                cumulative_usd=str(total),
                tranche_ceiling_usd=str(TRANCHE),
                overall_ceiling_usd=str(OVERALL),
            )

    def record(self, **fields):
        with self.locked():
            return self.append(self.events(), **fields)

    def export(self, destination):
        with self.locked():
            events = self.events()
            destination.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                destination.write_bytes(self.path.read_bytes())
            return {
                "cumulative_reserved_usd": str(self.exposure(events)),
                "remaining_tranche_usd": str(TRANCHE - self.exposure(events)),
                "sealed": any(e["kind"] == "seal" for e in events),
                "events": len(events),
            }


def default_ledger():
    # Fixed authorization identity shared across working trees/clones on this user.
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local")))
    return Ledger(
        base / "PII-Research-Budgets" / "exa-atlas-2026-10-10" / "ledger.jsonl",
        ROOT / "evidence" / "budget-ledger.jsonl",
    )


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def exchange(url, payload=None, authenticated=False, extra_headers=None):
    """Exactly one HTTP attempt; no redirects or automatic retries.

    Response payload lives in memory only. Never print request headers or exceptions.
    """
    host = urllib.parse.urlsplit(url).hostname
    if authenticated and (
        host not in ("api.exa.ai", "mcp.exa.ai") or not url.startswith("https://")
    ):
        raise ValueError("credential destination rejected")
    headers = {"User-Agent": "PII-Atlas-Verification-POC/0.1", **(extra_headers or {})}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if authenticated:
        key = os.environ.get("EXA_API_KEY")
        if not key:
            raise ValueError("EXA_API_KEY is unavailable")
        headers["x-api-key"] = key
    req = urllib.request.Request(
        url, data=encode(payload) if payload is not None else None, headers=headers
    )
    started, clock = now(), time.monotonic()
    try:
        response = urllib.request.build_opener(NoRedirect).open(req, timeout=90)
    except urllib.error.HTTPError as e:
        response = e  # Preserve HTTP error body without another attempt.
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {
            "started_at": started,
            "finished_at": now(),
            "elapsed_ms": round((time.monotonic() - clock) * 1000, 2),
            "http_status": None,
            "headers": {},
            "body": b"",
            "transport_error": type(e).__name__,
        }
    with response:
        try:
            body = response.read(8_000_001)
        except (TimeoutError, OSError) as e:
            return {
                "started_at": started,
                "finished_at": now(),
                "elapsed_ms": round((time.monotonic() - clock) * 1000, 2),
                "http_status": response.status if hasattr(response, "status") else response.code,
                "headers": dict(response.headers),
                "body": b"",
                "transport_error": type(e).__name__,
            }
        truncated = len(body) > 8_000_000
        return {
            "started_at": started,
            "finished_at": now(),
            "elapsed_ms": round((time.monotonic() - clock) * 1000, 2),
            "http_status": response.status if hasattr(response, "status") else response.code,
            "headers": dict(response.headers),
            "body": body,
            "truncated": truncated,
        }


def parse_response(result):
    text = result["body"].decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Streamable HTTP MCP can answer in SSE. One RPC per HTTP request.
        for data in text.splitlines():
            if data.startswith("data: "):
                try:
                    candidate = json.loads(data[6:])
                except json.JSONDecodeError:
                    continue
                if isinstance(candidate, dict) and ("result" in candidate or "error" in candidate):
                    return candidate
        return {"unparsed_body": shape(text)}


def estimate(body):
    try:
        value = Decimal(str(body["costDollars"]["total"]))
        return value if value.is_finite() and value >= 0 else None
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None


def capture(
    operation,
    capability,
    url,
    request,
    reservation,
    ledger,
    *,
    authenticated=False,
    classification="EXECUTED",
    catalog=False,
    extra_headers=None,
    transport=exchange,
):
    """Reserve durably before dispatch; safe duplicate returns without network."""
    key = os.environ.get("EXA_API_KEY", "")
    if authenticated and not key:
        raise ValueError("EXA_API_KEY is unavailable")
    fingerprint = digest(encode({"url": url, "body": request, "auth": authenticated}))
    admission = ledger.reserve(operation, fingerprint, reservation)
    if admission is None:
        print(f"{operation}: already reserved; replay skipped (no network)")
        return None
    result = transport(url, request, authenticated, extra_headers)
    body = sanitize(parse_response(result), key)
    cost = estimate(body)
    safe_output = body if catalog else projection(body)
    directory = ROOT / "evidence" / operation
    request_artifact = {
        "method": "GET" if request is None else "POST",
        "url": url,
        "body": request,
        "auth_mode": "api-key-header" if authenticated else "keyless",
    }
    req_hash = save(directory / "request.json", sanitize(request_artifact, key))
    res_hash = save(directory / "response.json", safe_output)
    headers = {k.lower(): v for k, v in result["headers"].items()}
    rpc_status = "error" if "error" in body else "result" if "result" in body else None
    event = ledger.record(
        kind="outcome",
        operation=operation,
        reserve_seq=admission["seq"],
        http_status=result["http_status"],
        rpc_status=rpc_status,
        estimated_usd=str(cost) if cost is not None else None,
        cost_bound_breached=cost is not None and cost > reservation,
        settlement="UNRECONCILED_FULL_RESERVATION_RETAINED",
    )
    manifest = {
        "evidence_id": operation,
        "provider": "Exa",
        "capability": capability,
        "classification": classification,
        "source_url": url,
        "auth_mode": request_artifact["auth_mode"],
        "started_at": result["started_at"],
        "finished_at": result["finished_at"],
        "elapsed_ms": result["elapsed_ms"],
        "http_status": result["http_status"],
        "rpc_status": rpc_status,
        "provider_request_id": body.get("requestId") or headers.get("x-request-id"),
        "provider_estimated_usd": str(cost) if cost is not None else None,
        "response_headers": sanitize(
            {
                k: v
                for k, v in headers.items()
                if k
                in (
                    "content-type",
                    "date",
                    "x-request-id",
                    "x-exa-request-id",
                    "server",
                    "mcp-protocol-version",
                )
            },
            key,
        ),
        "ledger": {
            "reserve_seq": admission["seq"],
            "outcome_seq": event["seq"],
            "reserve_usd": str(reservation),
        },
        "sha256": {
            "request.json": req_hash,
            "response.json": res_hash,
            "wire_response": digest(result["body"]),
        },
        "sanitization": {
            "credentials": (
                "recursive key/string redaction; headers allowlisted; no session IDs retained"
            ),
            "third_party_content": "not retained; factual field shapes, lengths and hashes only"
            if not catalog
            else "machine-readable capability definitions retained",
            "raw_storage": "wire response processed in memory only; no raw page material persisted",
        },
        "transport_error": result.get("transport_error"),
        "truncated": result.get("truncated", False),
        "limitations": [
            "Single observation, not a quality benchmark.",
            "Estimated cost is not an invoice; full reservation remains exposed.",
            "Body representation omits page material; wire hash is not a recoverable raw artifact.",
        ],
    }
    save(directory / "manifest.json", manifest)
    (directory / "observations.md").write_text(
        f"# {operation}\n\nActual HTTP status: {result['http_status']}; RPC status: {rpc_status}.\n"
        "See request.json for exact synthetic input and response.json for retained output.\n"
        "Acceptance alone does not prove that a parameter influenced retrieval.\n",
        encoding="utf-8",
        newline="\n",
    )
    ledger.export(ROOT / "evidence" / "budget-ledger.jsonl")
    print(f"{operation}: HTTP {result['http_status']}; estimate {cost}; reserved {reservation} USD")
    # Session ID is returned only in memory for the next request.
    return result, body


def capture_sources(ledger):
    for name, url in PUBLIC_SOURCES.items():
        operation = f"EXA-DOC-{name}"
        # Source representations: only OpenAPI/schema structures are published;
        # full documentation and package registry bodies remain ignored locally.
        fingerprint = digest(encode({"source": url}))
        admission = ledger.reserve(operation, fingerprint, Decimal(0))
        if admission is None:
            print(f"{operation}: source already captured")
            continue
        result = exchange(url)
        raw = result["body"]
        safe = sanitize(raw.decode("utf-8", errors="replace"), os.environ.get("EXA_API_KEY", ""))
        local = ROOT / ".local" / "sources" / f"{name}.txt"
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_text(safe, encoding="utf-8")
        artifact = {
            "evidence_id": operation,
            "request": {"method": "GET", "url": url, "auth_mode": "none"},
            "source_url": url,
            "http_status": result["http_status"],
            "started_at": result["started_at"],
            "finished_at": result["finished_at"],
            "elapsed_ms": result["elapsed_ms"],
            "wire_sha256": digest(raw),
            "classification": "DOC",
            "transport_error": result.get("transport_error"),
            "version": None,
            "capture_policy": (
                "documentation prose local only; schema subset and metadata committed"
            ),
            "sanitization": (
                "credential-string redaction; documentation prose/examples "
                "excluded from public schema"
            ),
        }
        if result["http_status"] == 200:
            if name == "rest-openapi":
                spec = json.loads(safe)
                artifact["version"] = spec.get("info")

                # Whole functional schemas, remove only examples and descriptions.
                def structural(v):
                    if isinstance(v, dict):
                        return {
                            k: structural(x)
                            for k, x in v.items()
                            if k
                            not in ("description", "example", "examples", "externalDocs", "summary")
                        }
                    return [structural(x) for x in v] if isinstance(v, list) else v

                schema = structural(spec)
                artifact["schema_sha256"] = save(ROOT / "schemas" / "rest-openapi.json", schema)
                artifact["paths"] = sorted(spec.get("paths", {}))
            elif name == "team-openapi":
                artifact["limitation"] = (
                    "YAML captured locally and hashed; not parsed (no YAML dependency). "
                    "No team API invocation."
                )
            elif "version" in name:
                package = json.loads(safe)
                if name == "sdk-python-version":
                    info = package["info"]
                    artifact.update(
                        version=info["version"],
                        name=info["name"],
                        license=info.get("license"),
                        urls=info.get("project_urls"),
                    )
                else:
                    artifact.update(
                        version=package.get("version"),
                        name=package.get("name"),
                        license=package.get("license"),
                        gitHead=package.get("gitHead"),
                        repository=package.get("repository"),
                        integrity=package.get("dist", {}).get("integrity"),
                    )
        outcome = ledger.record(
            kind="outcome",
            operation=operation,
            reserve_seq=admission["seq"],
            http_status=result["http_status"],
            estimated_usd=None,
            settlement="PUBLIC_METADATA_NO_PAID_OPERATION",
        )
        artifact["ledger"] = {
            "reserve_seq": admission["seq"],
            "outcome_seq": outcome["seq"],
            "reserve_usd": "0",
        }
        save(ROOT / "schemas" / f"{name}-manifest.json", artifact)
        ledger.export(ROOT / "evidence" / "budget-ledger.jsonl")
        print(f"{operation}: HTTP {result['http_status']}")


def discover(ledger, authenticated=False, advanced=False):
    # initialize/tools/list/initialized have no search/contents/agent invocation.
    # Keyless documented free. Authenticated discovery intentionally disabled until
    # explicit provider confirmation of zero-billing metadata operations is captured.
    if authenticated:
        raise ValueError(
            "authenticated MCP discovery skipped: zero-cost billing not explicitly confirmed"
        )
    selection = "?tools=web_search_exa,web_fetch_exa,web_search_advanced_exa" if advanced else ""
    url = "https://mcp.exa.ai/mcp" + selection
    prefix = "EXA-MCP-keyless-" + ("advanced" if advanced else "default")
    headers = {"Accept": "application/json, text/event-stream"}
    rpc = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "pib-exa-verification-poc", "version": "0.1.0"},
        },
    }
    first = capture(
        prefix + "-initialize",
        "MCP initialization",
        url,
        rpc,
        Decimal(0),
        ledger,
        classification="DISCOVERED",
        catalog=True,
        extra_headers=headers,
    )
    if first is None:
        return
    result, body = first
    if result["http_status"] != 200 or "result" not in body:
        return
    version = body["result"].get("protocolVersion", PROTOCOL)
    headers["MCP-Protocol-Version"] = version
    for k, v in result["headers"].items():
        if k.lower() == "mcp-session-id":
            headers["Mcp-Session-Id"] = v
    capture(
        prefix + "-initialized",
        "MCP initialized notification",
        url,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        Decimal(0),
        ledger,
        classification="DISCOVERED",
        catalog=True,
        extra_headers=headers,
    )
    response = capture(
        prefix + "-tools-list",
        "Live MCP catalog",
        url,
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        Decimal(0),
        ledger,
        classification="DISCOVERED",
        catalog=True,
        extra_headers=headers,
    )
    if response and "result" in response[1]:
        save(ROOT / "schemas" / (prefix + "-tools.json"), response[1]["result"])


def capture_sdk(ledger):
    """Inspect a checksum-pinned MIT Python wheel without installing/executing it."""
    package = json.loads(
        (ROOT / ".local/sources/sdk-python-version.txt").read_text(encoding="utf-8")
    )
    wheel = next(x for x in package["urls"] if x["filename"].endswith(".whl"))
    url = wheel["url"]
    if urllib.parse.urlsplit(url).hostname != "files.pythonhosted.org":
        raise ValueError("unexpected SDK artifact destination")
    operation = "EXA-SRC-sdk-python-release"
    admission = ledger.reserve(operation, digest(encode(wheel)), Decimal(0))
    if admission is None:
        print(f"{operation}: source already captured")
        return
    result = exchange(url)
    if result["http_status"] != 200 or digest(result["body"]) != wheel["digests"]["sha256"]:
        raise ValueError("SDK release integrity check failed")
    with zipfile.ZipFile(io.BytesIO(result["body"])) as archive:
        source = archive.read("exa_py/api.py")
    tree = ast.parse(source)
    inventory = {
        "classification": "SRC",
        "package": "exa-py",
        "version": package["info"]["version"],
        "source_url": url,
        "started_at": result["started_at"],
        "finished_at": result["finished_at"],
        "http_status": result["http_status"],
        "wheel_sha256": digest(result["body"]),
        "source_sha256": digest(source),
        "installed_or_executed": False,
        "definitions": {},
    }
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and (
            "Options" in node.name or "Result" in node.name or node.name == "Exa"
        ):
            fields, methods = {}, {}
            for entry in node.body:
                if isinstance(entry, ast.AnnAssign) and isinstance(entry.target, ast.Name):
                    fields[entry.target.id] = ast.unparse(entry.annotation)
                if isinstance(entry, ast.FunctionDef | ast.AsyncFunctionDef) and entry.name in (
                    "search",
                    "search_and_contents",
                    "get_contents",
                    "answer",
                    "find_similar",
                ):
                    methods[entry.name] = ast.unparse(entry.args)
            if fields or methods:
                inventory["definitions"][node.name] = {"fields": fields, "methods": methods}
    outcome = ledger.record(
        kind="outcome",
        operation=operation,
        reserve_seq=admission["seq"],
        http_status=200,
        estimated_usd=None,
        settlement="PUBLIC_METADATA_NO_PAID_OPERATION",
    )
    inventory["evidence_id"] = operation
    inventory["ledger"] = {
        "reserve_seq": admission["seq"],
        "outcome_seq": outcome["seq"],
        "reserve_usd": "0",
    }
    save(ROOT / "schemas/sdk-python-release-definitions.json", inventory)
    ledger.export(ROOT / "evidence/budget-ledger.jsonl")
    print(f"{operation}: release {inventory['version']}; verified wheel checksum; no SDK execution")


def plan():
    rows = [
        {
            "case": k,
            "endpoint": path,
            "request": copy.deepcopy(req),
            "reserve_usd": str(reserve_cost(path, req)),
        }
        for k, (path, req) in CASES.items()
    ]
    return {
        "tranche_ceiling_usd": str(TRANCHE),
        "overall_ceiling_usd": str(OVERALL),
        "pricing_source": TARIFF,
        "pricing_review_date": "2026-10-10",
        "reservation_method": (
            "2x published base plus one content-type per possible page; "
            "estimates never release reservations"
        ),
        "basket_reservation_usd": str(sum(Decimal(x["reserve_usd"]) for x in rows)),
        "cases": rows,
        "skipped": {
            "authenticated_mcp_discovery": "No explicit zero-billing confirmation",
            "mcp_tool_execution": "Hosted retry amplification has no proven cost ceiling",
            "agent_connect_websets_monitors_batch_answer": "Outside initial execution scope",
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("plan")
    subs.add_parser("sources")
    subs.add_parser("sdk-schema")
    d = subs.add_parser("discover")
    d.add_argument("--advanced", action="store_true")
    d.add_argument("--authenticated", action="store_true")
    r = subs.add_parser("run")
    r.add_argument("case", choices=list(CASES))
    r.add_argument(
        "--execute", action="store_true", help="dispatch reviewed paid case (default is dry-run)"
    )
    subs.add_parser("budget")
    subs.add_parser("seal")
    args = parser.parse_args(argv)
    ledger = default_ledger()
    if args.command == "plan":
        print(json.dumps(plan(), indent=2))
    elif args.command == "sources":
        capture_sources(ledger)
    elif args.command == "sdk-schema":
        capture_sdk(ledger)
    elif args.command == "discover":
        discover(ledger, args.authenticated, args.advanced)
    elif args.command == "run":
        path, req = CASES[args.case]
        amount = reserve_cost(path, req)
        if not args.execute:
            print(
                json.dumps(
                    {
                        "case": args.case,
                        "request": req,
                        "reserve_usd": str(amount),
                        "dispatched": False,
                    },
                    indent=2,
                )
            )
        else:
            capture(
                "EXA-EXEC-" + args.case,
                args.case,
                "https://api.exa.ai" + path,
                req,
                amount,
                ledger,
                authenticated=True,
            )
    elif args.command == "seal":
        ledger.record(
            kind="seal", reason="Initial authorized tranche complete; no automatic expansion"
        )
        print(json.dumps(ledger.export(ROOT / "evidence" / "budget-ledger.jsonl")))
    elif args.command == "budget":
        print(json.dumps(ledger.export(ROOT / "evidence" / "budget-ledger.jsonl")))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
        # Exception details may contain provider/credential material; never print them.
        print(
            f"Blocked: {type(e).__name__}. Inspect ledger/artifacts; no automatic retry.",
            file=sys.stderr,
        )
        sys.exit(2)
