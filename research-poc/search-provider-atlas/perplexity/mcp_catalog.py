"""Live local MCP metadata discovery; fixture auth and no outbound sockets."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import time

from controls import ROOT, default_ledger, digest, encode, now, save
from workbench import execution_lock


def local_exchange():
    entry = ROOT / ".local/mcp/node_modules/@perplexity-ai/mcp-server/dist/index.js"
    # Verify the installed provider files against the checksum-verified npm archive.
    with tarfile.open(ROOT / ".local/mcp-package.source", mode="r:gz") as tar:
        for member in tar.getmembers():
            if member.isfile() and member.name.startswith("package/dist/"):
                stream = tar.extractfile(member)
                installed = entry.parent.parent / member.name.removeprefix("package/")
                if stream is None or installed.read_bytes() != stream.read():
                    raise ValueError("local installed source diverges from pinned archive")
    node = shutil.which("node")
    if not node:
        raise ValueError("node unavailable")
    environment = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR")
    }
    environment["PERPLEXITY_API_KEY"] = "atlas-metadata-fixture-not-a-credential"
    started = time.monotonic()
    stamp = now()
    result = subprocess.run(
        [node, "--import", (ROOT / "network-deny.mjs").as_uri(), str(ROOT / "mcp-memory.mjs")],
        env=environment,
        capture_output=True,
        timeout=20,
        check=True,
    )
    transcript = json.loads(result.stdout)
    return {
        "transcript": transcript,
        "wire_sha256": digest(result.stdout),
        "started_at": stamp,
        "finished_at": now(),
        "duration_ms": round((time.monotonic() - started) * 1000, 2),
    }


def main():
    ledger = default_ledger()
    op = "PPL-MCP-local-catalog-file-url"
    request = {
        "interface": "local in-memory MCP SDK transport",
        "package": "@perplexity-ai/mcp-server@1.3.0",
        "auth_mode": "fixture only; no account credential",
        "network": "all sockets denied",
        "preload": "file URL (Windows ESM import requirement)",
        "methods": ["initialize", "notifications/initialized", "tools/list"],
        "hosted": False,
        "tools_call": False,
    }
    with execution_lock(ledger):
        directory = ROOT / "evidence" / op
        if directory.exists():
            raise ValueError("existing catalog; replay blocked")
        event = ledger.reserve(op, digest(encode(request)), "0")
        if event is None:
            raise ValueError("reserved metadata identity; replay blocked")
        ledger.export()
        request_hash = save(directory / "request.json", request)
        result = local_exchange()
        response_hash = save(directory / "response.json", result["transcript"])
        catalog = result["transcript"][-1]["response"]["result"]
        catalog_hash = save(ROOT / "schemas/mcp-local-tools.json", catalog)
        tools = [t["name"] for t in catalog["tools"]]
        text = (
            f"# {op} â€” actual local protocol discovery\n\n"
            f"Discovered tools: {', '.join(tools)}.\n\n"
            "initialize and tools/list were exchanged with the actual pinned official npm server.\n"
            "A fixture credential and an outbound socket deny policy prevented account spending.\n"
            "No tools/call occurred. This catalog proves local visibility only; hosted parity,\n"
            "account entitlement and tool execution remain unverified. Exact schemas are in\n"
            "response.json and schemas/mcp-local-tools.json.\n"
        )
        with (directory / "response-readable.md").open("xb") as f:
            f.write(text.encode())
            f.flush()
            os.fsync(f.fileno())
        outcome = ledger.record(
            kind="outcome", operation=op, reserve_seq=event["seq"], status="SUCCEEDED"
        )
        save(
            directory / "manifest.json",
            {
                "evidence_id": op,
                "provider": "Perplexity",
                "evidence_level": "DISCOVERED",
                "execution_status": "SUCCEEDED",
                "interface": "local in-memory MCP SDK transport; not hosted",
                "request_sha256": request_hash,
                "response_sha256": response_hash,
                "readable_sha256": digest(text.encode()),
                "fingerprint": digest(encode(request)),
                "catalog_sha256": catalog_hash,
                "raw_response_sha256": result["wire_sha256"],
                **{k: v for k, v in result.items() if k not in ("transcript", "wire_sha256")},
                "auth_mode": "fixture only; account credential never read",
                "ledger": {
                    "reserve_seq": event["seq"],
                    "outcome_seq": outcome["seq"],
                    "reserve_usd": "0",
                    "tariff_estimate_usd": "0",
                },
                "redactions": ["no account credential/session/PII"],
            },
        )
        ledger.export()
        print("Live local catalog captured: " + ", ".join(tools))


if __name__ == "__main__":
    main()
