"""One-shot authenticated hosted MCP basket, with explicit unknown-charge acceptance.

No source retry count becomes a guaranteed bound. The full $0.15 accounting hold
is permanent; true maximum financial exposure remains unknown. No local server.
"""

import json
import os
import re
import sys
from decimal import Decimal
from urllib.parse import urlsplit

import hosted_mcp as h
import workbench as w

ADVANCED = h.ENDPOINT + "?tools=web_search_exa,web_fetch_exa,web_search_advanced_exa,agent_run"
APPROVAL = h.ROOT / "risk-acceptance.json"


def metadata(value, secret):
    """Preserve schema property names, redacting secrets in strings recursively."""
    if isinstance(value, dict):
        return {w.sanitize(k, secret): metadata(v, secret) for k, v in value.items()}
    if isinstance(value, list):
        return [metadata(v, secret) for v in value]
    return w.sanitize(value, secret)


def project(body):
    """Factual, legally conservative representation of actual tool output."""
    result = body.get("result", {})
    output = {
        "jsonrpc": body.get("jsonrpc"),
        "id": body.get("id"),
        "shape": w.shape(body),
        "rpc_error_code": body.get("error", {}).get("code"),
    }
    if not isinstance(result, dict):
        return output
    output["mcp_usage"] = result.get("_meta", {}).get("ai.exa/usage")
    output["isError"] = result.get("isError")
    output["content"] = []
    for block in result.get("content", []):
        item = {"type": block.get("type"), "shape": w.shape(block)}
        item["search_time"] = block.get("_meta", {}).get("searchTime")
        if block.get("type") == "text":
            text = block.get("text", "")
            urls = re.findall(r"https?://[^\s<>\"'\])]+", text)
            item["source_references"] = [
                {"host": urlsplit(url).hostname, "url_sha256": w.digest(url.encode())}
                for url in dict.fromkeys(urls)
            ]
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                item["provider_metadata"] = w.projection(parsed)
        output["content"].append(item)
    if isinstance(result.get("structuredContent"), dict):
        output["structuredContent"] = w.projection(result["structuredContent"])
    return output


def observed_cost(body):
    result = body.get("result", {})
    if not isinstance(result, dict):
        return None
    usage = result.get("_meta", {}).get("ai.exa/usage", {})
    if isinstance(usage, dict) and "costDollars" in usage:
        try:
            cost = Decimal(str(usage["costDollars"]))
            if cost.is_finite() and cost >= 0:
                return cost
        except ArithmeticError:
            pass
    cost = w.estimate(result.get("structuredContent", {}))
    if cost is not None:
        return cost
    for block in result.get("content", []):
        if block.get("type") == "text":
            try:
                value = json.loads(block.get("text", ""))
            except json.JSONDecodeError:
                continue
            cost = w.estimate(value)
            if cost is not None:
                return cost
    return None


def validate(arguments, schema):
    """Validate the simple discovered schemas; unknown schema constructs fail closed."""
    supported = {
        "$schema",
        "type",
        "properties",
        "required",
        "additionalProperties",
        "description",
        "enum",
        "minimum",
        "maximum",
        "minLength",
        "maxLength",
        "items",
    }
    if set(schema) - supported:
        raise ValueError("unsupported discovered schema construct")
    kind = schema.get("type")
    types = {
        "object": dict,
        "array": list,
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
    }
    if kind not in types or not isinstance(arguments, types[kind]):
        raise ValueError("argument type mismatch")
    if kind in ("number", "integer") and isinstance(arguments, bool):
        raise ValueError("boolean is not a numeric argument")
    if "enum" in schema and arguments not in schema["enum"]:
        raise ValueError("argument outside enum")
    if kind == "object":
        if set(schema.get("required", [])) - set(arguments):
            raise ValueError("missing required argument")
        properties = schema.get("properties", {})
        if set(arguments) - set(properties):
            raise ValueError("unknown argument")
        for key, value in arguments.items():
            validate(value, properties[key])
    if kind == "array":
        for value in arguments:
            validate(value, schema["items"])
    for key, direction in (("minimum", -1), ("maximum", 1), ("minLength", -1), ("maxLength", 1)):
        if key in schema:
            value = len(arguments) if key.endswith("Length") else arguments
            if (value - schema[key]) * direction > 0:
                raise ValueError("argument outside discovered bounds")


