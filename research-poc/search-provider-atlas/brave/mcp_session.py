"""One controlled local STDIO session. No HTTP listener, SDK client, or retries."""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import time
import urllib.parse
from typing import Any

from controls import ROOT, digest, encode, now

PACKAGE = ROOT / ".local/mcp/node_modules/@brave/brave-search-mcp-server"
ARGS = {
    "query": "Python itertools batched official documentation",
    "count": 3,
    "country": "US",
    "search_lang": "en",
    "safesearch": "strict",
    "text_decorations": False,
    "result_filter": ["web"],
    "summary": False,
}
# Mirrors the pinned package's serialization, including schema property order.
WIRE = {
    "q": ARGS["query"],
    "country": "US",
    "search_lang": "en",
    "ui_lang": "en-US",
    "count": 3,
    "offset": 0,
    "safesearch": "strict",
    "text_decorations": "false",
    "spellcheck": "true",
    "result_filter": "web",
    "summary": "false",
}
WIRE_URL = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(WIRE)


def package_integrity():
    meta = json.loads((PACKAGE / "package.json").read_text(encoding="utf-8"))
    if meta["version"] != "2.1.4" or meta["name"] != "@brave/brave-search-mcp-server":
        raise ValueError("MCP version mismatch")
    # Every release JS file is pinned in the installation manifest before execution.
    manifest = json.loads((ROOT / "schemas/mcp-installation.json").read_text(encoding="utf-8"))
    actual = {
        p.relative_to(PACKAGE).as_posix(): digest(p.read_bytes())
        for p in PACKAGE.rglob("*")
        if p.is_file()
    }
    if actual != manifest["files"]:
        raise ValueError("MCP installation changed")
    if digest((ROOT / "network-policy.mjs").read_bytes()) != manifest["policy_sha256"]:
        raise ValueError("subprocess network policy changed")


def exchange(key, execute=False):
    package_integrity()
    # Minimal environment excludes other provider credentials and ambient Node options.
    env = {
        k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "TEMP", "TMP") if k in os.environ
    }
    env["BRAVE_API_KEY"] = key
    env["POC_ALLOWED_URL"] = WIRE_URL if execute else ""
    command = [
        shutil.which("node") or "node",
        "--import",
        (ROOT / "network-policy.mjs").as_uri(),
        str(PACKAGE / "dist/index.js"),
        "--transport",
        "stdio",
        "--logging-level",
        "error",
    ]
    start, clock = now(), time.monotonic()
    messages = []
    diagnostics = []
    incoming: queue.Queue[Any] = queue.Queue()
    proc = subprocess.Popen(
        command,
        cwd=ROOT / ".local",
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
    stdin, stdout, stderr = proc.stdin, proc.stdout, proc.stderr

    def read_stdout():
        try:
            while line := stdout.readline(8_000_001):
                if len(line) > 8_000_000:
                    incoming.put(ValueError("MCP line cap"))
                    return
                incoming.put(json.loads(line))
        except (ValueError, OSError) as e:
            incoming.put(e)
        finally:
            incoming.put(EOFError("MCP closed"))

    def read_stderr():
        # Keep only policy telemetry. Upstream diagnostic strings never hit disk/output.
        for line in stderr:
            try:
                data = json.loads(line)
                if isinstance(data, dict) and any(k.startswith("poc_") for k in data):
                    diagnostics.append(data)
            except ValueError:
                pass

    readers = [threading.Thread(target=f, daemon=True) for f in (read_stdout, read_stderr)]
    for reader in readers:
        reader.start()

    def rpc(request):
        stdin.write(encode(request) + b"\n")
        stdin.flush()
        if "id" not in request:
            messages.append({"request": request, "response": None})
            return None
        deadline = time.monotonic() + 55
        while True:
            response = incoming.get(timeout=max(0.01, deadline - time.monotonic()))
            if isinstance(response, Exception):
                raise ValueError("MCP receive failure")
            if response.get("id") == request["id"]:
                messages.append({"request": request, "response": response})
                return response

    failure = None
    try:
        rpc(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "brave-atlas-poc", "version": "0.1"},
                },
            }
        )
        rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})
        rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        if execute:
            rpc(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "brave_web_search", "arguments": ARGS},
                }
            )
    except (ValueError, OSError, queue.Empty) as e:
        failure = type(e).__name__
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        for reader in readers:
            reader.join(timeout=2)
        for stream in (stdin, stdout, stderr):
            stream.close()
    return {
        "started_at": start,
        "finished_at": now(),
        "duration_ms": round((time.monotonic() - clock) * 1000, 2),
        "body": encode({"transcript": messages, "network_policy": diagnostics}),
        "http_status": next(
            (x["poc_response_status"] for x in diagnostics if "poc_response_status" in x), None
        ),
        "headers": next((x["headers"] for x in diagnostics if "headers" in x), {}),
        "transport_error": failure,
        "network_dispatches": len([x for x in diagnostics if "poc_dispatch" in x]),
    }
