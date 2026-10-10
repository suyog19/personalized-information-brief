"""Pinned MCP with denied Node egress and one guarded parent HTTP exchange."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from campaign import CampaignLedger, credential, once
from controls import digest, encode, lock
from core_remaining import bundle, validate
from fixture_pages import ROOT
from package_integrity import verify_installed


def execute(directory: Path, operation: str, *, synthetic: bool = False) -> dict[str, Any]:
    activation = validate(directory)
    case = next(c for c in activation["cases"] if c["id"] == operation)
    if case["interface"] != "MCP" or operation not in activation["eligible"]:
        raise ValueError("MCP case gate blocked")
    verify_installed()
    node = shutil.which("node")
    if node is None:
        raise ValueError("Node unavailable")
    secret = "fixture" if synthetic else credential()
    ledger = CampaignLedger(Path(activation["ledger_path"]), "18", "0")
    with lock(ledger.path.with_suffix(".execution.lock")):
        hold = ledger.reserve(operation, digest(encode(case)), case["reserve_credits"], "0")
        with tempfile.TemporaryDirectory(dir=ROOT / ".local") as temp:
            clean = Path(temp)
            capture = clean / "capture.json"
            env = {
                k: v
                for k, v in os.environ.items()
                if k.upper() in {"PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR"}
            }
            env.update(
                TAVILY_API_KEY="atlas-fixture-not-a-credential",
                ATLAS_MODE="proxy",
                ATLAS_EXPECTED=encode(case).decode(),
                ATLAS_CAPTURE=str(capture),
            )
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "atlas-guarded-parent", "version": "0.1"},
                    },
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": case["tool"], "arguments": case["body"]},
                },
            ]
            child = subprocess.Popen(
                [
                    node,
                    "--import",
                    (ROOT / "campaign-mcp.mjs").as_uri(),
                    str(ROOT / ".local/mcp/node_modules/tavily-mcp/build/index.js"),
                ],
                cwd=clean,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            start = time.monotonic()
            try:
                assert child.stdin is not None
                child.stdin.write("\n".join(json.dumps(m) for m in messages) + "\n")
                child.stdin.flush()
                deadline = start + 20
                emitted = None
                while time.monotonic() < deadline:
                    if capture.exists():
                        try:
                            emitted = json.loads(capture.read_bytes())
                            if emitted["records"][0]["simulated_exchange"]:
                                break
                        except (ValueError, IndexError):
                            pass
                    time.sleep(0.02)
                if emitted is None or emitted["adapter_invocations"] != 1:
                    raise ValueError("MCP emitted no unique approved wire request")
                record = emitted["records"][0]
                if (
                    not record["exact_plan_match"]
                    or record["body"] != case["body"]
                    or record["url"] != "https://api.tavily.com" + case["path"]
                ):
                    raise ValueError("MCP wire mismatch")
                status, wire, headers = (
                    (200, b'{"results":[],"usage":{"credits":1}}', {})
                    if synthetic
                    else once("POST", case["path"], record["body"], secret)
                )
                data = json.loads(wire)
                # Temporary mailbox is deleted on exit; raw response never enters Git.
                capture.with_name(capture.name + ".response").write_bytes(
                    encode({"status": status, "data": data})
                )
                output, _ = child.communicate(timeout=15)
                replies = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
                returned = next(r for r in replies if r.get("id") == 2)
                ambiguous = status != 200
                ledger.observed(
                    operation,
                    str(data.get("usage", {}).get("credits"))
                    if data.get("usage", {}).get("credits") is not None
                    else None,
                    ambiguous=ambiguous,
                )
                if not synthetic:
                    bundle(
                        directory / "evidence",
                        operation,
                        case,
                        status,
                        wire,
                        headers,
                        hold["sha256"],
                        time.monotonic() - start,
                        secret,
                    )
                    target = directory / "evidence" / operation
                    # Preserve wrapper shape, never returned prose/session headers.
                    safe = {
                        "protocol": replies[0].get("result"),
                        "wire": record,
                        "tool_is_error": returned.get("result", {}).get("isError", False),
                        "content_types": [
                            c.get("type") for c in returned.get("result", {}).get("content", [])
                        ],
                        "parent_provider_posts": 1,
                        "node_provider_connections": 0,
                    }
                    raw = encode(safe) + b"\n"
                    (target / "mcp.json").write_bytes(raw)
                    manifest = json.loads((target / "manifest.json").read_bytes())
                    manifest["artifacts"]["mcp.json"] = digest(raw)
                    (target / "manifest.json").write_bytes(encode(manifest) + b"\n")
                return {
                    "operation": operation,
                    "http_status": status,
                    "tool_is_error": returned.get("result", {}).get("isError", False),
                    "synthetic": synthetic,
                }
            except Exception:
                if not any(
                    r["kind"] == "outcome" and r["operation"] == operation for r in ledger.events()
                ):
                    ledger.observed(operation, None, ambiguous=True)
                raise RuntimeError("MCP outcome fenced; never retry") from None
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)
                for stream in (child.stdin, child.stdout, child.stderr):
                    if stream:
                        stream.close()


if __name__ == "__main__":
    import sys

    print(json.dumps(execute(Path(sys.argv[1]), sys.argv[2])))