class Session:
    def __init__(self, book, reservation, transport=w.exchange):
        self.book, self.reservation, self.transport = book, reservation, transport
        self.sent = set()
        self.estimated = Decimal(0)
        self.ambiguous = False
        self.rows = []

    def rpc(self, operation, url, request, headers, *, version=None, server=None, schema=None):
        if self.ambiguous or self.estimated >= h.CEILING:
            raise ValueError("ambiguous transport or reported cost fences further dispatch")
        if operation in self.sent or len(self.sent) >= 9:
            raise ValueError("fixed basket exhausted or duplicate operation")
        if url not in (h.ENDPOINT, ADVANCED):
            raise ValueError("official hosted endpoint required")
        method = request.get("method")
        if method not in ("initialize", "notifications/initialized", "tools/list", "tools/call"):
            raise ValueError("operation outside scope")
        tool = request.get("params", {}).get("name") if method == "tools/call" else None
        if method == "tools/call":
            case = operation.removeprefix("EXA-HMCP-test-")
            if case not in h.CASES or (tool, request["params"].get("arguments")) != h.CASES[case]:
                raise ValueError("Agent/unknown or unreviewed tool call forbidden")
            if schema is None:
                raise ValueError("live schema required")
            validate(request["params"]["arguments"], schema)
        # Durable intent precedes dispatch. Entire session is already reserved and replay-fenced.
        intent = self.book.record(
            kind="dispatch-intent",
            tranche_id=h.TRANCHE_ID,
            operation=operation,
            reserve_seq=self.reservation["seq"],
            request_fingerprint=w.digest(w.encode(request)),
        )
        self.sent.add(operation)
        response = self.transport(url, request, True, headers)
        self.ambiguous = bool(response.get("transport_error") or response.get("truncated"))
        secret = os.environ.get("EXA_API_KEY", "")
        body = metadata(w.parse_response(response), secret)
        if not isinstance(body, dict):
            body = {"non_object_response": w.shape(body)}
        if "id" in request and body.get("id") != request["id"]:
            self.ambiguous = True
        directory = h.ROOT / "evidence" / operation
        input_artifact = {
            "method": "POST",
            "url": url,
            "body": request,
            "auth_mode": "api-key-header",
            "headers": w.sanitize(headers, secret),
        }
        request_hash = w.save(directory / "request.json", input_artifact)
        response_hash = w.save(directory / "response.json", project(body) if tool else body)
        cost = observed_cost(body)
        if cost is not None:
            self.estimated += cost
        outcome = self.book.record(
            kind="outcome",
            tranche_id=h.TRANCHE_ID,
            operation=operation,
            reserve_seq=self.reservation["seq"],
            estimated_usd=str(cost) if cost is not None else None,
            http_status=response["http_status"],
            settlement="UNRECONCILED_UNKNOWN_MAXIMUM_FULL_HOLD_RETAINED",
        )
        manifest = {
            "evidence_id": operation,
            "classification": "EXECUTED" if tool else "DISCOVERED",
            "tranche_id": h.TRANCHE_ID,
            "tool": tool,
            "input_schema": schema,
            "server_info": server or body.get("result", {}).get("serverInfo"),
            "protocol_version": version or body.get("result", {}).get("protocolVersion"),
            "started_at": response["started_at"],
            "finished_at": response["finished_at"],
            "elapsed_ms": response["elapsed_ms"],
            "http_status": response["http_status"],
            "rpc_error": "error" in body,
            "tool_error": body.get("result", {}).get("isError"),
            "transport_error": response.get("transport_error"),
            "ambiguous": self.ambiguous,
            "provider_estimated_usd": str(cost) if cost is not None else None,
            "response_headers": {
                k: metadata(v, secret)
                for k, v in response["headers"].items()
                if k.lower()
                in ("content-type", "mcp-protocol-version", "x-request-id", "request-id")
            },
            "ledger": {
                "reserve_seq": self.reservation["seq"],
                "intent_seq": intent["seq"],
                "outcome_seq": outcome["seq"],
                "session_hold_usd": "0.15",
                "proven_maximum_usd": None,
            },
            "sha256": {
                "request.json": request_hash,
                "response.json": response_hash,
                "wire_response": w.digest(response["body"]),
            },
            "sanitization": "Key/session headers redacted; tool text only shapes/hashes/URL hosts",
            "limitations": [
                "Unknown maximum charges explicitly accepted by user",
                "No client retry; server retry count and billing receipts unobservable",
                "Raw third-party content not persisted",
            ],
        }
        w.save(directory / "manifest.json", manifest)
        self.rows.append(manifest)
        self.book.export()
        print(f"{operation}: HTTP {response['http_status']}, {response['elapsed_ms']} ms")
        return response, body

    def discover(self, advanced=False):
        url = ADVANCED if advanced else h.ENDPOINT
        prefix = "EXA-HMCP-auth-" + ("advanced" if advanced else "default")
        headers = {"Accept": "application/json, text/event-stream"}
        response, body = self.rpc(
            prefix + "-initialize",
            url,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": w.PROTOCOL,
                    "capabilities": {},
                    "clientInfo": {"name": "pib-exa-hosted-verification", "version": "0.1"},
                },
            },
            headers,
        )
        result = body.get("result", {})
        if response["http_status"] != 200 or not result or self.ambiguous:
            return None
        version, server = result.get("protocolVersion"), result.get("serverInfo")
        if version != w.PROTOCOL:
            raise ValueError("unsupported negotiated protocol")
        headers["MCP-Protocol-Version"] = version
        for key, value in response["headers"].items():
            if key.lower() == "mcp-session-id":
                headers["Mcp-Session-Id"] = value
        response, _ = self.rpc(
            prefix + "-initialized",
            url,
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            headers,
            version=version,
            server=server,
        )
        if response["http_status"] not in (200, 202, 204):
            return None
        response, body = self.rpc(
            prefix + "-tools-list",
            url,
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            headers,
            version=version,
            server=server,
        )
        result = body.get("result", {})
        if response["http_status"] != 200 or "tools" not in result or self.ambiguous:
            return None
        w.save(
            h.ROOT / f"authenticated-{'advanced' if advanced else 'default'}-catalog.json", result
        )
        if result.get("nextCursor"):
            raise ValueError("paginated catalog; no extra calls authorized")
        return url, headers, version, server, {t["name"]: t for t in result["tools"]}


