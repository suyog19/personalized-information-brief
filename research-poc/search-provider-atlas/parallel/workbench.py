"""Independent Parallel verification. Standard library; no application imports."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANCHE = Decimal("0.15")
OVERALL = Decimal("0.50")
PROTOCOL = "2025-03-26"
QUERY = "Python itertools batched official documentation"
OBJECTIVE = (
    "Find official Python documentation for itertools.batched signature and version availability."
)
URL = "https://docs.python.org/3/library/itertools.html"
BASE = {
    "search_queries": [QUERY],
    "max_chars_total": 1500,
    "advanced_settings": {"max_results": 3, "excerpt_settings": {"max_chars_per_result": 500}},
}
CASES = {
    m: ("/v1/search", {**BASE, "mode": m}, "0.002" if m in ("turbo", "fast") else "0.010")
    for m in ("turbo", "fast", "basic", "advanced")
}
CASES.update(
    {
        "objective": ("/v1/search", {**BASE, "mode": "fast", "objective": OBJECTIVE}, "0.002"),
        "complementary": (
            "/v1/search",
            {
                **BASE,
                "mode": "fast",
                "objective": OBJECTIVE,
                "search_queries": [QUERY, "itertools batched strict Python version"],
            },
            "0.002",
        ),
        "source-freshness": (
            "/v1/search",
            {
                **BASE,
                "mode": "advanced",
                "objective": OBJECTIVE,
                "advanced_settings": {
                    **BASE["advanced_settings"],
                    "source_policy": {
                        "include_domains": ["docs.python.org/3"],
                        "after_date": "2024-01-01",
                    },
                    "fetch_policy": {
                        "max_age_seconds": 86400,
                        "timeout_seconds": 15,
                        "disable_cache_fallback": False,
                    },
                },
            },
            "0.010",
        ),
        "exclude-location": (
            "/v1/search",
            {
                **BASE,
                "mode": "fast",
                "advanced_settings": {
                    **BASE["advanced_settings"],
                    "source_policy": {"exclude_domains": ["reddit.com", "stackoverflow.com"]},
                    "location": "in",
                },
            },
            "0.002",
        ),
        "extract": (
            "/v1/extract",
            {
                "urls": [URL],
                "objective": OBJECTIVE,
                "max_chars_total": 1500,
                "advanced_settings": {
                    "excerpt_settings": {"max_chars_per_result": 1500},
                    "full_content": {"max_chars_per_result": 2000},
                    "fetch_policy": {
                        "max_age_seconds": 600,
                        "timeout_seconds": 15,
                        "disable_cache_fallback": True,
                    },
                },
            },
            "0.002",
        ),
        "image-fast": (
            "/v1/images/search",
            {
                "search_queries": ["Golden Gate Bridge daylight"],
                "mode": "fast",
                "advanced_settings": {"max_results": 2},
            },
            "0.002",
        ),
    }
)


def now():
    return datetime.now(UTC).isoformat()


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def credential():
    # Read HKCU directly. Never trust a process-level override or print the value.
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        value, _ = winreg.QueryValueEx(k, "PARALLEL_API_KEY")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing user credential")
    return value


def sanitize(value, secret=""):
    if isinstance(value, dict):
        return {
            sanitize(k, secret): "[REDACTED]"
            if re.search(r"api.?key|authorization|cookie|token|secret|session|email|phone", k, re.I)
            else sanitize(v, secret)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize(v, secret) for v in value]
    if isinstance(value, str):
        if secret:
            for s in (secret, urllib.parse.quote(secret, safe=""), urllib.parse.quote_plus(secret)):
                value = value.replace(s, "[REDACTED]")
        value = re.sub(r'(?i)bearer\s+[^\s"\']+', "Bearer [REDACTED]", value)
        return re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REDACTED]", value)
    return value


def save(path, value, secret=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    b = encode(value) + b"\n"
    if secret and secret.encode() in b:
        raise ValueError("secret at artifact boundary")
    with path.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    return digest(b)


class Ledger:
    """Durable retained reservations, hash chain, exclusive cross-process lock."""

    def __init__(self, path, snapshot=None):
        self.path = Path(path)
        self.snapshot = Path(snapshot) if snapshot else None

    @contextlib.contextmanager
    def locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(".lock")
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            os.write(fd, str(os.getpid()).encode())
            os.fsync(fd)
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def events(self):
        b = self.path.read_bytes() if self.path.exists() else b""
        floor = self.snapshot.read_bytes() if self.snapshot and self.snapshot.exists() else b""
        if floor and not b:
            with self.path.open("xb") as f:
                f.write(floor)
                f.flush()
                os.fsync(f.fileno())
            b = floor
        if floor and not b.startswith(floor):
            raise ValueError("ledger divergence")
        if b and not b.endswith(b"\n"):
            raise ValueError("partial ledger")
        rows = []
        prev = "0" * 64
        for line in b.splitlines():
            e = json.loads(line)
            h = e.pop("sha256")
            if e["seq"] != len(rows) + 1 or e["previous"] != prev or digest(encode(e)) != h:
                raise ValueError("ledger corruption")
            e["sha256"] = h
            rows.append(e)
            prev = h
        return rows

    @staticmethod
    def exposure(rows):
        return sum((Decimal(e["reserve_usd"]) for e in rows if e["kind"] == "reserve"), Decimal(0))

    def append(self, rows, **fields):
        e = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "timestamp": now(),
            **fields,
        }
        e["sha256"] = digest(encode(e))
        with self.path.open("ab") as f:
            f.write(encode(e) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        return e

    def reserve(self, operation, fingerprint, amount):
        amount = Decimal(amount)
        if not amount.is_finite() or amount < 0:
            raise ValueError("invalid amount")
        with self.locked():
            rows = self.events()
            if any(
                e["kind"] == "reserve"
                and (e["operation"] == operation or e["fingerprint"] == fingerprint)
                for e in rows
            ):
                return None
            if any(e["kind"] == "seal" for e in rows):
                raise ValueError("sealed tranche")
            total = self.exposure(rows) + amount
            if total > TRANCHE or total > OVERALL:
                raise ValueError("authorization ceiling")
            if any(e.get("bound_breached") for e in rows):
                raise ValueError("observed bound breach")
            return self.append(
                rows,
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

    def export(self):
        with self.locked():
            rows = self.events()
            out = ROOT / "evidence/budget-ledger.jsonl"
            out.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                out.write_bytes(self.path.read_bytes())
            return {
                "retained_exposure_usd": str(self.exposure(rows)),
                "tranche_ceiling_usd": str(TRANCHE),
                "overall_ceiling_usd": str(OVERALL),
                "sealed": any(e["kind"] == "seal" for e in rows),
                "billing": "UNRECONCILED; no reservation released",
                "events": len(rows),
            }


def default_ledger():
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local")))
    return Ledger(
        base / "PII-Research-Budgets/parallel-atlas-2026-10-10/ledger.jsonl",
        ROOT / "evidence/budget-ledger.jsonl",
    )


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def exchange(url, payload=None, key="", headers=None):
    parsed = urllib.parse.urlsplit(url)
    if key and (
        parsed.scheme != "https"
        or parsed.hostname not in ("api.parallel.ai", "search.parallel.ai", "task-mcp.parallel.ai")
    ):
        raise ValueError("credential destination rejected")
    h = {"User-Agent": "PII-Atlas-Parallel-Verification/0.1", **(headers or {})}
    if payload is not None:
        h["Content-Type"] = "application/json"
    if key:
        h["x-api-key" if parsed.hostname == "api.parallel.ai" else "Authorization"] = (
            key if parsed.hostname == "api.parallel.ai" else "Bearer " + key
        )
    req = urllib.request.Request(
        url, data=encode(payload) if payload is not None else None, headers=h
    )
    start = now()
    clock = time.monotonic()
    result = {"started_at": start, "http_status": None, "headers": {}, "body": b""}
    try:
        try:
            r = urllib.request.build_opener(NoRedirect).open(req, timeout=60)
        except urllib.error.HTTPError as e:
            r = e
        with r:
            result.update(http_status=r.code, headers=dict(r.headers), body=r.read(8000001))
            if len(result["body"]) > 8000000:
                result["transport_error"] = "BodyLimitExceeded"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        result["transport_error"] = type(e).__name__
    result.update(finished_at=now(), duration_ms=round((time.monotonic() - clock) * 1000, 2))
    return result


def parse(body):
    try:
        return json.loads(body)
    except (ValueError, UnicodeError):
        for line in body.decode("utf-8", errors="replace").splitlines():
            if line.startswith("data:"):
                try:
                    v = json.loads(line[5:])
                    if "result" in v or "error" in v:
                        return v
                except ValueError:
                    pass
        return {"unparsed_bytes": len(body)}


def shape(v):
    if isinstance(v, dict):
        return {k: shape(x) for k, x in v.items()}
    if isinstance(v, list):
        return {"type": "array", "length": len(v), "items": [shape(x) for x in v]}
    if isinstance(v, str):
        return {"type": "string", "characters": len(v), "sha256": digest(v.encode())}
    return {"type": type(v).__name__, "value": v}


def projection(v):
    """Keep factual metadata; source prose/images stay in memory, never on disk."""
    out = {"shape": shape(v)}
    if not isinstance(v, dict):
        return out
    for k in ("search_id", "extract_id", "entity_set_id", "usage", "warnings", "isError", "error"):
        if k in v:
            out[k] = v[k] if k not in ("error",) else shape(v[k])
    out["results"] = []
    for row in v.get("results", []):
        item = {"fields": sorted(row)}
        for k in ("url", "image_url", "source_page_url"):
            if k in row:
                item[k] = row[k]
        for k in ("publish_date", "width", "height"):
            if k in row:
                item[k] = row[k]
        for k in ("title", "excerpts", "full_content"):
            if k in row:
                item[k] = shape(row[k])
        out["results"].append(item)
    if "result" in v:
        out["rpc_result"] = projection(v["result"])
    # MCP content may encode JSON inside text; retain numeric usage from that JSON.
    for item in v.get("content", []):
        if item.get("type") == "text":
            try:
                nested = json.loads(item["text"])
            except (ValueError, KeyError):
                continue
            if isinstance(nested, dict):
                out.setdefault("embedded_json", []).append(projection(nested))
    return out


def capture(
    operation, url, payload, amount, ledger, key="", catalog=False, headers=None, transport=exchange
):
    request = {
        "url": url,
        "body": payload,
        "method": "POST",
        "auth_mode": "authenticated" if key else "keyless",
    }
    fingerprint = digest(encode(request))
    admission = ledger.reserve(operation, fingerprint, amount)
    if admission is None:
        print(operation + ": replay blocked; no dispatch")
        return None, None
    result = transport(url, payload, key, headers)
    raw = parse(result["body"])
    clean = sanitize(raw, key)
    directory = ROOT / "evidence" / operation
    req_hash = save(directory / "request.json", sanitize(request, key), key)
    res_hash = save(directory / "response.json", clean if catalog else projection(clean), key)
    event = ledger.record(
        kind="outcome",
        operation=operation,
        reserve_seq=admission["seq"],
        http_status=result["http_status"],
        transport_error=result.get("transport_error"),
        settlement="UNRECONCILED_FULL_RESERVATION_RETAINED",
    )
    manifest = {k: v for k, v in result.items() if k not in ("body", "headers")}
    manifest.update(
        evidence_id=operation,
        provider="Parallel",
        evidence_level="DISCOVERED" if catalog else "EXECUTED",
        interface_version=PROTOCOL if "/mcp" in url else "v1; OpenAPI 0.1.2",
        source_url=url,
        request_sha256=req_hash,
        response_sha256=res_hash,
        raw_response_sha256=digest(result["body"]),
        fingerprint=fingerprint,
        request_ids={
            k: v
            for k, v in result["headers"].items()
            if k.lower() in ("request-id", "x-request-id", "cf-ray")
        },
        ledger={
            "reserve_seq": admission["seq"],
            "outcome_seq": event["seq"],
            "reserve_usd": str(amount),
        },
        redactions=[
            "credentials/session/email redacted",
            "source prose retained as lengths/hashes",
        ],
        raw_storage="memory only; no raw source content or credential persisted",
        limitations=[
            "Usage is not billing proof",
            "One sample does not establish quality or freshness",
        ],
    )
    save(directory / "manifest.json", sanitize(manifest, key), key)
    (directory / "observations.md").write_text(
        f"Live {operation}: HTTP {result['http_status']}; {result['duration_ms']} ms.\n"
        "Actual sanitized input and factual output projection; see REPORT.md for interpretation.\n",
        encoding="utf-8",
    )
    ledger.export()
    print(f"{operation}: HTTP {result['http_status']}; hold ${amount}")
    return raw, result


def discover(server, authenticated=False, execute_free=False):
    if server == "task" and not authenticated:
        raise ValueError("Task requires authentication")
    if execute_free and (server != "search" or authenticated):
        raise ValueError("only documented free keyless tool calls allowed")
    key = credential() if authenticated else ""
    url = (
        "https://search.parallel.ai/mcp"
        if server == "search"
        else "https://task-mcp.parallel.ai/mcp"
    )
    prefix = "PAR-MCP-" + server + ("-auth" if authenticated else "-keyless")
    ledger = default_ledger()
    headers = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": PROTOCOL}
    init = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "pib-parallel-poc", "version": "0.1"},
        },
    }
    raw, result = capture(prefix + "-initialize", url, init, Decimal(0), ledger, key, True, headers)
    if not result or result["http_status"] != 200 or "result" not in raw:
        return
    session = next((v for k, v in result["headers"].items() if k.lower() == "mcp-session-id"), None)
    if session:
        headers["Mcp-Session-Id"] = session
    headers["MCP-Protocol-Version"] = raw["result"].get("protocolVersion", PROTOCOL)
    capture(
        prefix + "-initialized",
        url,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        Decimal(0),
        ledger,
        key,
        True,
        headers,
    )
    catalog, _ = capture(
        prefix + "-tools-list",
        url,
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        Decimal(0),
        ledger,
        key,
        True,
        headers,
    )
    if execute_free and catalog and "result" in catalog:
        tools = {t["name"] for t in catalog["result"]["tools"]}
        calls = [
            ("web_search", {"objective": OBJECTIVE, "search_queries": [QUERY]}),
            ("web_fetch", {"urls": [URL], "objective": OBJECTIVE, "full_content": False}),
        ]
        for i, (name, args) in enumerate(calls, 3):
            if name in tools:
                capture(
                    prefix + "-" + name,
                    url,
                    {
                        "jsonrpc": "2.0",
                        "id": i,
                        "method": "tools/call",
                        "params": {"name": name, "arguments": args},
                    },
                    Decimal(0),
                    ledger,
                    headers=headers,
                )


def plan():
    return {
        "tranche_usd": str(TRANCHE),
        "overall_usd": str(OVERALL),
        "reservation_method": (
            "2x published fixed tariff; <=3 Search results, bounded excerpts; "
            "one URL Extract; <=2 images"
        ),
        "pricing_source": "https://docs.parallel.ai/getting-started/pricing",
        "cases": {
            k: {"endpoint": p, "request": r, "reserve_usd": a} for k, (p, r, a) in CASES.items()
        },
        "basket_reservation_usd": str(sum(Decimal(a) for _, _, a in CASES.values())),
        "mcp_execution": (
            "keyless documented free only; authenticated tools skipped: "
            "unknown hosted amplification"
        ),
        "excluded": "Task, FindAll, Monitor, Responses, Entity/people data, third-party enrichment",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("plan")
    sub.add_parser("budget")
    sub.add_parser("seal")
    r = sub.add_parser("run")
    r.add_argument("case", choices=CASES)
    r.add_argument("--execute", action="store_true")
    d = sub.add_parser("discover")
    d.add_argument("server", choices=["search", "task"])
    d.add_argument("--authenticated", action="store_true")
    d.add_argument("--execute-free", action="store_true")
    a = p.parse_args()
    ledger = default_ledger()
    if a.command == "plan":
        print(json.dumps(plan(), indent=2))
    elif a.command == "run":
        path, body, amount = CASES[a.case]
        if a.execute:
            capture(
                "PAR-EXEC-" + a.case,
                "https://api.parallel.ai" + path,
                body,
                Decimal(amount),
                ledger,
                credential(),
            )
        else:
            print(
                json.dumps(
                    {"path": path, "body": body, "hold_usd": amount, "dispatched": False}, indent=2
                )
            )
    elif a.command == "discover":
        discover(a.server, a.authenticated, a.execute_free)
    else:
        if a.command == "seal":
            ledger.record(
                kind="seal",
                reason="First tranche complete; remaining $0.35 not authorized for dispatch",
            )
        print(json.dumps(ledger.export(), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, ArithmeticError) as e:
        print("Blocked: " + type(e).__name__ + ". No retry; inspect ledger and evidence.")
        raise SystemExit(2) from None
