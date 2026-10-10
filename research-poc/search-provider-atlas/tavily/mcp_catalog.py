"""Actual pinned local STDIO metadata exchange. No tools/call; sockets denied."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import shutil
import subprocess
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from package_integrity import verify_installed

ROOT = Path(__file__).resolve().parent


def exchange(profile: str) -> dict[str, object]:
    verify_installed()
    node = shutil.which("node")
    if node is None:
        raise ValueError("Node 22+ required")
    package = ROOT / ".local/mcp/node_modules/tavily-mcp"
    metadata = json.loads((package / "package.json").read_text(encoding="utf-8"))
    if metadata["version"] != "0.2.22":
        raise ValueError("unpinned package")
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR"}
    }
    if profile == "fixture-key":
        env["TAVILY_API_KEY"] = "atlas-fixture-not-a-credential"
    elif profile != "keyless":
        raise ValueError("unknown offline profile")
    command = [
        node,
        "--import",
        (ROOT / "network-deny.mjs").as_uri(),
        str(package / "build/index.js"),
    ]
    clean = ROOT / ".local/metadata-clean"
    clean.mkdir(exist_ok=True)
    if (clean / ".env").exists():
        raise ValueError("unexpected dotenv credential file")
    child = subprocess.Popen(
        command,
        env=env,
        cwd=clean,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    messages: queue.Queue[str] = queue.Queue()
    assert child.stdout is not None
    assert child.stdin is not None

    def reader() -> None:
        assert child.stdout is not None
        for line in child.stdout:
            messages.put(line)

    threading.Thread(target=reader, daemon=True).start()
    transcript: list[dict[str, object]] = []
    try:
        requests: list[dict[str, Any]] = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "atlas-offline", "version": "0.1"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        ]
        for request in requests:
            child.stdin.write(json.dumps(request) + "\n")
            child.stdin.flush()
            response = None
            if "id" in request:
                while True:
                    response = json.loads(messages.get(timeout=20))
                    if response.get("id") == request["id"]:
                        break
                if "error" in response:
                    raise ValueError("local metadata protocol rejected")
            transcript.append({"request": request, "response": response})
        return {
            "evidence_level": "DISCOVERED",
            "scope": "local STDIO only; not hosted",
            "package": "tavily-mcp@0.2.22",
            "profile": profile,
            "timestamp": datetime.now(UTC).isoformat(),
            "network": "denied",
            "credentials": "fixture or absent; no account credential read",
            "entry_sha256": hashlib.sha256((package / "build/index.js").read_bytes()).hexdigest(),
            "transcript": transcript,
        }
    finally:
        child.kill()
        child.wait(timeout=10)
        for stream in (child.stdin, child.stdout, child.stderr):
            if stream:
                stream.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=str, default="schemas")
    directory = ROOT / parser.parse_args().output
    if not directory.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("output must remain inside workbench")
    directory.mkdir(parents=True, exist_ok=True)
    for profile in ("fixture-key", "keyless"):
        output = directory / f"mcp-local-{profile}.json"
        if output.exists():
            raise ValueError("catalog capture exists; do not overwrite historical evidence")
        result = exchange(profile)
        if directory != ROOT / "schemas":
            historical = json.loads((ROOT / "schemas" / f"mcp-local-{profile}.json").read_bytes())
            fresh_transcript = result["transcript"]
            assert isinstance(fresh_transcript, list)
            if (
                fresh_transcript[-1]["response"]["result"]["tools"]
                != (historical["transcript"][-1]["response"]["result"]["tools"])
            ):
                raise ValueError("tool catalog/schema drift from pinned capture")
        output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        transcript = result["transcript"]
        assert isinstance(transcript, list)
        print(
            json.dumps(
                {
                    "profile": profile,
                    "tools": [t["name"] for t in transcript[-1]["response"]["result"]["tools"]],
                }
            )
        )


if __name__ == "__main__":
    main()