def main():
    approval = json.loads(APPROVAL.read_text(encoding="utf-8"))
    if (
        approval.get("classification") != "USER_ACCEPTED_UNKNOWN_MAXIMUM"
        or approval.get("accounting_hold_usd") != "0.15"
    ):
        raise ValueError("explicit unknown-charge approval missing")
    if not os.environ.get("EXA_API_KEY"):
        raise ValueError("EXA_API_KEY unavailable")
    book = h.ledger()
    book.authorize()
    fingerprint = w.digest(w.encode({"basket": h.planned_requests(), "approval": approval}))
    reservation = book.reserve("EXA-HMCP-session", fingerprint, h.CEILING)
    if reservation is None:
        print("Session already reserved; replay skipped without network dispatch.")
        return
    book.record(
        kind="risk-acceptance",
        tranche_id=h.TRANCHE_ID,
        reserve_seq=reservation["seq"],
        classification=approval["classification"],
        maximum_financial_exposure_usd=None,
        accounting_hold_usd="0.15",
        approval_sha256=w.digest(APPROVAL.read_bytes()),
    )
    book.export()
    session = Session(book, reservation)
    try:
        session.discover()
        catalog = session.discover(advanced=True)
        if catalog:
            url, headers, version, server, tools = catalog
            for case, (tool, arguments) in h.CASES.items():
                if tool not in tools:
                    continue
                session.rpc(
                    "EXA-HMCP-test-" + case,
                    url,
                    {
                        "jsonrpc": "2.0",
                        "id": 10 + ord(case),
                        "method": "tools/call",
                        "params": {"name": tool, "arguments": arguments},
                    },
                    headers,
                    version=version,
                    server=server,
                    schema=tools[tool]["inputSchema"],
                )
    finally:
        book.seal()
        summary = book.export()
        w.save(
            h.ROOT / "session-summary.json",
            {
                **summary,
                "finished_at": w.now(),
                "operations": len(session.rows),
                "reported_estimates_usd": str(session.estimated),
                "actual_billed_usd": None,
                "maximum_financial_exposure_usd": None,
                "financial_limit_guaranteed": False,
                "classification": "EXECUTED_USER_ACCEPTED_UNKNOWN_MAXIMUM",
            },
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"Stopped: {type(error).__name__}; no automatic retry.", file=sys.stderr)
        sys.exit(2)
