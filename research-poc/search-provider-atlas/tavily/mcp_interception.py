"""Exercise pinned MCP code with denied networking and synthetic Axios responses."""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from controls import Ledger, encode
from package_integrity import verify_installed
from workbench import fingerprint

ROOT = Path(__file__).resolve().parent


def capture(case: dict[str, Any], mode: str) -> dict[str, Any]:
    verify_installed()
    node = shutil.which("node")
    if not node:
        raise ValueError("Node required")
    with tempfile.TemporaryDirectory(dir=ROOT / ".local") as temp:
        clean = Path(temp)
        ledger = Ledger(clean / "ledger.jsonl", "1", "0")
        hold = ledger.reserve(case["id"], fingerprint(case), "1", "0")
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper() in {"PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR"}
        }
        env.update(
            TAVILY_API_KEY="atlas-fixture-not-a-credential",
            ATLAS_MODE=mode,
            ATLAS_EXPECTED=encode(case).decode(),
            ATLAS_CAPTURE=str(clean / "capture.json"),
        )
        if mode == "override":
            env["DEFAULT_PARAMETERS"] = '{"search_depth":"advanced"}'
        child = subprocess.Popen(
            [
                node,
                "--import",
                (ROOT / "mcp-intercept.mjs").as_uri(),
                str(ROOT / ".local/mcp/node_modules/tavily-mcp/build/index.js"),
            ],
            env=env,
            cwd=clean,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        messages: queue.Queue[str] = queue.Queue()
        assert child.stdout and child.stdin

        def reader() -> None:
            assert child.stdout
            for line in child.stdout:
                messages.put(line)

        threading.Thread(target=reader, daemon=True).start()
        transcript = []
        requests: list[dict[str, Any]] = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "atlas-synthetic-wire", "version": "0.1"},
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
        try:
            for request in requests:
                child.stdin.write(json.dumps(request) + "\n")
                child.stdin.flush()
                response = None
                if "id" in request:
                    while True:
                        response = json.loads(messages.get(timeout=20))
                        if response.get("id") == request["id"]:
                            break
                transcript.append({"request": request, "response": response})
            wire = json.loads((clean / "capture.json").read_bytes())
            assert wire["adapter_invocations"] == 1
            observed = wire["records"][0]
            assert observed["simulated_exchange"] == (mode != "override")
            assert observed["exact_plan_match"] == (mode != "override")
            ledger.record(
                kind="outcome",
                operation=case["id"],
                status="OBSERVED_SYNTHETIC",
                observed_credits="1" if mode != "override" else "0",
            )
            ledger.seal()
            return {
                "case": case["id"],
                "mode": mode,
                "wire": wire,
                "transcript": transcript,
                "synthetic_hold_sha256": hold["sha256"],
                "hold_retained": "1",
            }
        finally:
            child.kill()
            child.wait(timeout=10)
            for stream in (child.stdin, child.stdout, child.stderr):
                if stream:
                    stream.close()


def main() -> None:
    cases = json.loads((ROOT / "plan.json").read_bytes())["cases"][15:17]
    results = [
        capture(case, mode) for case in cases for mode in ("success", "429", "500", "timeout")
    ]
    results.append(capture(cases[0], "override"))
    target = ROOT / ".local/mcp-wire-recovery.json"
    target.write_text(
        json.dumps(
            {"evidence_level": "SYNTHETIC", "provider_dispatches": 0, "results": results}, indent=2
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "offline_mcp_checks": len(results),
                "provider_dispatches": 0,
                "network": "denied",
                "capture": ".local/mcp-wire-recovery.json",
            }
        )
    )


if __name__ == "__main__":
    main()
